"""Tests for converting learner responses into interactions."""

import pytest

from tinsel_edu.assessment import response_to_interaction
from tinsel_edu.data import Interaction
from tinsel_edu.questions import Question
from tinsel_edu.responses import LearnerResponse


def make_question() -> Question:
    """Create a valid question for testing."""

    return Question(
        question_id="q1",
        concept_id="algebra",
        prompt="What is 2 + 2?",
        difficulty=0.4,
        options=("3", "4", "5"),
        correct_answer="4",
    )


def make_response() -> LearnerResponse:
    """Create a valid learner response for testing."""

    return LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="4",
        is_correct=True,
        timestamp=1_800_000_000,
    )


def test_response_is_converted_to_interaction() -> None:
    interaction = response_to_interaction(
        make_response(),
        make_question(),
        "institution1",
    )

    assert isinstance(interaction, Interaction)
    assert interaction.learner_id == "learner1"
    assert interaction.school_id == "institution1"
    assert interaction.concept_id == "algebra"
    assert interaction.question_id == "q1"
    assert interaction.difficulty == 0.4
    assert interaction.correct is True
    assert interaction.timestamp == 1_800_000_000


def test_incorrect_response_is_preserved() -> None:
    response = LearnerResponse(
        response_id="r2",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="5",
        is_correct=False,
        timestamp=1_800_000_100,
    )

    interaction = response_to_interaction(
        response,
        make_question(),
        "institution1",
    )

    assert interaction.correct is False


def test_question_mismatch_is_rejected() -> None:
    question = Question(
        question_id="q2",
        concept_id="algebra",
        prompt="What is 3 + 3?",
        difficulty=0.5,
        options=("5", "6", "7"),
        correct_answer="6",
    )

    with pytest.raises(ValueError, match="does not match"):
        response_to_interaction(
            make_response(),
            question,
            "institution1",
        )


@pytest.mark.parametrize("school_id", ["", "   "])
def test_empty_school_id_is_rejected(school_id: str) -> None:
    with pytest.raises(ValueError, match="school_id"):
        response_to_interaction(
            make_response(),
            make_question(),
            school_id,
        )
