"""Tests for the question repository."""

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
    SubjectRepository,
    TopicRepository,
)


@pytest.fixture
def repository(tmp_path):
    """Create an initialized database and question repository."""

    database = Database(
        institution_id="test_school",
        database_directory=tmp_path,
    )
    database.initialize()

    field_repository = AcademicFieldRepository(database)
    subject_repository = SubjectRepository(database)
    topic_repository = TopicRepository(database)
    concept_repository = ConceptRepository(database)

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

    return QuestionRepository(database)


def test_add_and_get_question(repository):
    question = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="What is the basic unit of life?",
        difficulty=0.3,
        options=("Cell", "Tissue", "Organ", "System"),
        correct_answer="Cell",
    )

    repository.add(question)

    assert repository.get("q1") == question


def test_get_unknown_question_raises_error(repository):
    with pytest.raises(KeyError, match="Unknown question"):
        repository.get("unknown")


def test_get_all_returns_questions_sorted_by_id(repository):
    question_b = Question(
        question_id="q2",
        concept_id="cell_structure",
        prompt="Question B",
        difficulty=0.5,
        options=("A", "B"),
        correct_answer="B",
    )

    question_a = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Question A",
        difficulty=0.2,
        options=("A", "B"),
        correct_answer="A",
    )

    repository.add(question_b)
    repository.add(question_a)

    assert repository.get_all() == [question_a, question_b]


def test_get_all_returns_empty_list(repository):
    assert repository.get_all() == []


def test_get_by_concept_returns_matching_questions(repository):
    question_a = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Question A",
        difficulty=0.2,
        options=("A", "B"),
        correct_answer="A",
    )

    question_b = Question(
        question_id="q2",
        concept_id="cell_structure",
        prompt="Question B",
        difficulty=0.5,
        options=("A", "B"),
        correct_answer="B",
    )

    repository.add(question_a)
    repository.add(question_b)

    assert repository.get_by_concept("cell_structure") == [
        question_a,
        question_b,
    ]


def test_get_by_concept_returns_empty_list_for_unknown_concept(repository):
    assert repository.get_by_concept("unknown") == []


def test_get_by_difficulty_returns_questions_in_range(repository):
    easy = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Easy question",
        difficulty=0.2,
        options=("A", "B"),
        correct_answer="A",
    )

    medium = Question(
        question_id="q2",
        concept_id="cell_structure",
        prompt="Medium question",
        difficulty=0.5,
        options=("A", "B"),
        correct_answer="B",
    )

    hard = Question(
        question_id="q3",
        concept_id="cell_structure",
        prompt="Hard question",
        difficulty=0.9,
        options=("A", "B"),
        correct_answer="A",
    )

    repository.add(easy)
    repository.add(medium)
    repository.add(hard)

    assert repository.get_by_difficulty(0.3, 0.7) == [medium]


def test_get_by_difficulty_includes_boundary_values(repository):
    easy = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Easy question",
        difficulty=0.2,
        options=("A", "B"),
        correct_answer="A",
    )

    hard = Question(
        question_id="q2",
        concept_id="cell_structure",
        prompt="Hard question",
        difficulty=0.8,
        options=("A", "B"),
        correct_answer="B",
    )

    repository.add(easy)
    repository.add(hard)

    assert repository.get_by_difficulty(0.2, 0.8) == [easy, hard]


def test_get_by_difficulty_returns_empty_list_when_no_match(repository):
    assert repository.get_by_difficulty(0.2, 0.5) == []


def test_get_by_difficulty_rejects_invalid_range(repository):
    with pytest.raises(ValueError, match="Difficulty range"):
        repository.get_by_difficulty(0.8, 0.2)


def test_get_by_difficulty_rejects_values_below_zero(repository):
    with pytest.raises(ValueError, match="Difficulty range"):
        repository.get_by_difficulty(-0.1, 0.5)


def test_get_by_difficulty_rejects_values_above_one(repository):
    with pytest.raises(ValueError, match="Difficulty range"):
        repository.get_by_difficulty(0.2, 1.1)


def test_options_are_preserved_as_tuple(repository):
    question = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Select the correct answer.",
        difficulty=0.4,
        options=("Option A", "Option B", "Option C"),
        correct_answer="Option B",
    )

    repository.add(question)
    retrieved = repository.get("q1")

    assert isinstance(retrieved.options, tuple)
    assert retrieved.options == question.options


def test_add_question_with_unknown_concept_raises_error(repository):
    question = Question(
        question_id="q1",
        concept_id="unknown",
        prompt="Test question",
        difficulty=0.5,
        options=("A", "B"),
        correct_answer="A",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(question)


def test_add_duplicate_question_raises_error(repository):
    question = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="Test question",
        difficulty=0.5,
        options=("A", "B"),
        correct_answer="A",
    )

    repository.add(question)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(question)


def test_short_answer_question_is_preserved(repository):
    question = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="What is biology?",
        difficulty=0.3,
        question_type="short_answer",
        correct_answer="Study of life",
    )

    repository.add(question)

    assert repository.get("q1") == question


def test_true_false_question_is_preserved(repository):
    question = Question(
        question_id="q1",
        concept_id="cell_structure",
        prompt="The cell is the basic unit of life.",
        difficulty=0.2,
        question_type="true_false",
        correct_answer="True",
    )

    repository.add(question)

    assert repository.get("q1") == question
