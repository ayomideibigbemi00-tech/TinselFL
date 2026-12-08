"""Tests for learning-path step selection."""

import pytest

from tinsel_edu.learning_paths import (
    ACTIVITY_LESSON,
    ACTIVITY_NONE,
    ACTIVITY_QUESTION,
    ACTIVITY_REVIEW_EXAMPLE,
    ACTIVITY_WORKED_EXAMPLE,
    DIAGNOSTIC_QUESTION_COUNT,
    EVALUATION_FIRST,
    LESSONS_FIRST,
    ConceptState,
    next_step,
)


def state(**overrides):
    values = {
        "lessons_remaining": 1,
        "examples_remaining": 2,
        "examples_total": 2,
        "diagnostic_answered": 0,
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


def test_evaluation_first_starts_with_diagnostic_questions():
    assert next_step(EVALUATION_FIRST, state()) == ACTIVITY_QUESTION


def test_evaluation_first_moves_to_the_lesson_after_the_diagnostic():
    done = state(diagnostic_answered=DIAGNOSTIC_QUESTION_COUNT)

    assert next_step(EVALUATION_FIRST, done) == ACTIVITY_LESSON


def test_evaluation_first_goes_to_lesson_when_no_diagnostic_question_is_open():
    assert (
        next_step(EVALUATION_FIRST, state(question_available=False)) == ACTIVITY_LESSON
    )


def test_evaluation_first_follows_the_lesson_with_examples_then_questions():
    after_lesson = state(lessons_remaining=0, diagnostic_answered=1)

    assert next_step(EVALUATION_FIRST, after_lesson) == ACTIVITY_WORKED_EXAMPLE
    assert (
        next_step(
            EVALUATION_FIRST,
            state(lessons_remaining=0, examples_remaining=0),
        )
        == ACTIVITY_QUESTION
    )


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
