"""Build learner progress reports from stored assessment records."""

from collections import defaultdict
from collections.abc import Iterable

from .data import Interaction
from .mastery import estimate_mastery
from .responses import LearnerResponse


def build_progress_report(
    learner_id: str,
    responses: Iterable[LearnerResponse],
    interactions: Iterable[Interaction],
) -> dict[str, object]:
    """Build a learner's overall progress and concept-level breakdown."""

    learner_responses = [
        response for response in responses if response.learner_id == learner_id
    ]

    learner_interactions = [
        interaction
        for interaction in interactions
        if interaction.learner_id == learner_id
    ]

    concept_by_question = {
        interaction.question_id: interaction.concept_id
        for interaction in learner_interactions
    }

    concept_stats: dict[str, dict[str, int]] = defaultdict(
        lambda: {"attempts": 0, "correct": 0}
    )

    for interaction in learner_interactions:
        stats = concept_stats[interaction.concept_id]
        stats["attempts"] += 1

        if interaction.correct:
            stats["correct"] += 1

    mastery_estimates = estimate_mastery(learner_interactions)

    concept_progress = {}

    for concept_id, stats in concept_stats.items():
        attempts = stats["attempts"]
        correct = stats["correct"]

        concept_progress[concept_id] = {
            "attempts": attempts,
            "correct": correct,
            "incorrect": attempts - correct,
            "accuracy": correct / attempts,
            "mastery": mastery_estimates[(learner_id, concept_id)],
        }

    learner_responses.sort(
        key=lambda response: (response.timestamp, response.response_id)
    )

    history = [
        {
            "response_id": response.response_id,
            "question_id": response.question_id,
            "concept_id": concept_by_question.get(response.question_id),
            "submitted_answer": response.submitted_answer,
            "is_correct": response.is_correct,
            "timestamp": response.timestamp,
        }
        for response in learner_responses
    ]

    total_attempts = len(learner_responses)
    correct_answers = sum(response.is_correct for response in learner_responses)

    return {
        "learner_id": learner_id,
        "total_attempts": total_attempts,
        "correct_answers": correct_answers,
        "incorrect_answers": total_attempts - correct_answers,
        "accuracy": (correct_answers / total_attempts if total_attempts else 0.0),
        "concepts": concept_progress,
        "history": history,
    }
