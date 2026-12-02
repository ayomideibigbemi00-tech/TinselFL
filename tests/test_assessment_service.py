"""Tests for the assessment service."""

import pytest

from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.concepts import Concept
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.questions import Question
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    InteractionRepository,
    QuestionRepository,
    ResponseRepository,
    SubjectRepository,
    TopicRepository,
)


@pytest.fixture
def service(tmp_path):
    database = Database("school1", tmp_path)
    database.initialize()

    # Create the curriculum records required by the database.
    fields = AcademicFieldRepository(database)
    subjects = SubjectRepository(database)
    topics = TopicRepository(database)
    concepts = ConceptRepository(database)
    question_repository = QuestionRepository(database)

    fields.add(AcademicField("science", "Science"))
    subjects.add(Subject("biology", "Biology", "science"))
    topics.add(Topic("biology.topic", "Biology", "biology"))

    concepts.add(
        Concept(
            concept_id="biology.cells",
            name="Cells",
            subject_id="biology",
            topic_id="biology.topic",
        )
    )

    concepts.add(
        Concept(
            concept_id="biology.photosynthesis",
            name="Photosynthesis",
            subject_id="biology",
            topic_id="biology.topic",
        )
    )

    # Create the questions in both the database and catalogue.

    q1 = Question(
        question_id="q1",
        concept_id="biology.cells",
        prompt="What is the basic unit of life?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="Cell",
    )

    q2 = Question(
        question_id="q2",
        concept_id="biology.photosynthesis",
        prompt="What process do plants use to make food?",
        difficulty=0.7,
        question_type="short_answer",
        correct_answer="Photosynthesis",
    )

    for question in (q1, q2):
        question_repository.add(question)

    interaction_repository = InteractionRepository(database)

    response_repository = ResponseRepository(database)

    return AssessmentService(
        questions=question_repository,
        responses=response_repository,
        school_id="school1",
        interactions=interaction_repository,
    )


def test_submit_answer_grades_and_records_response(service):
    response = service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    assert response.is_correct is True
    assert service.responses.get("r1") == response


def test_submit_answer_generates_interaction(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    interactions = service.get_interactions()

    assert len(interactions) == 1
    assert interactions[0].learner_id == "learner1"
    assert interactions[0].school_id == "school1"
    assert interactions[0].concept_id == "biology.cells"
    assert interactions[0].correct is True


def test_incorrect_answer_generates_incorrect_interaction(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Tissue",
        timestamp=1000,
    )

    interaction = service.get_interactions()[0]

    assert interaction.correct is False


def test_get_interactions_filters_by_learner(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    service.submit_answer(
        question_id="q1",
        response_id="r2",
        learner_id="learner2",
        submitted_answer="Tissue",
        timestamp=1001,
    )

    interactions = service.get_interactions("learner1")

    assert len(interactions) == 1
    assert interactions[0].learner_id == "learner1"


def test_get_mastery_calculates_learner_mastery(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    mastery = service.get_mastery("learner1")

    assert ("learner1", "biology.cells") in mastery
    assert 0.0 <= mastery[("learner1", "biology.cells")] <= 1.0


def test_recommend_next_returns_a_concept(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    recommendation = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
        ],
    )

    assert recommendation["learner_id"] == "learner1"
    assert recommendation["recommended_concept"] in {
        "biology.cells",
        "biology.photosynthesis",
    }


def test_recommend_next_returns_recommended_difficulty(service):
    add_question(service, "q3", 0.5)

    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Wrong answer",
        timestamp=1000,
    )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=["biology.cells"],
    )

    assert result["recommended_concept"] == "biology.cells"
    assert result["recommended_difficulty"] == 0.3


def test_recommend_next_returns_recommendation_reason(service):
    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=["biology.cells"],
    )

    assert result["recommended_concept"] == "biology.cells"
    assert result["attempts"] == 0
    assert "baseline" in result["reason"]


def test_recommend_next_prioritises_weak_concepts(service):
    add_question(service, "q3", 0.5)

    for i in range(3):
        service.submit_answer(
            question_id="q1",
            response_id=f"weak_{i}",
            learner_id="learner1",
            submitted_answer="Wrong answer",
            timestamp=1000 + i,
        )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
        ],
    )

    assert result["recommended_concept"] == "biology.cells"
    assert result["attempts"] == 3


