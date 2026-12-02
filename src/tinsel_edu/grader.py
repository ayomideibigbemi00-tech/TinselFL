"""Grade learner answers against registered question answers."""

import re

from .questions import Question
from .responses import LearnerResponse


def normalize_answer(answer: str) -> str:
    """Normalize an answer for consistent comparison."""

    return re.sub(r"\s+", " ", answer.strip()).casefold()


def grade_response(
    question: Question,
    response_id: str,
    learner_id: str,
    submitted_answer: str,
    timestamp: int,
) -> LearnerResponse:
    """Grade an answer and return a recorded learner response."""

    if not submitted_answer.strip():
        raise ValueError("submitted_answer cannot be empty")

    if not question.correct_answer.strip():
        raise ValueError("Cannot grade a question without a correct answer")

    is_correct = normalize_answer(submitted_answer) == normalize_answer(
        question.correct_answer
    )

    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question.question_id,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        timestamp=timestamp,
    )
