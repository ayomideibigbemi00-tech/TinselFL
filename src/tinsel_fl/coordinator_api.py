"""Federated Learning Coordinator HTTP service.

Collects clipped, optionally (epsilon, delta)-DP noised per-question
``(gradient, curvature, answers)`` aggregates from school edge nodes and
performs one Newton logit step per round. Raw learner data is never accepted
or stored.
"""

import hmac
import os
import threading
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from tinsel_edu.curriculum_files import load_curriculum

from .calibration import (
    DEFAULT_MAX_ITERATIONS,
    DEFAULT_PRIOR_SD,
    DEFAULT_TOLERANCE,
    QuestionStatistics,
    difficulty_to_logit,
    logit_to_difficulty,
    newton_logit_step,
)
from .federated import DEFAULT_MIN_ANSWERS, NUMBERS_PER_QUESTION
from .privacy import (
    DEFAULT_DELTA,
    DEFAULT_DP_ROUNDS,
    PrivacyAccounting,
    PrivacyBudget,
    PrivacyUnit,
    account_privacy,
    calibrate_gaussian_mechanism,
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class QuestionStatPayload(_StrictModel):
    gradient: float
    curvature: float = Field(ge=0.0)
    answers: int = Field(ge=1)


SchoolId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
]


class SchoolUpdateRequest(_StrictModel):
    school_id: SchoolId
    round_id: int = Field(ge=1)
    statistics: dict[str, QuestionStatPayload]


class DPPolicyResponse(_StrictModel):
    enabled: bool
    epsilon: float | None = None
    delta: float | None = None
    unit: PrivacyUnit | None = None
    gradient_clip: float | None = None
    curvature_clip: float | None = None
    max_answers_per_learner: int | None = None
    noise_multiplier: float | None = None
    gradient_noise_sd: float = 0.0
    curvature_noise_sd: float = 0.0


class RoundStateResponse(_StrictModel):
    round_id: int
    max_rounds: int
    converged: bool
    done: bool
    min_answers: int
    expected_schools: int
    schools_submitted: list[str]
    logits: dict[str, float]
    dp: DPPolicyResponse


class UpdateAckResponse(_StrictModel):
    accepted: bool
    round_id: int
    schools_submitted: int
    aggregated: bool
    next_round_id: int


class PrivacySpentResponse(_StrictModel):
    epsilon: float
    delta: float
    rho: float
    noise_multiplier: float
    rounds: int
    unit: PrivacyUnit


class DifficultiesResponse(_StrictModel):
    rounds_completed: int
    converged: bool
    numbers_shared: int
    difficulties: dict[str, float]
    answer_counts: dict[str, int]
    privacy: PrivacySpentResponse | None = None


@dataclass
class CoordinatorConfig:
    prior_difficulties: Mapping[str, float]
    expected_schools: int = 1
    min_answers: int = DEFAULT_MIN_ANSWERS
    prior_sd: float = DEFAULT_PRIOR_SD
    max_rounds: int | None = None
    tolerance: float = DEFAULT_TOLERANCE
    privacy_budget: PrivacyBudget | None = None
    token: str = ""


