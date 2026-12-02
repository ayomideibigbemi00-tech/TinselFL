"""Connect learner assessments to the mastery estimation system."""

from .data import Interaction
from .questions import Question
from .responses import LearnerResponse


def response_to_interaction(
    response: LearnerResponse,
    question: Question,
    school_id: str,
) -> Interaction:
    """Convert a learner response into a mastery interaction."""

    if response.question_id != question.question_id:
        raise ValueError("Response question ID does not match the supplied question")

    if not school_id.strip():
        raise ValueError("school_id cannot be empty")

    return Interaction(
        learner_id=response.learner_id,
        school_id=school_id,
        concept_id=question.concept_id,
        question_id=question.question_id,
        difficulty=question.difficulty,
        correct=response.is_correct,
        timestamp=response.timestamp,
    )
