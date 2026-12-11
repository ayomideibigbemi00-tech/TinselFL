"""Tests for learning-path step selection."""

import pytest

from tinsel_edu.learning_paths import (
    ACTIVITY_LESSON,
    ACTIVITY_NONE,
    ACTIVITY_QUESTION,
    ACTIVITY_REVIEW_EXAMPLE,
    ACTIVITY_WORKED_EXAMPLE,
    EVALUATION_FIRST,
    EVALUATION_QUESTION_COUNT,
    LESSONS_FIRST,
    ConceptState,
    next_step,
)


def state(**overrides):
    values = {
        "lessons_remaining": 1,
        "examples_remaining": 2,
        "examples_total": 2,
        "question_available": True,
    }
    values.update(overrides)
    return ConceptState(**values)


def test_lessons_first_starts_with_the_lesson():
    assert next_step(LESSONS_FIRST, state()) == ACTIVITY_LESSON


def test_lessons_first_moves_to_examples_then_questions():
    assert next_step(LESSONS_FIRST, state(lessons_remaining=0)) == (
        ACTIVITY_WORKED_EXAMPLE
    )
    assert (
        next_step(LESSONS_FIRST, state(lessons_remaining=0, examples_remaining=0))
        == ACTIVITY_QUESTION
    )


def test_evaluation_first_starts_with_questions():
    assert next_step(EVALUATION_FIRST, state()) == ACTIVITY_QUESTION


@pytest.mark.parametrize("answered", range(EVALUATION_QUESTION_COUNT))
def test_the_whole_evaluation_is_questions_even_after_a_mistake(answered):
    during = state(evaluation_answered=answered, evaluation_missed=answered > 0)

    assert next_step(EVALUATION_FIRST, during) == ACTIVITY_QUESTION


def test_evaluation_first_starts_with_questions_after_an_earlier_lesson():
    # The lesson was read on another visit (or the lessons-first path): the
    # learner who now chooses the evaluation still gets questions, not examples.
    lesson_read = state(lessons_remaining=0)

    assert next_step(EVALUATION_FIRST, lesson_read) == ACTIVITY_QUESTION


def test_a_missed_evaluation_question_leads_to_the_lesson_then_examples():
    missed = {
        "evaluation_answered": EVALUATION_QUESTION_COUNT,
        "evaluation_missed": True,
    }

    assert next_step(EVALUATION_FIRST, state(**missed)) == ACTIVITY_LESSON
    assert (
        next_step(EVALUATION_FIRST, state(lessons_remaining=0, **missed))
        == ACTIVITY_WORKED_EXAMPLE
    )
    assert (
        next_step(
            EVALUATION_FIRST,
            state(lessons_remaining=0, examples_remaining=0, **missed),
        )
        == ACTIVITY_QUESTION
    )


def test_a_perfect_evaluation_goes_on_to_practice_questions():
    perfect = state(evaluation_answered=EVALUATION_QUESTION_COUNT)

    assert next_step(EVALUATION_FIRST, perfect) == ACTIVITY_QUESTION


def test_a_perfect_evaluation_reviews_examples_when_questions_run_out():
    perfect = state(
        evaluation_answered=EVALUATION_QUESTION_COUNT, question_available=False
    )

    assert next_step(EVALUATION_FIRST, perfect) == ACTIVITY_REVIEW_EXAMPLE


def test_a_short_evaluation_ends_when_the_questions_run_out():
    # Fewer open questions than the evaluation's length: teach what was missed.
    ran_out = state(
        evaluation_answered=2, evaluation_missed=True, question_available=False
    )

    assert next_step(EVALUATION_FIRST, ran_out) == ACTIVITY_LESSON


def test_evaluation_first_teaches_when_the_concept_has_no_questions():
    assert (
        next_step(EVALUATION_FIRST, state(question_available=False)) == ACTIVITY_LESSON
    )


def test_lessons_first_ignores_the_evaluation():
    perfect = state(evaluation_answered=EVALUATION_QUESTION_COUNT)

    assert next_step(LESSONS_FIRST, perfect) == ACTIVITY_LESSON


@pytest.mark.parametrize("path", [LESSONS_FIRST, EVALUATION_FIRST])
def test_exhausted_questions_send_the_learner_to_review_examples(path):
    finished = state(
        lessons_remaining=0,
        examples_remaining=0,
        question_available=False,
    )

    assert next_step(path, finished) == ACTIVITY_REVIEW_EXAMPLE


def test_nothing_to_offer_returns_none():
    empty = state(
        lessons_remaining=0,
        examples_remaining=0,
        examples_total=0,
        question_available=False,
    )

    assert next_step(LESSONS_FIRST, empty) == ACTIVITY_NONE


def test_concept_without_lessons_skips_to_examples():
    assert next_step(LESSONS_FIRST, state(lessons_remaining=0)) == (
        ACTIVITY_WORKED_EXAMPLE
    )


def test_unknown_path_is_rejected():
    with pytest.raises(ValueError, match="Unknown learning path"):
        next_step("videos_first", state())