class CoordinatorState:
    """Thread-safe in-memory coordinator state for federated rounds."""

    def __init__(self, config: CoordinatorConfig) -> None:
        if config.expected_schools < 1:
            raise ValueError("expected_schools must be at least 1")
        if config.min_answers < 1:
            raise ValueError("min_answers must be at least 1")
        if config.prior_sd <= 0:
            raise ValueError("prior_sd must be positive")
        if not config.prior_difficulties:
            raise ValueError("prior_difficulties cannot be empty")

        self.config = config
        self.max_rounds = (
            config.max_rounds
            if config.max_rounds is not None
            else (
                DEFAULT_DP_ROUNDS
                if config.privacy_budget is not None
                else DEFAULT_MAX_ITERATIONS
            )
        )
        if self.max_rounds < 1:
            raise ValueError("max_rounds must be at least 1")
        self.prior_logits = {
            qid: difficulty_to_logit(diff)
            for qid, diff in config.prior_difficulties.items()
        }
        self.logits = dict(self.prior_logits)
        self.round_id = 1
        self.rounds_completed = 0
        self.converged = False
        self.numbers_shared = 0
        self.shared_ids: set[str] = set()
        self.answer_counts: dict[str, int] = {}
        self._pending: dict[str, dict[str, QuestionStatistics]] = {}
        self._lock = threading.Lock()

        self.noise_multiplier: float | None = None
        self.gradient_noise_sd = 0.0
        self.curvature_noise_sd = 0.0

        if config.privacy_budget is not None:
            (
                self.noise_multiplier,
                self.gradient_noise_sd,
                self.curvature_noise_sd,
            ) = calibrate_gaussian_mechanism(config.privacy_budget, self.max_rounds)

    @property
    def done(self) -> bool:
        return self.converged or self.rounds_completed >= self.max_rounds

    def dp_policy(self) -> DPPolicyResponse:
        budget = self.config.privacy_budget
        if budget is None:
            return DPPolicyResponse(enabled=False)
        return DPPolicyResponse(
            enabled=True,
            epsilon=budget.epsilon,
            delta=budget.delta,
            unit=budget.unit,
            gradient_clip=budget.gradient_clip,
            curvature_clip=budget.curvature_clip,
            max_answers_per_learner=budget.max_answers_per_learner,
            noise_multiplier=self.noise_multiplier,
            gradient_noise_sd=self.gradient_noise_sd,
            curvature_noise_sd=self.curvature_noise_sd,
        )

    def privacy_spent(self) -> PrivacyAccounting | None:
        if self.config.privacy_budget is None or self.noise_multiplier is None:
            return None
        return account_privacy(
            self.config.privacy_budget,
            self.noise_multiplier,
            self.rounds_completed,
        )

    def get_round_state(self) -> RoundStateResponse:
        with self._lock:
            return RoundStateResponse(
                round_id=self.round_id,
                max_rounds=self.max_rounds,
                converged=self.converged,
                done=self.done,
                min_answers=self.config.min_answers,
                expected_schools=self.config.expected_schools,
                schools_submitted=sorted(self._pending),
                logits=dict(self.logits),
                dp=self.dp_policy(),
            )

    def submit_update(self, payload: SchoolUpdateRequest) -> UpdateAckResponse:
        with self._lock:
            if self.done:
                raise HTTPException(
                    status_code=409, detail="Calibration has already finished"
                )
            if payload.round_id != self.round_id:
                raise HTTPException(
                    status_code=409,
                    detail=f"Expected round {self.round_id}, got {payload.round_id}",
                )
            if payload.school_id in self._pending:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"School {payload.school_id!r} already submitted "
                        f"for round {self.round_id}"
                    ),
                )
            unknown = set(payload.statistics) - set(self.prior_logits)
            if unknown:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown question IDs: {sorted(unknown)[:5]}",
                )
            too_few = [
                qid
                for qid, item in payload.statistics.items()
                if item.answers < self.config.min_answers
            ]
            if too_few:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Questions below min_answers ({self.config.min_answers}): "
                        f"{sorted(too_few)[:5]}"
                    ),
                )

            stats = {
                qid: QuestionStatistics(
                    gradient=item.gradient,
                    curvature=item.curvature,
                    answers=item.answers,
                )
                for qid, item in payload.statistics.items()
            }
            self._pending[payload.school_id] = stats
            self.numbers_shared += NUMBERS_PER_QUESTION * len(stats)
            submitted = len(self._pending)
            aggregated = False

            if submitted >= self.config.expected_schools:
                self._aggregate_locked()
                aggregated = True

            return UpdateAckResponse(
                accepted=True,
                round_id=payload.round_id,
                schools_submitted=submitted,
                aggregated=aggregated,
                next_round_id=self.round_id,
            )

    def aggregate_now(self) -> DifficultiesResponse:
        with self._lock:
            if not self.done and self._pending:
                self._aggregate_locked()
            return self._difficulties_locked()

    def get_difficulties(self) -> DifficultiesResponse:
        with self._lock:
            return self._difficulties_locked()

    def _aggregate_locked(self) -> None:
        gradient: dict[str, float] = defaultdict(float)
        curvature: dict[str, float] = defaultdict(float)
        answers: dict[str, int] = defaultdict(int)

        for school_stats in self._pending.values():
            for qid, item in school_stats.items():
                gradient[qid] += item.gradient
                curvature[qid] += item.curvature
                answers[qid] += item.answers

        largest_step = 0.0
        for qid, count in answers.items():
            combined = QuestionStatistics(
                gradient=gradient[qid],
                curvature=curvature[qid],
                answers=count,
            )
            new_logit = newton_logit_step(
                self.logits[qid],
                self.prior_logits[qid],
                combined,
                self.config.prior_sd,
            )
            largest_step = max(largest_step, abs(new_logit - self.logits[qid]))
            self.logits[qid] = new_logit

        self.shared_ids |= set(answers)
        self.answer_counts = dict(answers)
        self.rounds_completed += 1
        self._pending.clear()

        if answers and largest_step < self.config.tolerance:
            self.converged = True
        else:
            self.round_id += 1

    def _difficulties_locked(self) -> DifficultiesResponse:
        spent = self.privacy_spent()
        return DifficultiesResponse(
            rounds_completed=self.rounds_completed,
            converged=self.converged,
            numbers_shared=self.numbers_shared,
            difficulties={
                qid: logit_to_difficulty(self.logits[qid])
                for qid in sorted(self.shared_ids)
            },
            answer_counts=dict(self.answer_counts),
            privacy=(
                PrivacySpentResponse(
                    epsilon=spent.epsilon,
                    delta=spent.delta,
                    rho=spent.rho,
                    noise_multiplier=spent.noise_multiplier,
                    rounds=spent.rounds,
                    unit=spent.unit,
                )
                if spent is not None
                else None
            ),
        )


