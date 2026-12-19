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

Privacy note: with only ``noise_sd`` (no privacy budget) the minimum-answers
rule and the noise are heuristics, not a formal guarantee: answer counts are
exact and the threshold uses them. With a ``PrivacyBudget`` the school instead
releases Gaussian-noised gradient, curvature and count sums for every question
it was asked about, and applies ``min_answers`` to the noisy count, which gives
the (epsilon, delta)-DP guarantee described in ``privacy``.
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
    probability_correct,
    question_statistics,
    update_abilities,
)
from .privacy import (
    DEFAULT_DP_ROUNDS,
    PrivacyAccounting,
    PrivacyBudget,
    account_privacy,
    calibrate_gaussian_mechanism,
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
        privacy_budget: PrivacyBudget | None = None,
        gradient_noise_sd: float | None = None,
        curvature_noise_sd: float | None = None,
        count_noise_sd: float | None = None,
    ) -> dict[str, QuestionStatistics]:
        """Update local abilities, then return the statistics to share."""

        if privacy_budget is not None:
            return self._share_private_statistics(
                logits,
                min_answers,
                rng,
                privacy_budget,
                gradient_noise_sd,
                curvature_noise_sd,
                count_noise_sd,
            )

        if not self._responses:
            return {}

        self._abilities = update_abilities(
            self._responses, self._abilities, logits, self._ability_sd
        )
        local = question_statistics(self._responses, self._abilities, logits)
        g_sd = gradient_noise_sd if gradient_noise_sd is not None else noise_sd
        h_sd = curvature_noise_sd if curvature_noise_sd is not None else noise_sd
        shared = {}

        for question_id in sorted(local):
            item = local[question_id]

            if item.answers < min_answers:
                continue

            if g_sd > 0 or h_sd > 0:
                item = QuestionStatistics(
                    gradient=(
                        item.gradient + rng.gauss(0.0, g_sd)
                        if g_sd > 0
                        else item.gradient
                    ),
                    curvature=(
                        max(0.0, item.curvature + rng.gauss(0.0, h_sd))
                        if h_sd > 0
                        else item.curvature
                    ),
                    answers=item.answers,
                )

            shared[question_id] = item

        return shared

    def _share_private_statistics(
        self,
        logits: Mapping[str, float],
        min_answers: int,
        rng: random.Random,
        budget: PrivacyBudget,
        gradient_noise_sd: float | None,
        curvature_noise_sd: float | None,
        count_noise_sd: float | None,
    ) -> dict[str, QuestionStatistics]:
        """Release noised sums for every question in ``logits``.

        Every question the coordinator asked about gets noise, including ones
        this school has no answers for, and the ``min_answers`` rule is applied
        to the noisy count. So neither the numbers nor which questions are
        shared reveal an exact count.
        """

        if gradient_noise_sd is None or curvature_noise_sd is None:
            raise ValueError("A privacy budget needs gradient and curvature noise")

        if count_noise_sd is None:
            raise ValueError("A privacy budget needs answer-count noise")

        if self._responses:
            self._abilities = update_abilities(
                self._responses, self._abilities, logits, self._ability_sd
            )

        local = self._clipped_statistics(logits, budget)
        shared = {}

        for question_id in sorted(logits):
            item = local.get(question_id)
            gradient = item.gradient if item is not None else 0.0
            curvature = item.curvature if item is not None else 0.0
            count = float(item.answers) if item is not None else 0.0

            if count_noise_sd > 0:
                count += rng.gauss(0.0, count_noise_sd)

            if gradient_noise_sd > 0:
                gradient += rng.gauss(0.0, gradient_noise_sd)

            if curvature_noise_sd > 0:
                curvature += rng.gauss(0.0, curvature_noise_sd)

            if count < min_answers:
                continue

            shared[question_id] = QuestionStatistics(
                gradient=gradient,
                curvature=max(0.0, curvature),
                answers=max(min_answers, round(count)),
            )

        return shared

    def _clipped_statistics(
        self,
        logits: Mapping[str, float],
        budget: PrivacyBudget,
    ) -> dict[str, QuestionStatistics]:
        """Compute bounded per-question sums respecting ``budget``."""

        rows = self._responses
        if budget.unit == "learner":
            # Enforce at most one response per (learner, question) and at most
            # max_answers_per_learner questions per learner so the L2
            # sensitivity bound sqrt(K) * C holds strictly.
            per_learner: dict[str, dict[str, Response]] = defaultdict(dict)
            for row in rows:
                learner_map = per_learner[row.learner_key]
                if (
                    row.question_id in learner_map
                    or len(learner_map) < budget.max_answers_per_learner
                ):
                    learner_map[row.question_id] = row
            rows = [
                row
                for learner_map in per_learner.values()
                for row in learner_map.values()
            ]

        gradient: dict[str, float] = defaultdict(float)
        curvature: dict[str, float] = defaultdict(float)
        answers: dict[str, int] = defaultdict(int)
        g_clip = budget.gradient_clip
        h_clip = budget.curvature_clip

        for row in rows:
            p = probability_correct(
                self._abilities[row.learner_key], logits[row.question_id]
            )
            g = p - (1.0 if row.correct else 0.0)
            h = p * (1.0 - p)
            gradient[row.question_id] += max(-g_clip, min(g_clip, g))
            curvature[row.question_id] += min(h_clip, h)
            answers[row.question_id] += 1

        return {
            question_id: QuestionStatistics(
                gradient=gradient[question_id],
                curvature=curvature[question_id],
                answers=answers[question_id],
            )
            for question_id in answers
        }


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
    privacy: PrivacyAccounting | None = None


