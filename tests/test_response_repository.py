"""Tests for the response repository."""

import sqlite3

import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.questions import Question
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    QuestionRepository,
    ResponseRepository,
    SubjectRepository,
    TopicRepository,
)
from tinsel_edu.responses import LearnerResponse


@pytest.fixture
def repository(tmp_path):
    """Create an initialized database and response repository."""

    database = Database(
        institution_id="test_school",
        database_directory=tmp_path,
    )
    database.initialize()

    field_repository = AcademicFieldRepository(database)
    subject_repository = SubjectRepository(database)
    topic_repository = TopicRepository(database)
    concept_repository = ConceptRepository(database)
    question_repository = QuestionRepository(database)

    field_repository.add(
        AcademicField(
            field_id="science",
            name="Science",
        )
    )

    subject_repository.add(
        Subject(
            subject_id="biology",
            name="Biology",
            field_id="science",
        )
    )

    topic_repository.add(
        Topic(
            topic_id="cells",
            name="Cells",
            subject_id="biology",
        )
    )

    concept_repository.add(
        Concept(
            concept_id="cell_structure",
            name="Cell Structure",
            subject_id="biology",
            topic_id="cells",
        )
    )

    question_repository.add(
        Question(
            question_id="q1",
            concept_id="cell_structure",
            prompt="What is the basic unit of life?",
            difficulty=0.3,
            options=("Cell", "Tissue", "Organ"),
            correct_answer="Cell",
        )
    )

    return ResponseRepository(database)


def test_add_and_get_response(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    repository.add(response)

    assert repository.get("r1") == response


def test_get_unknown_response_raises_error(repository):
    with pytest.raises(KeyError, match="Unknown response"):
        repository.get("unknown")


def test_get_all_returns_responses(repository):
    first = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    second = LearnerResponse(
        response_id="r2",
        learner_id="learner2",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=2000,
    )

    repository.add(first)
    repository.add(second)

    assert repository.get_all() == [first, second]


def test_get_all_returns_empty_list(repository):
    assert repository.get_all() == []


def test_get_all_orders_responses_by_timestamp(repository):
    later = LearnerResponse(
        response_id="r2",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=2000,
    )

    earlier = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=1000,
    )

    repository.add(later)
    repository.add(earlier)

    assert repository.get_all() == [earlier, later]


def test_get_by_learner_returns_matching_responses(repository):
    first = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    second = LearnerResponse(
        response_id="r2",
        learner_id="learner2",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=2000,
    )

    third = LearnerResponse(
        response_id="r3",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=3000,
    )

    repository.add(first)
    repository.add(second)
    repository.add(third)

    assert repository.get_by_learner("learner1") == [first, third]


def test_get_by_learner_returns_empty_list_for_unknown_learner(repository):
    assert repository.get_by_learner("unknown") == []


def test_get_by_question_returns_matching_responses(repository):
    first = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    second = LearnerResponse(
        response_id="r2",
        learner_id="learner2",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=2000,
    )

    repository.add(first)
    repository.add(second)

    assert repository.get_by_question("q1") == [first, second]


def test_get_by_question_returns_empty_list_for_unknown_question(repository):
    assert repository.get_by_question("unknown") == []


def test_correctness_is_preserved_as_boolean(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    repository.add(response)
    retrieved = repository.get("r1")

    assert isinstance(retrieved.is_correct, bool)
    assert retrieved.is_correct is True


def test_incorrect_response_is_preserved(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=1000,
    )

    repository.add(response)

    assert repository.get("r1").is_correct is False


def test_timestamp_is_preserved(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1234567890,
    )

    repository.add(response)

    assert repository.get("r1").timestamp == 1234567890


def test_add_response_with_unknown_question_raises_error(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="unknown",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(response)


def test_add_duplicate_response_raises_error(repository):
    response = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    repository.add(response)

    with pytest.raises(ValueError, match="Response already exists"):
        repository.add(response)


def test_len_returns_number_of_responses(repository):
    first = LearnerResponse(
        response_id="r1",
        learner_id="learner1",
        question_id="q1",
        submitted_answer="Cell",
        is_correct=True,
        timestamp=1000,
    )

    second = LearnerResponse(
        response_id="r2",
        learner_id="learner2",
        question_id="q1",
        submitted_answer="Tissue",
        is_correct=False,
        timestamp=2000,
    )

    assert len(repository) == 0

    repository.add(first)
    assert len(repository) == 1

    repository.add(second)
    assert len(repository) == 2