def create_coordinator_app(config: CoordinatorConfig) -> FastAPI:
    """Build the FastAPI coordinator application."""

    state = CoordinatorState(config)
    application = FastAPI(
        title="TinselFL Coordinator",
        description="Privacy-preserving federated difficulty calibration coordinator.",
        version="0.1.0",
    )

    @application.exception_handler(RequestValidationError)
    def validation_exception_handler(_, exc: RequestValidationError):
        # Sanitize validation errors so non-finite floats (NaN/Inf) in input
        # never crash JSON serialization with a 500.
        details = [
            {
                "loc": list(error.get("loc", ())),
                "msg": str(error.get("msg", "Invalid input")),
                "type": str(error.get("type", "value_error")),
            }
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": details})

    def _check_auth(authorization: str | None) -> None:
        if not config.token:
            return
        expected = f"Bearer {config.token}"
        if not authorization or not hmac.compare_digest(authorization, expected):
            raise HTTPException(status_code=401, detail="Invalid coordinator token")

    @application.get("/health")
    def health():
        return {"status": "ok", "service": "tinsel-fl-coordinator"}

    @application.get("/fl/v1/round", response_model=RoundStateResponse)
    def get_round(authorization: str | None = Header(default=None)):
        _check_auth(authorization)
        return state.get_round_state()

    @application.post("/fl/v1/updates", response_model=UpdateAckResponse)
    def post_update(
        payload: SchoolUpdateRequest,
        authorization: str | None = Header(default=None),
    ):
        _check_auth(authorization)
        return state.submit_update(payload)

    @application.post("/fl/v1/aggregate", response_model=DifficultiesResponse)
    def aggregate(authorization: str | None = Header(default=None)):
        _check_auth(authorization)
        return state.aggregate_now()

    @application.get("/fl/v1/difficulties", response_model=DifficultiesResponse)
    def difficulties(authorization: str | None = Header(default=None)):
        _check_auth(authorization)
        return state.get_difficulties()

    application.state.coordinator = state
    return application


def create_app_from_env() -> FastAPI:
    """Create the coordinator app from environment variables (for Docker/uvicorn)."""

    curriculum_path = Path(
        os.getenv("TINSEL_FL_CURRICULUM", "curricula/nerdc/jss1-mathematics")
    )
    curriculum = load_curriculum(curriculum_path).curriculum
    priors = {
        q.question_id: q.difficulty for q in curriculum.questions if not q.template_id
    }

    epsilon_raw = os.getenv("TINSEL_FL_EPSILON", "").strip()
    delta_raw = os.getenv("TINSEL_FL_DELTA", "").strip()
    delta = float(delta_raw) if delta_raw else DEFAULT_DELTA
    dp_unit_raw = (os.getenv("TINSEL_FL_DP_UNIT", "").strip() or "record").lower()
    if dp_unit_raw not in ("record", "learner"):
        raise ValueError(f"Unknown TINSEL_FL_DP_UNIT: {dp_unit_raw!r}")
    dp_unit: PrivacyUnit = "learner" if dp_unit_raw == "learner" else "record"
    budget = (
        PrivacyBudget(epsilon=float(epsilon_raw), delta=delta, unit=dp_unit)
        if epsilon_raw
        else None
    )
    max_rounds_raw = os.getenv("TINSEL_FL_MAX_ROUNDS", "").strip()
    expected_raw = os.getenv("TINSEL_FL_EXPECTED_SCHOOLS", "").strip()
    min_answers_raw = os.getenv("TINSEL_FL_MIN_ANSWERS", "").strip()

    config = CoordinatorConfig(
        prior_difficulties=priors,
        expected_schools=int(expected_raw) if expected_raw else 3,
        min_answers=int(min_answers_raw) if min_answers_raw else DEFAULT_MIN_ANSWERS,
        max_rounds=int(max_rounds_raw) if max_rounds_raw else None,
        privacy_budget=budget,
        token=os.getenv("TINSEL_FL_TOKEN", "").strip(),
    )
    return create_coordinator_app(config)