def federated_calibration(
    clients: Iterable[SchoolClient],
    prior_difficulties: Mapping[str, float],
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    prior_sd: float = DEFAULT_PRIOR_SD,
    max_rounds: int | None = None,
    tolerance: float = DEFAULT_TOLERANCE,
    seed: int = 0,
    privacy_budget: PrivacyBudget | None = None,
) -> FederatedResult:
    """Run federated rounds until the shared difficulties settle.

    Simulation only: the noise comes from ``random.Random(seed)`` so results
    can be reproduced, which also means anyone with the seed could remove it.
    Real schools use ``edge_worker``, which draws noise from ``secure_rng``.
    """

    school_list = list(clients)

    if not school_list:
        raise ValueError("At least one school is needed")

    if min_answers < 1:
        raise ValueError("min_answers must be at least 1")

    if noise_sd < 0:
        raise ValueError("noise_sd cannot be negative")

    if privacy_budget is not None and noise_sd > 0:
        raise ValueError("Specify either privacy_budget or noise_sd, not both")

    if prior_sd <= 0:
        raise ValueError("prior_sd must be positive")

    effective_max_rounds = (
        max_rounds
        if max_rounds is not None
        else (
            DEFAULT_DP_ROUNDS if privacy_budget is not None else DEFAULT_MAX_ITERATIONS
        )
    )

    if effective_max_rounds < 1:
        raise ValueError("max_rounds must be at least 1")

    noise_multiplier: float | None = None
    gradient_noise_sd: float | None = None
    curvature_noise_sd: float | None = None
    count_noise_sd: float | None = None

    if privacy_budget is not None:
        noise_multiplier, gradient_noise_sd, curvature_noise_sd = (
            calibrate_gaussian_mechanism(privacy_budget, effective_max_rounds)
        )
        count_noise_sd = noise_multiplier * privacy_budget.count_sensitivity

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

    for rounds in range(1, effective_max_rounds + 1):
        gradient: dict[str, float] = defaultdict(float)
        curvature: dict[str, float] = defaultdict(float)
        answers: dict[str, int] = defaultdict(int)

        for client in school_list:
            shared = client.share_statistics(
                logits,
                min_answers,
                noise_sd,
                rng,
                privacy_budget=privacy_budget,
                gradient_noise_sd=gradient_noise_sd,
                curvature_noise_sd=curvature_noise_sd,
                count_noise_sd=count_noise_sd,
            )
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

    privacy = (
        account_privacy(privacy_budget, noise_multiplier, rounds)
        if privacy_budget is not None and noise_multiplier is not None
        else None
    )

    return FederatedResult(
        difficulties={
            question_id: logit_to_difficulty(logits[question_id])
            for question_id in sorted(shared_ids)
        },
        answer_counts=counts,
        rounds=rounds,
        converged=converged,
        numbers_shared=numbers_shared,
        privacy=privacy,
    )
