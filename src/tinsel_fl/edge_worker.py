"""School-in-a-Box Edge Federated Learning Worker.

Runs inside a single school with read-only access to that school's SQLite
database. Computes local learner ability updates and clipped, optionally
(epsilon, delta)-DP noised per-question aggregates, then syncs ONLY those
aggregates to the federated coordinator over HTTP. Raw learner IDs and answers
never leave the edge node.

    python -m tinsel_fl.edge_worker \
        --institution school_a \
        --db-dir data/institutions \
        --coordinator-url http://localhost:8010 \
        --output data/edge/school_a_calibrated.json
"""

import argparse
import json
import os
import random
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Self

import httpx

from .calibration import DEFAULT_PRIOR_SD, calibrate_difficulties
from .evaluation import difficulties_with_fallback
from .federated import SchoolClient
from .privacy import PrivacyBudget
from .sqlite_source import SchoolDatabaseSnapshot, load_school_data


@dataclass(frozen=True)
class SyncResult:
    """Summary of one round synced by an edge worker."""

    school_id: str
    round_id: int
    questions_shared: int
    aggregated: bool
    next_round_id: int


class EdgeWorker:
    """One school's offline-capable edge FL worker."""

    def __init__(
        self,
        snapshot: SchoolDatabaseSnapshot,
        coordinator_url: str,
        token: str = "",
        seed: int = 0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.snapshot = snapshot
        self.school_id = snapshot.institution_id
        self.coordinator_url = coordinator_url.rstrip("/")
        self.token = token
        self.client = SchoolClient(self.school_id, snapshot.responses)
        self._rng = random.Random(seed)
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(
            base_url=self.coordinator_url,
            timeout=30.0,
        )

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        if not self.token:
            return {}
        return {"Authorization": f"Bearer {self.token}"}

    def fetch_round(self) -> dict[str, Any]:
        response = self._http.get("/fl/v1/round", headers=self._headers())
        response.raise_for_status()
        return response.json()

    def sync_round(self, state: dict[str, Any] | None = None) -> SyncResult | None:
        """Participate in the coordinator's current round if not yet done."""

        round_state = state if state is not None else self.fetch_round()
        if round_state["done"]:
            return None

        round_id = int(round_state["round_id"])
        if self.school_id in round_state["schools_submitted"]:
            return None

        logits: dict[str, float] = round_state["logits"]
        min_answers = int(round_state["min_answers"])
        dp = round_state["dp"]

        budget: PrivacyBudget | None = None
        g_sd: float | None = None
        h_sd: float | None = None

        if dp["enabled"]:
            budget = PrivacyBudget(
                epsilon=float(dp["epsilon"]),
                delta=float(dp["delta"]),
                unit=dp["unit"],
                gradient_clip=float(dp["gradient_clip"]),
                curvature_clip=float(dp["curvature_clip"]),
                max_answers_per_learner=int(dp["max_answers_per_learner"]),
            )
            g_sd = float(dp["gradient_noise_sd"])
            h_sd = float(dp["curvature_noise_sd"])

        # Filter to questions known to the coordinator and snapshot local
        # abilities so a 409 / transient POST failure never double-steps them.
        known_responses = [
            row for row in self.client._responses if row.question_id in logits
        ]
        saved_abilities = dict(self.client._abilities)
        saved_responses = self.client._responses
        try:
            self.client._responses = known_responses
            shared = self.client.share_statistics(
                logits=logits,
                min_answers=min_answers,
                noise_sd=0.0,
                rng=self._rng,
                privacy_budget=budget,
                gradient_noise_sd=g_sd,
                curvature_noise_sd=h_sd,
            )
        finally:
            self.client._responses = saved_responses

        payload = {
            "school_id": self.school_id,
            "round_id": round_id,
            "statistics": {
                qid: {
                    "gradient": item.gradient,
                    "curvature": item.curvature,
                    "answers": item.answers,
                }
                for qid, item in shared.items()
            },
        }
        try:
            response = self._http.post(
                "/fl/v1/updates",
                json=payload,
                headers=self._headers(),
            )
            if response.status_code == 409:
                self.client._abilities = saved_abilities
                return None
            response.raise_for_status()
        except Exception:
            self.client._abilities = saved_abilities
            raise
        ack = response.json()

        return SyncResult(
            school_id=self.school_id,
            round_id=round_id,
            questions_shared=len(shared),
            aggregated=bool(ack["aggregated"]),
            next_round_id=int(ack["next_round_id"]),
        )

    def fetch_calibrated(
        self,
        local_fallback: bool = True,
        prior_sd: float = DEFAULT_PRIOR_SD,
    ) -> dict[str, Any]:
        """Fetch shared difficulties and merge with local fallback."""

        response = self._http.get("/fl/v1/difficulties", headers=self._headers())
        response.raise_for_status()
        remote = response.json()
        federated_shared: dict[str, float] = remote["difficulties"]

        if local_fallback and self.snapshot.responses:
            local_cal = calibrate_difficulties(
                self.snapshot.responses,
                self.snapshot.authored_difficulties,
                prior_sd=prior_sd,
            ).difficulties
            merged = difficulties_with_fallback(
                self.snapshot.authored_difficulties,
                local_cal,
                federated_shared,
            )
        else:
            merged = {**self.snapshot.authored_difficulties, **federated_shared}

        return {
            "school_id": self.school_id,
            "rounds_completed": remote["rounds_completed"],
            "converged": remote["converged"],
            "numbers_shared": remote["numbers_shared"],
            "privacy": remote["privacy"],
            "local_fallback": local_fallback,
            "difficulties": merged,
        }

    def export_calibrated(
        self,
        output_path: Path,
        local_fallback: bool = True,
    ) -> dict[str, Any]:
        report = self.fetch_calibrated(local_fallback=local_fallback)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TinselFL School-in-a-Box Edge Worker")
    parser.add_argument(
        "--institution",
        default=os.getenv("TINSEL_FL_INSTITUTION", ""),
        required=not os.getenv("TINSEL_FL_INSTITUTION"),
    )
    parser.add_argument(
        "--db-dir",
        type=Path,
        default=Path(os.getenv("TINSEL_FL_DB_DIR", "data/institutions")),
    )
    parser.add_argument(
        "--coordinator-url",
        default=os.getenv("TINSEL_FL_COORDINATOR_URL", "http://localhost:8010"),
    )
    parser.add_argument(
        "--token",
        default=os.getenv("TINSEL_FL_TOKEN", ""),
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--poll-seconds",
        type=float,
        default=float(os.getenv("TINSEL_FL_POLL_SECONDS", "1.0")),
    )
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--no-local-fallback", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="write merged calibrated difficulties JSON here when done",
    )
    args = parser.parse_args(argv)

    snapshot = load_school_data(args.institution, args.db_dir)

    with EdgeWorker(
        snapshot=snapshot,
        coordinator_url=args.coordinator_url,
        token=args.token,
        seed=args.seed,
    ) as worker:
        if args.once:
            result = worker.sync_round()
            if result is not None:
                print(
                    f"[{result.school_id}] round {result.round_id}: "
                    f"shared {result.questions_shared} questions"
                )
        else:
            while True:
                state = worker.fetch_round()
                if state["done"]:
                    break
                result = worker.sync_round(state=state)
                if result is not None:
                    print(
                        f"[{result.school_id}] round {result.round_id}: "
                        f"shared {result.questions_shared} questions "
                        f"(aggregated={result.aggregated})"
                    )
                else:
                    time.sleep(args.poll_seconds)

        if args.output is not None:
            report = worker.export_calibrated(
                args.output, local_fallback=not args.no_local_fallback
            )
            print(
                f"[{worker.school_id}] wrote {len(report['difficulties'])} "
                f"calibrated difficulties to {args.output}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
