"""Tests for the learning service, the repeat rule and content completions."""

import pytest

from tinsel_edu.assessment_service import (
    AssessmentService,
    QuestionAlreadyAnsweredError,
)
from tinsel_edu.content import ContentCompletion
from tinsel_edu.database import Database
from tinsel_edu.learning_paths import EVALUATION_FIRST, LESSONS_FIRST
from tinsel_edu.learning_service import LearningService
from tinsel_edu.repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
)
from tinsel_edu.seed import seed_institution

PLACE_VALUE_QUESTIONS = ("pv_q1", "pv_q2", "pv_q3", "pv_q4")
PLACE_VALUE_EXAMPLES = ("place_value_example_1", "place_value_example_2")


class Clock:
    def __init__(self) -> None:
        self.now = 1000

    def tick(self) -> int:
        self.now += 10
        return self.now


@pytest.fixture
def database(tmp_path):
    database = Database("learning_test", tmp_path)
    seed_institution(database)
    return database


@pytest.fixture
def assessment(database):
    return AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="learning_test",
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )


@pytest.fixture
def learning(database, assessment):
    return LearningService(
        assessment=assessment,
        concepts=ConceptRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )


@pytest.fixture
def clock():
    return Clock()


def answer(assessment, clock, question_id, text="wrong", learner="ana"):
    return assessment.submit_answer(
        question_id=question_id,
        response_id=f"r{clock.tick()}",
        learner_id=learner,
        submitted_answer=text,
        timestamp=clock.now,
        require_open=True,
    )


def complete(learning, clock, content_id, learner="ana"):
    return learning.complete_content(
        learner_id=learner,
        content_id=content_id,
        completion_id=f"c{clock.tick()}",
        timestamp=clock.now,
    )


def do_activity(learning, assessment, clock, result):
    if result["question"] is not None:
        answer(assessment, clock, result["question"].question_id)
    else:
        complete(learning, clock, result["content"].content_id)


# Completion records


def test_completion_rejects_negative_timestamp():
    with pytest.raises(ValueError, match="timestamp"):
        ContentCompletion("c1", "ana", "x", -1)


def test_completion_rejects_blank_learner():
    with pytest.raises(ValueError, match="learner_id"):
        ContentCompletion("c1", " ", "x", 1)


def test_completing_unknown_content_raises_key_error(learning, clock):
    with pytest.raises(KeyError):
        complete(learning, clock, "no_such_content")


def test_completions_are_returned_oldest_first(learning, database, clock):
    complete(learning, clock, "place_value_example_2")
    complete(learning, clock, "place_value_lesson")

    completions = ContentCompletionRepository(database).get_by_learner("ana")

    assert [item.content_id for item in completions] == [
        "place_value_example_2",
        "place_value_lesson",
    ]


# Repeat rule


def test_answered_question_is_closed(assessment, clock):
    answer(assessment, clock, "pv_q1")

    assert assessment.closed_question_ids("ana") == {"pv_q1"}

    with pytest.raises(QuestionAlreadyAnsweredError):
        answer(assessment, clock, "pv_q1")


def test_retake_without_require_open_is_still_allowed(assessment, clock):
    answer(assessment, clock, "pv_q1")

    response = assessment.submit_answer(
        question_id="pv_q1",
        response_id="retake",
        learner_id="ana",
        submitted_answer="400",
        timestamp=clock.tick(),
    )

    assert response.is_correct


def test_question_reopens_after_all_examples_are_completed(assessment, learning, clock):
    answer(assessment, clock, "pv_q1")

    for content_id in PLACE_VALUE_EXAMPLES:
        complete(learning, clock, content_id)

    assert "pv_q1" not in assessment.closed_question_ids("ana")
    assert answer(assessment, clock, "pv_q1", "400").is_correct
    assert "pv_q1" in assessment.closed_question_ids("ana")


def test_question_stays_closed_after_only_some_examples(assessment, learning, clock):
    answer(assessment, clock, "pv_q1")
    complete(learning, clock, PLACE_VALUE_EXAMPLES[0])

    assert "pv_q1" in assessment.closed_question_ids("ana")


def test_examples_completed_before_the_answer_do_not_reopen_it(
    assessment, learning, clock
):
    for content_id in PLACE_VALUE_EXAMPLES:
        complete(learning, clock, content_id)

    answer(assessment, clock, "pv_q1")

    assert "pv_q1" in assessment.closed_question_ids("ana")


def test_repeat_rule_is_per_learner(assessment, learning, clock):
    answer(assessment, clock, "pv_q1", learner="ana")

    for content_id in PLACE_VALUE_EXAMPLES:
        complete(learning, clock, content_id, learner="ben")

    assert "pv_q1" in assessment.closed_question_ids("ana")
    assert assessment.closed_question_ids("ben") == set()


