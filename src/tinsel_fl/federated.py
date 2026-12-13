"""Federated question-difficulty calibration across schools.

Each school keeps its learners' answers and abilities to itself. In every
round:

1. the coordinator sends every school the current shared difficulties (on the
   logit scale, see ``calibration``);
2. each school takes one Newton step for its own learners' abilities, then
   sums, per question, the likelihood gradient and curvature over its own
   answers (``question_statistics``);
3. each school shares only those sums, and only for questions its learners
   answered at least ``min_answers`` times, optionally with random noise added;
4. the coordinator adds the sums up across schools and takes one Newton step
   per question, with the same prior towards the authored difficulty as
   ``calibrate_difficulties``.

Raw answers and learner abilities never leave a school. With
``min_answers=1`` and no noise, the result matches centralised calibration of
the pooled answers, because the sums add up exactly.

Privacy note: the minimum-answers rule stops a school sharing statistics that
describe one or two learners. The noise makes each shared number less exact.
Neither is a formal differential-privacy guarantee; that would need a noise
level set from a privacy budget, which is future work.
"""

import random
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .calibration import (
    DEFAULT_ABILITY_SD,
    DEFAULT_MAX_ITERATIONS,
    DEFAULT_PRIOR_SD,
    DEFAULT_TOLERANCE,
    QuestionStatistics,
    Response,
    difficulty_to_logit,
    logit_to_difficulty,
    newton_logit_step,
    question_statistics,
    update_abilities,
)

DEFAULT_MIN_ANSWERS = 10
# Numbers a school sends per shared question: gradient, curvature, answers.
NUMBERS_PER_QUESTION = 3


class SchoolClient:
    """One school's side of federated calibration.

    Holds the school's answers and its learners' abilities. Only
    ``share_statistics`` produces anything that leaves the school.
    """

    def __init__(
        self,
        school_id: str,
        responses: Iterable[Response],
        ability_sd: float = DEFAULT_ABILITY_SD,
    ) -> None:
        if not school_id.strip():
            raise ValueError("school_id cannot be empty")

        if ability_sd <= 0:
            raise ValueError("ability_sd must be positive")

        self.school_id = school_id
        self._responses = list(responses)
        self._ability_sd = ability_sd
        self._abilities = {row.learner_key: 0.0 for row in self._responses}

    @property
    def question_ids(self) -> set[str]:
        """Questions this school's learners answered."""

        return {row.question_id for row in self._responses}

    def share_statistics(
        self,
        logits: Mapping[str, float],
        min_answers: int,
        noise_sd: float,
        rng: random.Random,
    ) -> dict[str, QuestionStatistics]:
        """Update local abilities, then return the statistics to share."""

        if not self._responses:
            return {}

        self._abilities = update_abilities(
            self._responses, self._abilities, logits, self._ability_sd
        )
        local = question_statistics(self._responses, self._abilities, logits)
        shared = {}

        for question_id in sorted(local):
            item = local[question_id]

            if item.answers < min_answers:
                continue

            if noise_sd > 0:
                item = QuestionStatistics(
                    gradient=item.gradient + rng.gauss(0.0, noise_sd),
                    curvature=max(0.0, item.curvature + rng.gauss(0.0, noise_sd)),
                    answers=item.answers,
                )

            shared[question_id] = item

        return shared


@dataclass(frozen=True)
class FederatedResult:
    """Shared difficulties, plus what the rounds cost."""

    # Only questions that at least one school shared statistics for.
    difficulties: dict[str, float]
    answer_counts: dict[str, int]
    rounds: int
    converged: bool
    # Numbers sent from schools to the coordinator over all rounds.
    numbers_shared: int


def federated_calibration(
    clients: Iterable[SchoolClient],
    prior_difficulties: Mapping[str, float],
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    prior_sd: float = DEFAULT_PRIOR_SD,
    max_rounds: int = DEFAULT_MAX_ITERATIONS,
    tolerance: float = DEFAULT_TOLERANCE,
    seed: int = 0,
) -> FederatedResult:
    """Run federated rounds until the shared difficulties settle."""

    school_list = list(clients)

    if not school_list:
        raise ValueError("At least one school is needed")

    if min_answers < 1:
        raise ValueError("min_answers must be at least 1")

    if noise_sd < 0:
        raise ValueError("noise_sd cannot be negative")

    if prior_sd <= 0:
        raise ValueError("prior_sd must be positive")

    if max_rounds < 1:
        raise ValueError("max_rounds must be at least 1")

    question_ids = set().union(*(client.question_ids for client in school_list))
    unknown = question_ids - set(prior_difficulties)

    if unknown:
        raise KeyError(f"No authored difficulty for questions: {sorted(unknown)}")

    prior_logits = {
        question_id: difficulty_to_logit(prior_difficulties[question_id])
        for question_id in question_ids
    }
    logits = dict(prior_logits)
    rng = random.Random(seed)
    shared_ids: set[str] = set()
    counts: dict[str, int] = {}
    numbers_shared = 0
    converged = False
    rounds = 0

    for rounds in range(1, max_rounds + 1):
        gradient: dict[str, float] = defaultdict(float)
        curvature: dict[str, float] = defaultdict(float)
        answers: dict[str, int] = defaultdict(int)

        for client in school_list:
            shared = client.share_statistics(logits, min_answers, noise_sd, rng)
            numbers_shared += NUMBERS_PER_QUESTION * len(shared)

            for question_id, item in shared.items():
                gradient[question_id] += item.gradient
                curvature[question_id] += item.curvature
                answers[question_id] += item.answers

        largest_step = 0.0

        for question_id, answer_count in answers.items():
            combined = QuestionStatistics(
                gradient=gradient[question_id],
                curvature=curvature[question_id],
                answers=answer_count,
            )
            new_logit = newton_logit_step(
                logits[question_id], prior_logits[question_id], combined, prior_sd
            )
            largest_step = max(largest_step, abs(new_logit - logits[question_id]))
            logits[question_id] = new_logit

        shared_ids |= set(answers)
        counts = dict(answers)

        # With noise the steps rarely fall below the tolerance, so noisy runs
        # usually use every round.
        if largest_step < tolerance:
            converged = True
            break

    return FederatedResult(
        difficulties={
            question_id: logit_to_difficulty(logits[question_id])
            for question_id in sorted(shared_ids)
        },
        answer_counts=counts,
        rounds=rounds,
        converged=converged,
        numbers_shared=numbers_shared,
    )
