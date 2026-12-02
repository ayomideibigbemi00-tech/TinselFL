"""Estimate learner mastery of educational concepts."""

from collections import defaultdict
from collections.abc import Iterable

from .data import Interaction


def estimate_mastery(
    interactions: Iterable[Interaction],
    prior_strength: float = 2.0,
    prior_mean: float = 0.5,
) -> dict[tuple[str, str], float]:
    """Estimate mastery using difficulty-weighted evidence.

    Each attempt is weighted by how informative it is about mastery:

    * A correct answer is stronger evidence the harder the question, so it
      carries weight ``0.5 + difficulty``.
    * An incorrect answer is stronger evidence of low mastery the easier the
      question, so it carries weight ``1.5 - difficulty``.

    Both weights range from 0.5 to 1.5 and are equal at difficulty 0.5.
    """

    if prior_strength <= 0:
        raise ValueError("prior_strength must be positive")

    if not 0.0 <= prior_mean <= 1.0:
        raise ValueError("prior_mean must be between 0 and 1")

    counts: dict[tuple[str, str], list[float]] = defaultdict(lambda: [0.0, 0.0])

    for interaction in interactions:
        key = (interaction.learner_id, interaction.concept_id)

        if interaction.correct:
            weight = 0.5 + interaction.difficulty
            counts[key][0] += weight
        else:
            weight = 1.5 - interaction.difficulty

        counts[key][1] += weight

    estimates = {}

    for key, (weighted_correct, weighted_attempts) in counts.items():
        mastery = (weighted_correct + prior_strength * prior_mean) / (
            weighted_attempts + prior_strength
        )

        estimates[key] = mastery

    return estimates