def test_assessment_rejects_content_repositories_from_another_database(
    assessment, tmp_path
):
    other = Database("other_school", tmp_path / "other")
    other.initialize()

    with pytest.raises(ValueError, match="Content repositories"):
        AssessmentService(
            questions=assessment.questions,
            responses=assessment.responses,
            school_id="learning_test",
            interactions=assessment.interactions,
            content=LearningContentRepository(other),
        )


def test_learning_service_requires_content_aware_assessment(database):
    plain = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="learning_test",
        interactions=InteractionRepository(database),
    )

    with pytest.raises(ValueError, match="content and completion"):
        LearningService(
            assessment=plain,
            concepts=ConceptRepository(database),
            content=LearningContentRepository(database),
            completions=ContentCompletionRepository(database),
        )


# Learning paths


def test_lessons_first_sequence(learning, assessment, clock):
    seen = []

    for _ in range(4):
        result = learning.next_activity("ana", LESSONS_FIRST)
        seen.append(result["activity_type"])
        do_activity(learning, assessment, clock, result)

    assert seen == ["lesson", "worked_example", "worked_example", "question"]
    assert result["concept_id"] == "place_value"
    assert result["source"] == "recommendation"


def test_lesson_is_followed_by_examples_of_the_same_concept(learning, clock):
    complete(learning, clock, "place_value_lesson")

    result = learning.next_activity("ana", LESSONS_FIRST)

    assert result["content"].content_id == "place_value_example_1"
    assert result["content"].concept_id == "place_value"


def test_evaluation_first_sequence(learning, assessment, clock):
    seen = []

    for _ in range(6):
        result = learning.next_activity("ana", EVALUATION_FIRST)
        seen.append(result["activity_type"])
        do_activity(learning, assessment, clock, result)

    assert seen == [
        "question",
        "question",
        "lesson",
        "worked_example",
        "worked_example",
        "question",
    ]


def test_unknown_path_is_rejected(learning):
    with pytest.raises(ValueError, match="Unknown learning path"):
        learning.next_activity("ana", "videos_first")


def test_never_returns_a_closed_question(learning, assessment, clock):
    for _ in range(12):
        result = learning.next_activity("ana", EVALUATION_FIRST)

        if result["question"] is not None:
            assert result["question"].question_id not in (
                assessment.closed_question_ids("ana")
            )

        do_activity(learning, assessment, clock, result)


# Learner choice and prerequisite warnings


def test_learner_choice_with_unmet_prerequisites_is_served_with_a_warning(learning):
    result = learning.next_activity("ana", LESSONS_FIRST, concept_id="long_division")

    assert result["source"] == "learner_choice"
    assert result["concept_id"] == "long_division"
    assert result["activity_type"] == "lesson"
    assert result["prerequisite_warning"] == [
        {"prerequisite_id": "place_value", "name": "Place value", "mastery": None},
        {
            "prerequisite_id": "short_division",
            "name": "Short division",
            "mastery": None,
        },
    ]


def test_warning_disappears_once_prerequisite_is_mastered(learning, assessment, clock):
    for question_id, correct in (("pv_q1", "400"), ("pv_q2", "6,053")):
        answer(assessment, clock, question_id, correct)

    for question_id, correct in (("pv_q3", "False"), ("pv_q4", "125")):
        answer(assessment, clock, question_id, correct)

    result = learning.next_activity(
        "ana",
        LESSONS_FIRST,
        concept_id="multiplication_facts",
    )

    assert result["prerequisite_warning"] == []


def test_unknown_chosen_concept_raises_key_error(learning):
    with pytest.raises(KeyError):
        learning.next_activity("ana", LESSONS_FIRST, concept_id="no_such_concept")


# The stuck-learner dead end


def test_failed_prerequisite_leads_to_review_instead_of_a_dead_end(
    learning, assessment, clock
):
    complete(learning, clock, "place_value_lesson")

    for content_id in PLACE_VALUE_EXAMPLES:
        complete(learning, clock, content_id)

    for question_id in PLACE_VALUE_QUESTIONS:
        answer(assessment, clock, question_id, "wrong")

    result = learning.next_activity("ana", LESSONS_FIRST)

    assert result["source"] == "prerequisite_review"
    assert result["concept_id"] == "place_value"
    assert result["activity_type"] == "review_worked_example"

    for content_id in PLACE_VALUE_EXAMPLES:
        complete(learning, clock, content_id)

    reopened = learning.next_activity("ana", LESSONS_FIRST)

    assert reopened["activity_type"] == "question"
    assert reopened["concept_id"] == "place_value"
