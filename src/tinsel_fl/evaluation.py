"""Score difficulty-calibration approaches against a simulation's hidden truth.

Three ways of choosing each question's difficulty are compared:

* ``authored``: keep the author's ``d`` (what Tinsel does today);
* ``local``: each school calibrates from its own answers only;
* ``centralised``: calibrate once from every school's raw answers pooled
  together. This is an upper bound for the experiment only. Pooling raw
  learner data is never done in the product;
* ``federated``: schools share only per-question statistics (see
  ``federated``), with a minimum number of answers and optional noise.

For each school two things are measured:

* difficulty error: mean absolute gap between the ``d`` the school would use
  and the hidden true ``d``, over the questions the school's learners answered;
* spotting mislabelled questions: a question is truly mislabelled when its
  authored ``d`` is at least ``MISLABEL_GAP`` from the true ``d``, and an
  approach flags it when its ``d`` moved at least ``MISLABEL_GAP`` from the
  authored one. Recall is the share of truly mislabelled questions flagged;
  precision the share of flags that were right;
* mastery: the unchanged mastery estimator is re-run on the school's answers
  with each approach's ``d``. Its estimates are compared with the hidden true
  mastery (mean absolute error) and with the 0.70 "mastered" line (agreement).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from tinsel_edu.data import Interaction
from tinsel_edu.mastery import estimate_mastery

from .calibration import (
    DEFAULT_PRIOR_SD,
    CalibrationResult,
    Response,
    calibrate_difficulties,
)
from .federated import (
    DEFAULT_MIN_ANSWERS,
    FederatedResult,
    SchoolClient,
    federated_calibration,
)
from .privacy import PrivacyAccounting, PrivacyBudget
from .simulation import (
    MASTERY_PROBABILITY,
    DownstreamMetrics,
    SimulatedSchool,
    SimulatedWorld,
    SimulationConfig,
    simulate_downstream,
)

AUTHORED = "authored"
LOCAL = "local"
CENTRALISED = "centralised"
FEDERATED = "federated"
APPROACHES = (AUTHORED, LOCAL, CENTRALISED, FEDERATED)

# A gap of 0.25 on the 0 to 1 scale is one logit: a clearly wrong label.
MISLABEL_GAP = 0.25


@dataclass(frozen=True)
class ApproachScore:
    """How one approach did for one school."""

    difficulty_error: float
    # None when there was nothing to measure (no mislabelled questions, or
    # no flags).
    mislabel_recall: float | None
    mislabel_precision: float | None
    mastery_error: float
    mastered_agreement: float
    downstream: DownstreamMetrics | None = None


@dataclass(frozen=True)
class SchoolReport:
    """One school's size and every approach's score."""

    school_id: str
    learners: int
    answers: int
    questions_used: int
    scores: dict[str, ApproachScore]


def responses_from(interactions: Sequence[Interaction]) -> list[Response]:
    """Reduce interactions to what calibration needs.

    Learner keys include the school, so pooled data never merges two schools'
    learners.
    """

    return [
        Response(
            learner_key=f"{row.school_id}/{row.learner_id}",
            question_id=row.question_id,
            correct=row.correct,
        )
        for row in interactions
    ]


def calibrate_locally(
    school: SimulatedSchool,
    authored: Mapping[str, float],
    prior_sd: float = DEFAULT_PRIOR_SD,
) -> CalibrationResult:
    """Calibrate using one school's own answers only."""

    return calibrate_difficulties(
        responses_from(school.interactions), authored, prior_sd=prior_sd
    )


def calibrate_centrally(
    world: SimulatedWorld, prior_sd: float = DEFAULT_PRIOR_SD
) -> CalibrationResult:
    """Calibrate using every school's raw answers pooled (simulation only)."""

    pooled = [row for school in world.schools for row in school.interactions]

    return calibrate_difficulties(
        responses_from(pooled), world.authored_difficulty, prior_sd=prior_sd
    )


def calibrate_federated(
    world: SimulatedWorld,
    prior_sd: float = DEFAULT_PRIOR_SD,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    privacy_budget: PrivacyBudget | None = None,
    max_rounds: int | None = None,
) -> FederatedResult:
    """Calibrate with federated rounds: no raw answers leave a school."""

    clients = [
        SchoolClient(school.spec.school_id, responses_from(school.interactions))
        for school in world.schools
    ]

    return federated_calibration(
        clients,
        world.authored_difficulty,
        min_answers=min_answers,
        noise_sd=noise_sd,
        prior_sd=prior_sd,
        max_rounds=max_rounds,
        seed=world.seed,
        privacy_budget=privacy_budget,
    )


def difficulties_in_use(
    authored: Mapping[str, float], calibrated: Mapping[str, float]
) -> dict[str, float]:
    """Calibrated ``d`` where there is one, authored ``d`` everywhere else."""

    return {**authored, **calibrated}


def difficulties_with_fallback(
    authored: Mapping[str, float],
    local: Mapping[str, float],
    federated: Mapping[str, float],
) -> dict[str, float]:
    """Federated ``d`` where shared, falling back to local ``d``, then authored."""

    return {**authored, **local, **federated}


