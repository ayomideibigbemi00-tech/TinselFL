"""Tests for the educational question catalogue."""

import pytest

from tinsel_edu.catalogue import ConceptCatalogue
from tinsel_edu.concepts import Concept
from tinsel_edu.question_catalogue import QuestionCatalogue
from tinsel_edu.questions import Question


def make_question(
    question_id: str = "q1",
    concept_id: str = "algebra",
    difficulty: float = 0.5,
) -> Question:
    """Create a valid question for testing."""

    return Question(
        question_id=question_id,
        concept_id=concept_id,
        prompt="What is 2 + 2?",
        difficulty=difficulty,
        options=("3", "4", "5"),
        correct_answer="4",
    )


def make_concept(concept_id: str = "algebra") -> Concept:
    """Create a valid concept for testing."""

    return Concept(
        concept_id=concept_id,
        name=concept_id.title(),
        subject_id="mathematics",
        topic_id="arithmetic",
    )


def test_add_and_retrieve_question() -> None:
    catalogue = QuestionCatalogue()
    question = make_question()

    catalogue.add(question)

    assert catalogue.get("q1") == question


def test_duplicate_question_is_rejected() -> None:
    catalogue = QuestionCatalogue()
    question = make_question()

    catalogue.add(question)

    with pytest.raises(ValueError):
        catalogue.add(question)


def test_unknown_question_is_rejected() -> None:
    catalogue = QuestionCatalogue()

    with pytest.raises(KeyError):
        catalogue.get("unknown")


def test_get_all_questions() -> None:
    catalogue = QuestionCatalogue()

    catalogue.add(make_question("q1"))
    catalogue.add(make_question("q2"))

    assert len(catalogue.get_all()) == 2


def test_get_by_concept() -> None:
    catalogue = QuestionCatalogue()

    catalogue.add(make_question("q1", "algebra"))
    catalogue.add(make_question("q2", "algebra"))
    catalogue.add(make_question("q3", "geometry"))

    results = catalogue.get_by_concept("algebra")

    assert len(results) == 2
    assert all(question.concept_id == "algebra" for question in results)


def test_get_by_unknown_concept_returns_empty_list() -> None:
    catalogue = QuestionCatalogue()

    assert catalogue.get_by_concept("unknown") == []


def test_get_by_difficulty() -> None:
    catalogue = QuestionCatalogue()

    catalogue.add(make_question("q1", difficulty=0.2))
    catalogue.add(make_question("q2", difficulty=0.5))
    catalogue.add(make_question("q3", difficulty=0.8))

    results = catalogue.get_by_difficulty(0.3, 0.6)

    assert len(results) == 1
    assert results[0].question_id == "q2"


def test_difficulty_range_includes_boundaries() -> None:
    catalogue = QuestionCatalogue()

    catalogue.add(make_question("q1", difficulty=0.2))
    catalogue.add(make_question("q2", difficulty=0.8))

    results = catalogue.get_by_difficulty(0.2, 0.8)

    assert len(results) == 2


@pytest.mark.parametrize(
    ("minimum", "maximum"),
    [
        (-0.1, 0.5),
        (0.0, 1.1),
        (0.8, 0.2),
    ],
)
def test_invalid_difficulty_range_is_rejected(
    minimum: float,
    maximum: float,
) -> None:
    catalogue = QuestionCatalogue()

    with pytest.raises(ValueError):
        catalogue.get_by_difficulty(minimum, maximum)


def test_catalogue_length() -> None:
    catalogue = QuestionCatalogue()

    assert len(catalogue) == 0

    catalogue.add(make_question())

    assert len(catalogue) == 1


def test_get_all_returns_a_separate_list() -> None:
    catalogue = QuestionCatalogue()
    catalogue.add(make_question())

    results = catalogue.get_all()
    results.clear()

    assert len(catalogue) == 1


def test_validate_concepts_accepts_existing_concepts() -> None:
    questions = QuestionCatalogue()
    concepts = ConceptCatalogue()

    questions.add(make_question())
    concepts.add(make_concept())

    questions.validate_concepts(concepts)


def test_validate_concepts_rejects_unknown_concepts() -> None:
    questions = QuestionCatalogue()
    concepts = ConceptCatalogue()

    questions.add(make_question(concept_id="unknown"))

    with pytest.raises(ValueError, match="unknown concept"):
        questions.validate_concepts(concepts)


def test_validate_concepts_checks_every_question() -> None:
    questions = QuestionCatalogue()
    concepts = ConceptCatalogue()

    questions.add(make_question("q1", "algebra"))
    questions.add(make_question("q2", "geometry"))

    concepts.add(make_concept("algebra"))

    with pytest.raises(ValueError, match="geometry"):
        questions.validate_concepts(concepts)
