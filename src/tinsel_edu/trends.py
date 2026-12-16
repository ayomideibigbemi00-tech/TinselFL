"""Calculate learner performance trends from assessment responses."""

import math
from collections.abc import Iterable

from .responses import LearnerResponse


def calculate_performance_trend(
    learner_id: str,
    responses: Iterable[LearnerResponse],
    window_size: int = 5,
    threshold: float = 0.10,
) -> dict[str, object]:
    """Compare recent learner performance with previous performance."""

    if window_size <= 0:
        raise ValueError("window_size must be positive")

    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")

    learner_responses = [
        response for response in responses if response.learner_id == learner_id
    ]

    learner_responses.sort(
        key=lambda response: (
            response.timestamp,
            response.response_id,
        )
    )

    required_attempts = window_size * 2

    if len(learner_responses) < required_attempts:
        return {
            "learner_id": learner_id,
            "trend": "insufficient_data",
            "previous_accuracy": None,
            "recent_accuracy": None,
            "change": None,
            "previous_attempts": 0,
            "recent_attempts": 0,
        }

    previous_responses = learner_responses[-required_attempts:-window_size]

    recent_responses = learner_responses[-window_size:]

    previous_accuracy = (
        sum(response.is_correct for response in previous_responses) / window_size
    )

    recent_accuracy = (
        sum(response.is_correct for response in recent_responses) / window_size
    )

    change = recent_accuracy - previous_accuracy

    if threshold == 0.0:
        if change > 0.0:
            trend = "improving"
        elif change < 0.0:
            trend = "declining"
        else:
            trend = "stable"
    elif change >= threshold or math.isclose(change, threshold, abs_tol=1e-12):
        trend = "improving"
    elif change <= -threshold or math.isclose(change, -threshold, abs_tol=1e-12):
        trend = "declining"
    else:
        trend = "stable"

    return {
        "learner_id": learner_id,
        "trend": trend,
        "previous_accuracy": previous_accuracy,
        "recent_accuracy": recent_accuracy,
        "change": change,
        "previous_attempts": window_size,
        "recent_attempts": window_size,
    }