def score_school(
    school: SimulatedSchool,
    difficulties: Mapping[str, float],
    true_difficulty: Mapping[str, float],
    authored: Mapping[str, float],
    downstream: DownstreamMetrics | None = None,
) -> ApproachScore:
    """Score one school using the given ``d`` for every question."""

    used = sorted({row.question_id for row in school.interactions})

    if not used:
        raise ValueError(f"{school.spec.school_id} has no answers to score")

    difficulty_error = sum(
        abs(difficulties[question_id] - true_difficulty[question_id])
        for question_id in used
    ) / len(used)

    mislabelled = {
        question_id
        for question_id in used
        if abs(authored[question_id] - true_difficulty[question_id]) >= MISLABEL_GAP
    }
    flagged = {
        question_id
        for question_id in used
        if abs(difficulties[question_id] - authored[question_id]) >= MISLABEL_GAP
    }
    caught = len(mislabelled & flagged)

    relabelled = [
        replace(row, difficulty=difficulties[row.question_id])
        for row in school.interactions
    ]
    estimates = estimate_mastery(relabelled)

    gaps = []
    agreements = 0

    for key, truth in school.true_mastery.items():
        estimate = estimates[key]
        gaps.append(abs(estimate - truth))

        if (estimate >= MASTERY_PROBABILITY) == (truth >= MASTERY_PROBABILITY):
            agreements += 1

    return ApproachScore(
        difficulty_error=difficulty_error,
        mislabel_recall=caught / len(mislabelled) if mislabelled else None,
        mislabel_precision=caught / len(flagged) if flagged else None,
        mastery_error=sum(gaps) / len(gaps),
        mastered_agreement=agreements / len(gaps),
        downstream=downstream,
    )


@dataclass(frozen=True)
class WorldReport:
    """Every school's scores plus what the federated rounds cost."""

    schools: list[SchoolReport]
    federated_rounds: int
    federated_numbers_shared: int
    privacy: PrivacyAccounting | None = None


def evaluate(
    world: SimulatedWorld,
    prior_sd: float = DEFAULT_PRIOR_SD,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    local_fallback: bool = True,
    privacy_budget: PrivacyBudget | None = None,
    max_rounds: int | None = None,
    include_downstream: bool = False,
    downstream_config: SimulationConfig | None = None,
) -> list[SchoolReport]:
    """Score every approach's difficulty for every school."""

    return evaluate_world(
        world,
        prior_sd=prior_sd,
        min_answers=min_answers,
        noise_sd=noise_sd,
        local_fallback=local_fallback,
        privacy_budget=privacy_budget,
        max_rounds=max_rounds,
        include_downstream=include_downstream,
        downstream_config=downstream_config,
    ).schools


def evaluate_world(
    world: SimulatedWorld,
    prior_sd: float = DEFAULT_PRIOR_SD,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    local_fallback: bool = True,
    privacy_budget: PrivacyBudget | None = None,
    max_rounds: int | None = None,
    include_downstream: bool = False,
    downstream_config: SimulationConfig | None = None,
) -> WorldReport:
    """Score every approach for every school and record the federated cost."""

    authored = world.authored_difficulty
    truth = world.true_difficulty
    central = difficulties_in_use(
        authored, calibrate_centrally(world, prior_sd).difficulties
    )
    federated_result = calibrate_federated(
        world,
        prior_sd=prior_sd,
        min_answers=min_answers,
        noise_sd=noise_sd,
        privacy_budget=privacy_budget,
        max_rounds=max_rounds,
    )
    federated_shared = federated_result.difficulties
    federated_no_fallback = difficulties_in_use(authored, federated_shared)

    reports = []

    for index, school in enumerate(world.schools):
        local_calibrated = calibrate_locally(school, authored, prior_sd).difficulties
        local = difficulties_in_use(authored, local_calibrated)
        federated = (
            difficulties_with_fallback(authored, local_calibrated, federated_shared)
            if local_fallback
            else federated_no_fallback
        )
        options = {
            AUTHORED: authored,
            LOCAL: local,
            CENTRALISED: central,
            FEDERATED: federated,
        }
        eval_seed = world.seed * 1009 + index + 1

        reports.append(
            SchoolReport(
                school_id=school.spec.school_id,
                learners=school.spec.learners,
                answers=len(school.interactions),
                questions_used=len({row.question_id for row in school.interactions}),
                scores={
                    name: score_school(
                        school,
                        options[name],
                        truth,
                        authored,
                        downstream=(
                            simulate_downstream(
                                world,
                                school.spec,
                                options[name],
                                config=downstream_config,
                                seed=eval_seed,
                            )
                            if include_downstream
                            else None
                        ),
                    )
                    for name in APPROACHES
                },
            )
        )

    return WorldReport(
        schools=reports,
        federated_rounds=federated_result.rounds,
        federated_numbers_shared=federated_result.numbers_shared,
        privacy=federated_result.privacy,
    )
