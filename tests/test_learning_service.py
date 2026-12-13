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
    # The demo concept has 4 questions, so its evaluation is all 4 of them.
    seen = []

    for _ in range(8):
        result = learning.next_activity("ana", EVALUATION_FIRST)
        seen.append(result["activity_type"])
        do_activity(learning, assessment, clock, result)

    assert seen == [
        "question",
        "question",
        "question",
        "question",
        "lesson",
        "worked_example",
        "worked_example",
        "question",
    ]


def test_evaluation_progress_is_reported(learning, assessment, clock):
    result = learning.next_activity("ana", EVALUATION_FIRST)

    assert result["evaluation"] == {
        "total": 4,
        "answered": 0,
        "correct": 0,
        "items": [],
    }

    question = result["question"]
    answer(assessment, clock, question.question_id, question.correct_answer)
    result = learning.next_activity("ana", EVALUATION_FIRST)

    assert result["evaluation"] == {
        "total": 4,
        "answered": 1,
        "correct": 1,
        "items": [
            {
                "question_id": question.question_id,
                "prompt": question.prompt,
                "difficulty": question.difficulty,
                "is_correct": True,
            }
        ],
    }
    assert learning.next_activity("ana", LESSONS_FIRST)["evaluation"] is None


def test_practice_answers_do_not_fill_the_evaluation(learning, assessment, clock):
    # Seen while recording the demo video: a learner who practised a concept
    # and then chose "Evaluation first" started at question 3 of 4.
    for _ in range(2):
        question = assessment.get_next_question("ana", "place_value", 0.5)
        assessment.submit_answer(
            question_id=question.question_id,
            response_id=f"r{clock.tick()}",
            learner_id="ana",
            submitted_answer="wrong",
            timestamp=clock.now,
            require_open=True,
            in_evaluation=False,
        )

    result = learning.next_activity("ana", EVALUATION_FIRST, "place_value")

    assert result["activity_type"] == "question"
    assert result["evaluation"]["answered"] == 0
    assert result["evaluation"]["items"] == []

    question = result["question"]
    assessment.submit_answer(
        question_id=question.question_id,
        response_id=f"r{clock.tick()}",
        learner_id="ana",
        submitted_answer=question.correct_answer,
        timestamp=clock.now,
        require_open=True,
        in_evaluation=True,
    )
    evaluation = learning.next_activity("ana", EVALUATION_FIRST, "place_value")[
        "evaluation"
    ]

    assert (evaluation["answered"], evaluation["correct"]) == (1, 1)
    assert [item["question_id"] for item in evaluation["items"]] == [
        question.question_id
    ]


def test_answers_stored_before_the_flag_still_count_in_the_evaluation(
    learning, assessment, clock
):
    # Older answers have no in_evaluation (None): earlier evaluations keep
    # their progress and results.
    question = learning.next_activity("ana", EVALUATION_FIRST)["question"]
    answer(assessment, clock, question.question_id, question.correct_answer)

    stored = assessment.responses.get_by_learner("ana")

    assert [response.in_evaluation for response in stored] == [None]
    assert (
        learning.next_activity("ana", EVALUATION_FIRST)["evaluation"]["answered"] == 1
    )


def test_evaluation_comes_first_even_after_the_lesson_was_read(
    learning, assessment, clock
):
    # The reported bug: a learner who had read the lesson and then chose the
    # evaluation was sent straight to the worked examples.
    complete(learning, clock, "place_value_lesson")

    result = learning.next_activity("ana", EVALUATION_FIRST, concept_id="place_value")

    assert result["activity_type"] == "question"


def test_evaluation_is_not_cut_short_by_answers_in_the_same_second(
    learning, assessment, database
):
    # Timestamps are whole seconds, so quick answers can share one.
    for number in (1, 2):
        result = learning.next_activity("ana", EVALUATION_FIRST)
        assessment.submit_answer(
            question_id=result["question"].question_id,
            response_id=f"same{number}",
            learner_id="ana",
            submitted_answer="wrong",
            timestamp=5000,
            require_open=True,
        )

    result = learning.next_activity("ana", EVALUATION_FIRST)

    assert result["activity_type"] == "question"
    assert result["evaluation"]["answered"] == 2


def test_a_perfect_evaluation_skips_the_lesson(learning, assessment, clock):
    def evaluate():
        return learning.next_activity("ana", EVALUATION_FIRST, concept_id="place_value")

    for _ in range(4):
        question = evaluate()["question"]
        answer(assessment, clock, question.question_id, question.correct_answer)

    result = evaluate()

    # Every question is answered, so the learner reviews an example, which
    # reopens the questions; the lesson is not forced on them.
    assert result["activity_type"] == "review_worked_example"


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


def test_evaluation_runs_from_easiest_to_hardest(tmp_path):
    from pathlib import Path

    from tinsel_edu.curriculum_files import load_curricula
    from tinsel_edu.learning_paths import EVALUATION_QUESTION_COUNT

    database = Database("ladder_test", tmp_path)
    bundle = Path(__file__).resolve().parents[1] / "curricula/nerdc/jss1-mathematics"
    seed_institution(database, load_curricula([bundle]).curriculum)
    assessment = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="ladder_test",
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )
    learning = LearningService(
        assessment=assessment,
        concepts=ConceptRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )
    clock = Clock()
    concept = "jss1_large_numbers"
    available = sorted(
        question.difficulty
        for question in QuestionRepository(database).get_by_concept(concept)
    )
    assert len(available) > EVALUATION_QUESTION_COUNT

    asked = []

    for step in range(EVALUATION_QUESTION_COUNT):
        result = learning.next_activity("ana", EVALUATION_FIRST, concept_id=concept)
        assert result["evaluation"]["answered"] == step
        question = result["question"]
        asked.append(question.difficulty)
        # Right and wrong answers alike: the ladder does not adapt.
        text = question.correct_answer if step % 2 else "wrong"
        answer(assessment, clock, question.question_id, text)

    assert asked == sorted(asked)
    assert asked[0] == available[0]
    assert asked[-1] == available[-1]
    after = learning.next_activity("ana", EVALUATION_FIRST, concept_id=concept)
    assert after["activity_type"] == "lesson"
