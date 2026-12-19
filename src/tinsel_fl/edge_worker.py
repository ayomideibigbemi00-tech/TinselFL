"""School-in-a-Box Edge Federated Learning Worker.

Runs inside a single school with read-only access to that school's SQLite
database. Computes local learner ability updates and clipped, (epsilon,
delta)-DP noised per-question aggregates, then syncs ONLY those aggregates to
the federated coordinator over HTTP. Raw learner IDs and answers never leave
the edge node.

The school does not take the coordinator's word on privacy. It checks the
coordinator's privacy settings against its own ``EdgePrivacyPolicy`` (by
default: DP required, learner-level only, epsilon at most 8, delta at most
1e-5), works out the noise itself from those settings, draws it from the
operating system's secure random source, and stops after the number of rounds
the budget was set for. Limitation: the round count is kept in memory, so a
restarted worker starts counting again.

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
from .privacy import (
    DEFAULT_DELTA,
    PrivacyBudget,
    calibrate_gaussian_mechanism,
    secure_rng,
)
from .sqlite_source import SchoolDatabaseSnapshot, load_school_data

DEFAULT_MAX_EPSILON = 8.0


class PrivacyPolicyError(RuntimeError):
    """The coordinator asked for weaker privacy than this school allows."""


@dataclass(frozen=True)
class EdgePrivacyPolicy:
    """The weakest privacy settings this school will take part under."""

    require_dp: bool = True
    max_epsilon: float = DEFAULT_MAX_EPSILON
    max_delta: float = DEFAULT_DELTA

    def __post_init__(self) -> None:
        if not self.max_epsilon > 0:
            raise ValueError("max_epsilon must be positive")
        if not (0.0 < self.max_delta < 1.0):
            raise ValueError("max_delta must be strictly between 0 and 1")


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
        seed: int | None = None,
        http_client: httpx.Client | None = None,
        policy: EdgePrivacyPolicy | None = None,
    ) -> None:
        self.snapshot = snapshot
        self.school_id = snapshot.institution_id
        self.coordinator_url = coordinator_url.rstrip("/")
        self.token = token
        self.policy = policy or EdgePrivacyPolicy()
        self.client = SchoolClient(self.school_id, snapshot.responses)
        # A seed makes the noise reproducible, so anyone who knows it could
        # remove the noise. Seeds are for tests only.
        self._rng = random.Random(seed) if seed is not None else secure_rng()
        self._agreed_max_rounds: int | None = None
        self._rounds_shared = 0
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
        budget, g_sd, h_sd, c_sd = self._checked_privacy(round_state)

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
                count_noise_sd=c_sd,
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
        # Count the release before sending: once the numbers are on the wire
        # the coordinator has seen them, even if it then answers with an error.
        if budget is not None:
            self._rounds_shared += 1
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

    def _checked_privacy(
        self, round_state: dict[str, Any]
    ) -> tuple[PrivacyBudget | None, float | None, float | None, float | None]:
        """Check the coordinator's privacy settings and work out the noise.

        Returns ``(budget, gradient_sd, curvature_sd, count_sd)``. The noise
        is computed here from the budget and round count, never copied from
        the coordinator, so a coordinator cannot ask for less noise.
        """

        dp = round_state["dp"]
        max_rounds = int(round_state["max_rounds"])

        if self._agreed_max_rounds is None:
            self._agreed_max_rounds = max_rounds
        elif max_rounds != self._agreed_max_rounds:
            raise PrivacyPolicyError(
                f"Coordinator changed max_rounds from {self._agreed_max_rounds} "
                f"to {max_rounds} mid-run"
            )

        if not dp["enabled"]:
            if self.policy.require_dp:
                raise PrivacyPolicyError(
                    "Coordinator has differential privacy turned off, and this "
                    "school requires it"
                )
            return None, None, None, None

        if self._rounds_shared >= max_rounds:
            raise PrivacyPolicyError(
                f"This school already shared {self._rounds_shared} rounds, the "
                "most its privacy budget allows"
            )

        if dp["unit"] != "learner":
            raise PrivacyPolicyError(
                f"Coordinator asked for {dp['unit']!r}-level privacy; this school "
                "only takes part with learner-level privacy"
            )

        epsilon = float(dp["epsilon"])
        delta = float(dp["delta"])

        if epsilon > self.policy.max_epsilon:
            raise PrivacyPolicyError(
                f"Coordinator epsilon {epsilon} is above this school's limit "
                f"{self.policy.max_epsilon}"
            )

        if delta > self.policy.max_delta:
            raise PrivacyPolicyError(
                f"Coordinator delta {delta} is above this school's limit "
                f"{self.policy.max_delta}"
            )

        budget = PrivacyBudget(
            epsilon=epsilon,
            delta=delta,
            unit="learner",
            gradient_clip=float(dp["gradient_clip"]),
            curvature_clip=float(dp["curvature_clip"]),
            max_answers_per_learner=int(dp["max_answers_per_learner"]),
        )
        noise_multiplier, g_sd, h_sd = calibrate_gaussian_mechanism(budget, max_rounds)
        c_sd = noise_multiplier * budget.count_sensitivity
        return budget, g_sd, h_sd, c_sd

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
    parser.add_argument(
        "--max-epsilon",
        type=float,
        default=float(os.getenv("TINSEL_FL_MAX_EPSILON", str(DEFAULT_MAX_EPSILON))),
        help="refuse to take part if the coordinator's epsilon is above this",
    )
    parser.add_argument(
        "--max-delta",
        type=float,
        default=float(os.getenv("TINSEL_FL_MAX_DELTA", str(DEFAULT_DELTA))),
        help="refuse to take part if the coordinator's delta is above this",
    )
    parser.add_argument(
        "--allow-no-dp",
        action="store_true",
        help="take part even if the coordinator turns differential privacy off",
    )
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
        policy=EdgePrivacyPolicy(
            require_dp=not args.allow_no_dp,
            max_epsilon=args.max_epsilon,
            max_delta=args.max_delta,
        ),
    ) as worker:
        try:
            _run(worker, args)
        except PrivacyPolicyError as error:
            print(f"[{worker.school_id}] stopped: {error}")
            return 2

    return 0


def _run(worker: EdgeWorker, args: argparse.Namespace) -> None:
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


if __name__ == "__main__":
    raise SystemExit(main())
