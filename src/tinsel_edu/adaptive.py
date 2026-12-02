"""Adjust question difficulty based on recent learner performance."""

from collections.abc import Iterable

from .data import Interaction
from .questions import Question


def adjust_difficulty(
    interactions: Iterable[Interaction],
    learner_id: str,
    concept_id: str,
    starting_difficulty: float,
    window_size: int = 5,
    minimum_attempts: int = 3,
) -> float:
    """Adjust target difficulty using a learner's recent performance."""

    if not learner_id.strip():
        raise ValueError("learner_id cannot be empty")

    if not concept_id.strip():
        raise ValueError("concept_id cannot be empty")

    if not 0.0 <= starting_difficulty <= 1.0:
        raise ValueError("starting_difficulty must be between 0 and 1")

    if window_size <= 0:
        raise ValueError("window_size must be positive")

    if not 1 <= minimum_attempts <= window_size:
        raise ValueError("minimum_attempts must be between 1 and window_size")

    learner_attempts = [
        interaction
        for interaction in interactions
        if (
            interaction.learner_id == learner_id
            and interaction.concept_id == concept_id
        )
    ]

    learner_attempts.sort(
        key=lambda interaction: (
            interaction.timestamp,
            interaction.question_id,
        )
    )

    recent_attempts = learner_attempts[-window_size:]

    if len(recent_attempts) < minimum_attempts:
        return starting_difficulty

    accuracy = sum(attempt.correct for attempt in recent_attempts) / len(
        recent_attempts
    )

    adjustment = 0.0

    if accuracy >= 0.80:
        adjustment = 0.10
    elif accuracy <= 0.40:
        adjustment = -0.10

    adjusted_difficulty = starting_difficulty + adjustment

    return round(
        max(0.1, min(0.9, adjusted_difficulty)),
        2,
    )


def select_adaptive_question(
    questions: Iterable[Question],
    answered_question_ids: set[str],
    target_difficulty: float,
    concept_id: str,
) -> Question | None:
    """Select the unanswered question closest to the target difficulty."""

    if not 0.0 <= target_difficulty <= 1.0:
        raise ValueError("target_difficulty must be between 0 and 1")

    if not concept_id.strip():
        raise ValueError("concept_id cannot be empty")

    unanswered_questions = [
        question
        for question in questions
        if (
            question.concept_id == concept_id
            and question.question_id not in answered_question_ids
        )
    ]

    if not unanswered_questions:
        return None

    return min(
        unanswered_questions,
        key=lambda question: (
            abs(question.difficulty - target_difficulty),
            question.question_id,
        ),
    )
