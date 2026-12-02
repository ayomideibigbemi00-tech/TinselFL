"""Tests for learner response structures."""

import pytest

from tinsel_edu.responses import LearnerResponse


def make_response(**overrides: object) -> LearnerResponse:
    """Create a valid learner response for testing."""

    values = {
        "response_id": "r1",
        "learner_id": "learner1",
        "question_id": "q1",
        "submitted_answer": "4",
        "is_correct": True,
        "timestamp": 1_800_000_000,
    }

    values.update(overrides)

    return LearnerResponse(**values)


def test_valid_learner_response() -> None:
    response = make_response()

    assert response.response_id == "r1"
    assert response.learner_id == "learner1"
    assert response.question_id == "q1"
    assert response.submitted_answer == "4"
    assert response.is_correct is True


@pytest.mark.parametrize(
    "field",
    [
        "response_id",
        "learner_id",
        "question_id",
        "submitted_answer",
    ],
)
def test_required_fields_cannot_be_empty(field: str) -> None:
    with pytest.raises(ValueError):
        make_response(**{field: ""})


def test_negative_timestamp_is_rejected() -> None:
    with pytest.raises(ValueError):
        make_response(timestamp=-1)


def test_zero_timestamp_is_valid() -> None:
    response = make_response(timestamp=0)

    assert response.timestamp == 0


def test_incorrect_response_is_valid() -> None:
    response = make_response(
        submitted_answer="5",
        is_correct=False,
    )

    assert response.is_correct is False


def test_response_is_immutable() -> None:
    response = make_response()

    with pytest.raises(AttributeError):
        response.is_correct = False  # type: ignore[misc]