def test_unknown_question_is_rejected(service):
    with pytest.raises(KeyError, match="Unknown question"):
        service.submit_answer(
            question_id="unknown",
            response_id="r1",
            learner_id="learner1",
            submitted_answer="Cell",
            timestamp=1000,
        )


def test_empty_school_id_is_rejected(service):
    with pytest.raises(ValueError, match="school_id cannot be empty"):
        AssessmentService(
            questions=service.questions,
            responses=service.responses,
            school_id=" ",
            interactions=service.interactions,
        )


def test_school_id_must_match_database_institution(service):
    with pytest.raises(ValueError, match="does not match the database"):
        AssessmentService(
            questions=service.questions,
            responses=service.responses,
            school_id="school2",
            interactions=service.interactions,
        )


@pytest.mark.parametrize("school_id", [" school1", "school1 ", "SCHOOL1"])
def test_school_id_must_match_database_institution_exactly(
    service,
    school_id,
):
    with pytest.raises(ValueError, match="does not match the database"):
        AssessmentService(
            questions=service.questions,
            responses=service.responses,
            school_id=school_id,
            interactions=service.interactions,
        )


def test_mismatched_school_id_never_creates_interactions(service):
    with pytest.raises(ValueError):
        AssessmentService(
            questions=service.questions,
            responses=service.responses,
            school_id="school2",
            interactions=service.interactions,
        )

    assert service.get_interactions() == []


@pytest.mark.parametrize("school_id", [None, 5, b"school1"])
def test_school_id_must_be_a_string(service, school_id):
    with pytest.raises(TypeError, match="school_id must be a string"):
        AssessmentService(
            questions=service.questions,
            responses=service.responses,
            school_id=school_id,
            interactions=service.interactions,
        )


def test_question_repository_must_use_the_same_database_file(service, tmp_path):
    other_directory = tmp_path / "other"
    other_directory.mkdir()
    other_database = Database("school1", other_directory)
    other_database.initialize()

    with pytest.raises(ValueError, match="Question repository must use"):
        AssessmentService(
            questions=QuestionRepository(other_database),
            responses=service.responses,
            school_id="school1",
            interactions=service.interactions,
        )


def test_question_repository_from_another_school_is_rejected(service, tmp_path):
    other_database = Database("school2", tmp_path)
    other_database.initialize()

    with pytest.raises(ValueError, match="Question repository must use"):
        AssessmentService(
            questions=QuestionRepository(other_database),
            responses=service.responses,
            school_id="school1",
            interactions=service.interactions,
        )


def test_deliberate_retake_preserves_every_attempt(service):
    service.submit_answer(
        question_id="q1",
        response_id="attempt_1",
        learner_id="learner1",
        submitted_answer="Wrong answer",
        timestamp=1000,
    )
    service.submit_answer(
        question_id="q1",
        response_id="attempt_2",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=2000,
    )

    # The earlier attempt is neither overwritten nor discarded.
    assert service.responses.get("attempt_1").is_correct is False
    assert service.responses.get("attempt_1").submitted_answer == "Wrong answer"
    assert service.responses.get("attempt_2").is_correct is True

    interactions = service.get_interactions("learner1")
    assert len(interactions) == 2
    assert sorted(interaction.correct for interaction in interactions) == [
        False,
        True,
    ]


def test_retried_submission_with_the_same_response_id_is_rejected(service):
    """A network retry reuses its response ID and must not double count."""

    submission = {
        "question_id": "q1",
        "response_id": "r1",
        "learner_id": "learner1",
        "submitted_answer": "Cell",
        "timestamp": 1000,
    }
    first = service.submit_answer(**submission)

    with pytest.raises(ValueError, match="Response already exists"):
        service.submit_answer(**submission)

    assert service.responses.get("r1") == first
    assert len(service.responses) == 1
    assert len(service.get_interactions("learner1")) == 1


