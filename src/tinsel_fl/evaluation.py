"""Score difficulty-calibration approaches against a simulation's hidden truth.

Three ways of choosing each question's difficulty are compared:

* ``authored``: keep the author's ``d`` (what Tinsel does today);
* ``local``: each school calibrates from its own answers only;
* ``centralised``: calibrate once from every school's raw answers pooled
  together. This is an upper bound for the experiment only. Pooling raw
  learner data is never done in the product.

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
from .simulation import MASTERY_PROBABILITY, SimulatedSchool, SimulatedWorld

AUTHORED = "authored"
LOCAL = "local"
CENTRALISED = "centralised"
APPROACHES = (AUTHORED, LOCAL, CENTRALISED)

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


def difficulties_in_use(
    authored: Mapping[str, float], calibrated: Mapping[str, float]
) -> dict[str, float]:
    """Calibrated ``d`` where there is one, authored ``d`` everywhere else."""

    return {**authored, **calibrated}


def score_school(
    school: SimulatedSchool,
    difficulties: Mapping[str, float],
    true_difficulty: Mapping[str, float],
    authored: Mapping[str, float],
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
    )


def evaluate(
    world: SimulatedWorld, prior_sd: float = DEFAULT_PRIOR_SD
) -> list[SchoolReport]:
    """Score authored, local-only and centralised difficulty for every school."""

    authored = world.authored_difficulty
    truth = world.true_difficulty
    central = difficulties_in_use(
        authored, calibrate_centrally(world, prior_sd).difficulties
    )

    reports = []

    for school in world.schools:
        local = difficulties_in_use(
            authored, calibrate_locally(school, authored, prior_sd).difficulties
        )
        options = {AUTHORED: authored, LOCAL: local, CENTRALISED: central}

        reports.append(
            SchoolReport(
                school_id=school.spec.school_id,
                learners=school.spec.learners,
                answers=len(school.interactions),
                questions_used=len({row.question_id for row in school.interactions}),
                scores={
                    name: score_school(school, options[name], truth, authored)
                    for name in APPROACHES
                },
            )
        )

    return reports
