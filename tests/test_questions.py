"""Tests for educational question structures."""

import pytest

from tinsel_edu.questions import Question


def make_question(**overrides: object) -> Question:
    """Create a valid question for testing."""

    values = {
        "question_id": "q1",
        "concept_id": "algebra",
        "prompt": "What is 2 + 2?",
        "difficulty": 0.2,
        "question_type": "multiple_choice",
        "options": ("3", "4", "5"),
        "correct_answer": "4",
    }

    values.update(overrides)

    return Question(**values)


def test_valid_multiple_choice_question() -> None:
    question = make_question()

    assert question.question_id == "q1"
    assert question.concept_id == "algebra"
    assert question.correct_answer == "4"


def test_valid_short_answer_question() -> None:
    question = make_question(
        question_type="short_answer",
        options=(),
        correct_answer="4",
    )

    assert question.question_type == "short_answer"


def test_valid_true_false_question() -> None:
    question = make_question(
        question_type="true_false",
        options=(),
        correct_answer="True",
    )

    assert question.question_type == "true_false"


@pytest.mark.parametrize(
    "field",
    ["question_id", "concept_id", "prompt"],
)
def test_required_fields_cannot_be_empty(field: str) -> None:
    with pytest.raises(ValueError):
        make_question(**{field: ""})


@pytest.mark.parametrize("difficulty", [-0.1, 1.1])
def test_invalid_difficulty_is_rejected(difficulty: float) -> None:
    with pytest.raises(ValueError):
        make_question(difficulty=difficulty)


def test_unsupported_question_type_is_rejected() -> None:
    with pytest.raises(ValueError):
        make_question(question_type="essay")


def test_multiple_choice_requires_two_options() -> None:
    with pytest.raises(ValueError):
        make_question(options=("4",))


def test_multiple_choice_requires_correct_answer() -> None:
    with pytest.raises(ValueError):
        make_question(correct_answer="")


def test_correct_answer_must_be_an_available_option() -> None:
    with pytest.raises(ValueError):
        make_question(correct_answer="6")


@pytest.mark.parametrize("answer", ["Yes", "No", "1"])
def test_true_false_requires_valid_answer(answer: str) -> None:
    with pytest.raises(ValueError):
        make_question(
            question_type="true_false",
            options=(),
            correct_answer=answer,
        )