def test_duplicate_response_id_does_not_add_interaction(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    with pytest.raises(ValueError, match="Response already exists"):
        service.submit_answer(
            question_id="q1",
            response_id="r1",
            learner_id="learner1",
            submitted_answer="Tissue",
            timestamp=1001,
        )

    assert len(service.get_interactions()) == 1
    assert len(service.responses) == 1


def test_responses_and_interactions_survive_service_recreation(service):
    response = service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    restarted_service = AssessmentService(
        questions=QuestionRepository(service.questions.database),
        responses=ResponseRepository(service.responses.database),
        school_id="school1",
        interactions=InteractionRepository(service.interactions.database),
    )

    assert restarted_service.responses.get("r1") == response

    interactions = restarted_service.get_interactions("learner1")

    assert len(interactions) == 1
    assert interactions[0].question_id == "q1"
    assert interactions[0].learner_id == "learner1"


def test_failed_interaction_rolls_back_response(service, monkeypatch):
    original_add = service.interactions.add

    def failing_add(interaction, connection=None):
        original_add(interaction, connection=connection)
        raise RuntimeError("Simulated interaction failure")

    monkeypatch.setattr(
        service.interactions,
        "add",
        failing_add,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated interaction failure",
    ):
        service.submit_answer(
            question_id="q1",
            response_id="atomic-test",
            learner_id="learner1",
            submitted_answer="Cell",
            timestamp=1000,
        )

    assert len(service.responses) == 0
    assert len(service.get_interactions()) == 0


def test_get_progress_returns_learner_report(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    service.submit_answer(
        question_id="q2",
        response_id="r2",
        learner_id="learner1",
        submitted_answer="Wrong answer",
        timestamp=2000,
    )

    report = service.get_progress("learner1")

    assert report["learner_id"] == "learner1"
    assert report["total_attempts"] == 2
    assert report["correct_answers"] == 1
    assert report["incorrect_answers"] == 1
    assert report["accuracy"] == 0.5

    assert report["concepts"]["biology.cells"]["attempts"] == 1
    assert report["concepts"]["biology.photosynthesis"]["attempts"] == 1

    assert len(report["history"]) == 2


def test_get_progress_filters_other_learners(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    service.submit_answer(
        question_id="q1",
        response_id="r2",
        learner_id="learner2",
        submitted_answer="Wrong answer",
        timestamp=2000,
    )

    report = service.get_progress("learner1")

    assert report["total_attempts"] == 1
    assert report["correct_answers"] == 1
    assert all(item["response_id"] == "r1" for item in report["history"])


def test_get_progress_handles_learner_without_history(service):
    report = service.get_progress("learner-without-history")

    assert report["learner_id"] == "learner-without-history"
    assert report["total_attempts"] == 0
    assert report["correct_answers"] == 0
    assert report["incorrect_answers"] == 0
    assert report["accuracy"] == 0.0
    assert report["concepts"] == {}
    assert report["history"] == []


def test_get_performance_trend_returns_learner_trend(service):
    for i in range(5):
        service.submit_answer(
            question_id="q1",
            response_id=f"previous_{i}",
            learner_id="learner1",
            submitted_answer="Wrong answer",
            timestamp=1000 + i,
        )

    for i in range(5):
        service.submit_answer(
            question_id="q1",
            response_id=f"recent_{i}",
            learner_id="learner1",
            submitted_answer="Cell",
            timestamp=2000 + i,
        )

    result = service.get_performance_trend("learner1")

    assert result["learner_id"] == "learner1"
    assert result["trend"] == "improving"
    assert result["previous_accuracy"] == 0.0
    assert result["recent_accuracy"] == 1.0
    assert result["change"] == 1.0


def test_get_performance_trend_handles_insufficient_history(service):
    service.submit_answer(
        question_id="q1",
        response_id="response1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    result = service.get_performance_trend("learner1")

    assert result["trend"] == "insufficient_data"
    assert result["previous_accuracy"] is None
    assert result["recent_accuracy"] is None


def test_get_performance_trend_filters_other_learners(service):
    for i in range(10):
        service.submit_answer(
            question_id="q1",
            response_id=f"other_{i}",
            learner_id="learner2",
            submitted_answer="Cell",
            timestamp=1000 + i,
        )

    result = service.get_performance_trend("learner1")

    assert result["trend"] == "insufficient_data"
    assert result["learner_id"] == "learner1"


def add_question(
    service,
    question_id,
    difficulty,
    concept_id="biology.cells",
):
    question = Question(
        question_id=question_id,
        concept_id=concept_id,
        prompt=f"Question {question_id}",
        difficulty=difficulty,
        question_type="short_answer",
        correct_answer="Cell",
    )

    service.questions.add(question)
    return question


def test_get_next_question_selects_closest_question(service):
    add_question(service, "q3", 0.3)
    add_question(service, "q4", 0.55)

    result = service.get_next_question(
        learner_id="learner1",
        concept_id="biology.cells",
        starting_difficulty=0.5,
    )

    assert result.question_id == "q4"


def test_get_next_question_excludes_answered_questions(service):
    add_question(service, "q3", 0.5)
    add_question(service, "q4", 0.9)

    service.submit_answer(
        question_id="q3",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    result = service.get_next_question(
        learner_id="learner1",
        concept_id="biology.cells",
        starting_difficulty=0.5,
    )

    assert result.question_id == "q1"


def test_get_next_question_adjusts_difficulty(service):
    add_question(service, "q3", 0.6)
    add_question(service, "q4", 0.8)

    for i in range(3):
        service.submit_answer(
            question_id="q1",
            response_id=f"correct_{i}",
            learner_id="learner1",
            submitted_answer="Cell",
            timestamp=1000 + i,
        )

    result = service.get_next_question(
        learner_id="learner1",
        concept_id="biology.cells",
        starting_difficulty=0.5,
    )

    assert result.question_id == "q3"


def test_get_next_question_returns_none_when_all_answered(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    result = service.get_next_question(
        learner_id="learner1",
        concept_id="biology.cells",
        starting_difficulty=0.5,
    )

    assert result is None


def test_get_next_question_ignores_other_learners(service):
    add_question(service, "q3", 0.4)
    add_question(service, "q4", 0.5)

    for i in range(3):
        service.submit_answer(
            question_id="q1",
            response_id=f"other_{i}",
            learner_id="learner2",
            submitted_answer="Wrong answer",
            timestamp=1000 + i,
        )

    result = service.get_next_question(
        learner_id="learner1",
        concept_id="biology.cells",
        starting_difficulty=0.5,
    )

    assert result.question_id == "q4"


def test_recommend_next_excludes_fully_answered_concept(service):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
        ],
    )

    assert result["recommended_concept"] == "biology.photosynthesis"


def test_recommend_next_excludes_concepts_without_questions(service):
    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
            "biology.nonexistent",
        ],
    )

    assert result["recommended_concept"] in {
        "biology.cells",
        "biology.photosynthesis",
    }


def test_recommend_next_returns_error_when_all_concepts_are_exhausted(
    service,
):
    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Cell",
        timestamp=1000,
    )

    service.submit_answer(
        question_id="q2",
        response_id="r2",
        learner_id="learner1",
        submitted_answer="Photosynthesis",
        timestamp=2000,
    )

    with pytest.raises(
        ValueError,
        match="No concepts have available questions",
    ):
        service.recommend_next(
            learner_id="learner1",
            all_concepts=[
                "biology.cells",
                "biology.photosynthesis",
            ],
        )


def test_recommend_next_keeps_concept_available_if_questions_remain(
    service,
):
    add_question(service, "q3", 0.5)

    service.submit_answer(
        question_id="q1",
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Wrong answer",
        timestamp=1000,
    )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
        ],
    )

    assert result["recommended_concept"] == "biology.cells"


def test_recommend_next_respects_persisted_concept_prerequisites(service):
    advanced_concept = Concept(
        concept_id="biology.cell_division",
        name="Cell division",
        subject_id="biology",
        topic_id="biology.topic",
        prerequisites=("biology.cells",),
    )
    ConceptRepository(service.questions.database).add(advanced_concept)
    add_question(
        service,
        "q3",
        0.5,
        concept_id="biology.cell_division",
    )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
            "biology.cell_division",
        ],
    )

    assert result["recommended_concept"] != "biology.cell_division"

    for index in range(2):
        service.submit_answer(
            question_id="q1",
            response_id=f"prerequisite_{index}",
            learner_id="learner1",
            submitted_answer="Cell",
            timestamp=2000 + index,
        )

    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.photosynthesis",
            "biology.cell_division",
        ],
    )

    # Foundational concepts are offered before ones built on them.
    assert result["recommended_concept"] == "biology.photosynthesis"

    # With the prerequisite mastered, the dependent concept is unlocked.
    result = service.recommend_next(
        learner_id="learner1",
        all_concepts=[
            "biology.cells",
            "biology.cell_division",
        ],
    )

    assert result["recommended_concept"] == "biology.cell_division"
    assert result["concept_name"] == "Cell division"
