"""Tests for the learner response catalogue."""

import pytest

from tinsel_edu.response_catalogue import ResponseCatalogue
from tinsel_edu.responses import LearnerResponse


def make_response(
    response_id: str = "r1",
    learner_id: str = "learner1",
    question_id: str = "q1",
) -> LearnerResponse:
    """Create a valid learner response for testing."""

    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question_id,
        submitted_answer="4",
        is_correct=True,
        timestamp=1_800_000_000,
    )


def test_add_and_retrieve_response() -> None:
    catalogue = ResponseCatalogue()
    response = make_response()

    catalogue.add(response)

    assert catalogue.get("r1") == response


def test_duplicate_response_is_rejected() -> None:
    catalogue = ResponseCatalogue()
    response = make_response()

    catalogue.add(response)

    with pytest.raises(ValueError):
        catalogue.add(response)


def test_unknown_response_is_rejected() -> None:
    catalogue = ResponseCatalogue()

    with pytest.raises(KeyError):
        catalogue.get("unknown")


def test_get_all_responses() -> None:
    catalogue = ResponseCatalogue()

    catalogue.add(make_response("r1"))
    catalogue.add(make_response("r2"))

    assert len(catalogue.get_all()) == 2


def test_get_by_learner() -> None:
    catalogue = ResponseCatalogue()

    catalogue.add(make_response("r1", "learner1"))
    catalogue.add(make_response("r2", "learner1"))
    catalogue.add(make_response("r3", "learner2"))

    results = catalogue.get_by_learner("learner1")

    assert len(results) == 2
    assert all(response.learner_id == "learner1" for response in results)


def test_get_by_unknown_learner_returns_empty_list() -> None:
    catalogue = ResponseCatalogue()

    assert catalogue.get_by_learner("unknown") == []


def test_get_by_question() -> None:
    catalogue = ResponseCatalogue()

    catalogue.add(make_response("r1", question_id="q1"))
    catalogue.add(make_response("r2", question_id="q1"))
    catalogue.add(make_response("r3", question_id="q2"))

    results = catalogue.get_by_question("q1")

    assert len(results) == 2
    assert all(response.question_id == "q1" for response in results)


def test_get_by_unknown_question_returns_empty_list() -> None:
    catalogue = ResponseCatalogue()

    assert catalogue.get_by_question("unknown") == []


def test_catalogue_length() -> None:
    catalogue = ResponseCatalogue()

    assert len(catalogue) == 0

    catalogue.add(make_response())

    assert len(catalogue) == 1


def test_get_all_returns_a_separate_list() -> None:
    catalogue = ResponseCatalogue()
    catalogue.add(make_response())

    results = catalogue.get_all()
    results.clear()

    assert len(catalogue) == 1


def test_submit_answer_grades_and_stores_response():
    from tinsel_edu.questions import Question

    question = Question(
        question_id="q_submit",
        concept_id="biology.cells",
        prompt="What is the basic unit of life?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="Cell",
    )

    catalogue = ResponseCatalogue()

    response = catalogue.submit_answer(
        question=question,
        response_id="r_submit",
        learner_id="learner1",
        submitted_answer="cell",
        timestamp=2000,
    )

    assert response.is_correct is True
    assert catalogue.get("r_submit") == response
    assert len(catalogue) == 1


def test_submit_answer_records_incorrect_response():
    from tinsel_edu.questions import Question

    question = Question(
        question_id="q_wrong",
        concept_id="biology.cells",
        prompt="What is the basic unit of life?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="Cell",
    )

    catalogue = ResponseCatalogue()

    response = catalogue.submit_answer(
        question=question,
        response_id="r_wrong",
        learner_id="learner1",
        submitted_answer="Tissue",
        timestamp=2001,
    )

    assert response.is_correct is False
    assert catalogue.get("r_wrong").is_correct is False


def test_submit_answer_rejects_duplicate_response_id():
    from tinsel_edu.questions import Question

    question = Question(
        question_id="q_duplicate",
        concept_id="biology.cells",
        prompt="What is the basic unit of life?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="Cell",
    )

    catalogue = ResponseCatalogue()

    catalogue.submit_answer(
        question=question,
        response_id="r_duplicate",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=2002,
    )

    with pytest.raises(ValueError, match="Response already exists"):
        catalogue.submit_answer(
            question=question,
            response_id="r_duplicate",
            learner_id="learner1",
            submitted_answer="Tissue",
            timestamp=2003,
        )
