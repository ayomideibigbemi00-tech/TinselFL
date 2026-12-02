import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.data import Interaction
from tinsel_edu.database import Database
from tinsel_edu.questions import Question
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    InteractionRepository,
    QuestionRepository,
    SubjectRepository,
    TopicRepository,
)


@pytest.fixture
def setup_repository(tmp_path):
    database = Database("test_school", tmp_path)
    database.initialize()

    fields = AcademicFieldRepository(database)
    subjects = SubjectRepository(database)
    topics = TopicRepository(database)
    concepts = ConceptRepository(database)
    questions = QuestionRepository(database)

    fields.add(AcademicField("science", "Science"))
    subjects.add(Subject("math", "Mathematics", "science"))
    topics.add(Topic("algebra", "Algebra", "math"))
    concepts.add(Concept("linear", "Linear Equations", "math", "algebra"))

    questions.add(
        Question(
            "q1",
            "linear",
            "Solve 2x = 10",
            0.5,
            "short_answer",
            correct_answer="5",
        )
    )

    return InteractionRepository(database)


def make_interaction(
    learner_id="learner1",
    concept_id="linear",
    question_id="q1",
    difficulty=0.5,
    correct=True,
    timestamp=100,
):
    return Interaction(
        learner_id=learner_id,
        school_id="test_school",
        concept_id=concept_id,
        question_id=question_id,
        difficulty=difficulty,
        correct=correct,
        timestamp=timestamp,
    )


def test_add_interaction(setup_repository):
    repository = setup_repository
    interaction = make_interaction()

    repository.add(interaction)

    assert repository.get_all() == [interaction]


def test_add_multiple_interactions(setup_repository):
    repository = setup_repository

    first = make_interaction(timestamp=100)
    second = make_interaction(correct=False, timestamp=200)

    repository.add(first)
    repository.add(second)

    assert repository.get_all() == [first, second]


def test_get_all_orders_by_timestamp(setup_repository):
    repository = setup_repository

    later = make_interaction(timestamp=200)
    earlier = make_interaction(timestamp=100)

    repository.add(later)
    repository.add(earlier)

    assert repository.get_all() == [earlier, later]


def test_get_by_learner(setup_repository):
    repository = setup_repository

    first = make_interaction(learner_id="learner1")
    second = make_interaction(learner_id="learner2")

    repository.add(first)
    repository.add(second)

    assert repository.get_by_learner("learner1") == [first]


def test_get_by_concept(setup_repository):
    repository = setup_repository
    interaction = make_interaction()

    repository.add(interaction)

    assert repository.get_by_concept("linear") == [interaction]


def test_get_by_unknown_learner(setup_repository):
    assert setup_repository.get_by_learner("unknown") == []


def test_get_by_unknown_concept(setup_repository):
    assert setup_repository.get_by_concept("unknown") == []


def test_get_all_empty_repository(setup_repository):
    assert setup_repository.get_all() == []


def test_incorrect_interaction_is_preserved(setup_repository):
    repository = setup_repository

    interaction = make_interaction(correct=False)
    repository.add(interaction)

    retrieved = repository.get_all()

    assert retrieved[0].correct is False


def test_school_id_comes_from_database(setup_repository):
    repository = setup_repository

    interaction = make_interaction()
    repository.add(interaction)

    retrieved = repository.get_all()[0]

    assert retrieved.school_id == "test_school"
