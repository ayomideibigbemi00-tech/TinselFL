"""Estimate question difficulty from learners' answers.

Tinsel stores each question's difficulty ``d`` as a number from 0 (easy) to 1
(hard), set by an author or the AI generator. The mastery estimator trusts it,
so a wrong ``d`` gives a wrong mastery estimate. Answer data can correct it.

Calibration fits a simple item-response model (Rasch, one parameter):

    P(correct) = 1 / (1 + exp(-(ability - b)))

with one ``ability`` per learner and one ``b`` per question. ``b`` lives on a
logit scale and maps to ``d`` linearly (``difficulty_to_logit``). This model
is used only to estimate ``d``. It does not replace the mastery estimator.

The fit is a maximum a posteriori estimate with Gaussian priors:

* each question's ``b`` is pulled towards its authored difficulty
  (``prior_sd``), so a question with few answers keeps roughly its authored
  ``d`` instead of jumping to an extreme;
* each learner's ability is pulled towards 0 (``ability_sd``).

It alternates one Newton step per learner ability and one per question,
which needs nothing beyond the standard library.

The question step is written as sums of per-question statistics
(``question_statistics``). A federated round will add those statistics up
across schools instead of pooling raw answers.
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

# d = 0 maps to b = -2, d = 0.5 to b = 0 and d = 1 to b = +2 (logits).
LOGIT_SCALE = 4.0

DEFAULT_PRIOR_SD = 0.75
DEFAULT_ABILITY_SD = 1.0
DEFAULT_MAX_ITERATIONS = 100
DEFAULT_TOLERANCE = 1e-4


@dataclass(frozen=True, slots=True)
class Response:
    """One answer, reduced to what calibration needs."""

    learner_key: str
    question_id: str
    correct: bool


@dataclass(frozen=True, slots=True)
class QuestionStatistics:
    """Likelihood gradient and curvature for one question's ``b``.

    ``gradient`` is the sum of (p - y) and ``curvature`` the sum of p(1 - p)
    over the question's answers, at the current abilities and ``b``. Both
    exclude the prior, which the coordinator adds once.
    """

    gradient: float
    curvature: float
    answers: int


@dataclass(frozen=True)
class CalibrationResult:
    """Calibrated difficulties and how much data each one rests on."""

    difficulties: dict[str, float]
    answer_counts: dict[str, int]
    abilities: dict[str, float]
    iterations: int
    converged: bool


def difficulty_to_logit(difficulty: float) -> float:
    """Map a 0 to 1 difficulty to the model's logit scale."""

    if not 0.0 <= difficulty <= 1.0:
        raise ValueError("difficulty must be between 0 and 1")

    return LOGIT_SCALE * (difficulty - 0.5)


def logit_to_difficulty(logit: float) -> float:
    """Map a logit back to a 0 to 1 difficulty, clamped to that range."""

    return min(1.0, max(0.0, 0.5 + logit / LOGIT_SCALE))


def probability_correct(ability: float, logit: float) -> float:
    """Rasch probability that a learner answers a question correctly."""

    exponent = logit - ability

    # Guard against overflow for extreme values.
    if exponent > 35:
        return math.exp(-exponent)

    return 1.0 / (1.0 + math.exp(exponent))


def question_statistics(
    responses: Iterable[Response],
    abilities: Mapping[str, float],
    logits: Mapping[str, float],
) -> dict[str, QuestionStatistics]:
    """Sum each question's gradient and curvature over these answers."""

    gradient: dict[str, float] = defaultdict(float)
    curvature: dict[str, float] = defaultdict(float)
    answers: dict[str, int] = defaultdict(int)

    for response in responses:
        p = probability_correct(
            abilities[response.learner_key], logits[response.question_id]
        )
        gradient[response.question_id] += p - (1.0 if response.correct else 0.0)
        curvature[response.question_id] += p * (1.0 - p)
        answers[response.question_id] += 1

    return {
        question_id: QuestionStatistics(
            gradient=gradient[question_id],
            curvature=curvature[question_id],
            answers=answers[question_id],
        )
        for question_id in answers
    }


def newton_logit_step(
    logit: float,
    prior_logit: float,
    statistics: QuestionStatistics,
    prior_sd: float,
) -> float:
    """Return a question's next ``b`` after one Newton step with its prior."""

    precision = 1.0 / (prior_sd * prior_sd)
    gradient = statistics.gradient - (logit - prior_logit) * precision
    curvature = statistics.curvature + precision

    return logit + gradient / curvature


def update_abilities(
    responses: Iterable[Response],
    abilities: Mapping[str, float],
    logits: Mapping[str, float],
    ability_sd: float,
) -> dict[str, float]:
    """Take one Newton step for every learner's ability."""

    gradient: dict[str, float] = defaultdict(float)
    curvature: dict[str, float] = defaultdict(float)

    for response in responses:
        ability = abilities[response.learner_key]
        p = probability_correct(ability, logits[response.question_id])
        gradient[response.learner_key] += (1.0 if response.correct else 0.0) - p
        curvature[response.learner_key] += p * (1.0 - p)

    precision = 1.0 / (ability_sd * ability_sd)
    updated = dict(abilities)

    for learner_key, ability in abilities.items():
        step_gradient = gradient[learner_key] - ability * precision
        step_curvature = curvature[learner_key] + precision
        updated[learner_key] = ability + step_gradient / step_curvature

    return updated


def calibrate_difficulties(
    responses: Iterable[Response],
    prior_difficulties: Mapping[str, float],
    prior_sd: float = DEFAULT_PRIOR_SD,
    ability_sd: float = DEFAULT_ABILITY_SD,
    max_iterations: int = DEFAULT_MAX_ITERATIONS,
    tolerance: float = DEFAULT_TOLERANCE,
) -> CalibrationResult:
    """Estimate every answered question's difficulty from these answers.

    ``prior_difficulties`` holds the authored ``d`` of every question that
    appears in ``responses``. Only answered questions are returned.
    """

    if prior_sd <= 0 or ability_sd <= 0:
        raise ValueError("prior_sd and ability_sd must be positive")

    if max_iterations < 1:
        raise ValueError("max_iterations must be at least 1")

    rows = list(responses)

    if not rows:
        raise ValueError("At least one response is needed to calibrate")

    unknown = {row.question_id for row in rows} - set(prior_difficulties)

    if unknown:
        raise KeyError(f"No authored difficulty for questions: {sorted(unknown)}")

    prior_logits = {
        question_id: difficulty_to_logit(prior_difficulties[question_id])
        for question_id in {row.question_id for row in rows}
    }
    logits = dict(prior_logits)
    abilities = {row.learner_key: 0.0 for row in rows}

    converged = False
    iterations = 0
    counts: dict[str, int] = {}

    for iterations in range(1, max_iterations + 1):
        abilities = update_abilities(rows, abilities, logits, ability_sd)
        statistics = question_statistics(rows, abilities, logits)
        counts = {question_id: item.answers for question_id, item in statistics.items()}

        largest_step = 0.0

        for question_id, item in statistics.items():
            new_logit = newton_logit_step(
                logits[question_id], prior_logits[question_id], item, prior_sd
            )
            largest_step = max(largest_step, abs(new_logit - logits[question_id]))
            logits[question_id] = new_logit

        if largest_step < tolerance:
            converged = True
            break

    return CalibrationResult(
        difficulties={
            question_id: logit_to_difficulty(logit)
            for question_id, logit in logits.items()
        },
        answer_counts=counts,
        abilities=abilities,
        iterations=iterations,
        converged=converged,
    )
