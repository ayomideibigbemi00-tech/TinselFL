"""Tests for adaptive question difficulty."""

import pytest

from tinsel_edu.adaptive import (
    adjust_difficulty,
    select_adaptive_question,
)
from tinsel_edu.data import Interaction
from tinsel_edu.questions import Question


def make_interaction(
    correct,
    learner_id="student_001",
    concept_id="biology.cells",
    timestamp=1000,
):
    return Interaction(
        learner_id=learner_id,
        school_id="school_001",
        concept_id=concept_id,
        question_id=f"question_{timestamp}",
        difficulty=0.5,
        correct=correct,
        timestamp=timestamp,
    )


def make_question(
    question_id: str,
    difficulty: float,
    concept_id: str = "biology.cells",
) -> Question:
    return Question(
        question_id=question_id,
        concept_id=concept_id,
        prompt=f"Question {question_id}",
        difficulty=difficulty,
        question_type="short_answer",
        correct_answer="Cell",
    )


def test_increases_difficulty_after_strong_performance():
    interactions = [make_interaction(True, timestamp=i) for i in range(4)] + [
        make_interaction(False, timestamp=5)
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.6


def test_decreases_difficulty_after_poor_performance():
    interactions = [make_interaction(False, timestamp=i) for i in range(4)] + [
        make_interaction(True, timestamp=5)
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.4


def test_maintains_difficulty_with_moderate_performance():
    interactions = [
        make_interaction(correct, timestamp=i)
        for i, correct in enumerate([True, True, True, False, False])
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.5


def test_maintains_difficulty_with_insufficient_attempts():
    interactions = [
        make_interaction(True, timestamp=1),
        make_interaction(True, timestamp=2),
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.5


def test_uses_only_the_most_recent_attempts():
    interactions = [
        make_interaction(False, timestamp=1),
        make_interaction(False, timestamp=2),
        make_interaction(False, timestamp=3),
        make_interaction(True, timestamp=4),
        make_interaction(True, timestamp=5),
        make_interaction(True, timestamp=6),
        make_interaction(True, timestamp=7),
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.6


def test_ignores_other_learners_and_concepts():
    interactions = [
        make_interaction(
            False,
            learner_id="student_002",
            timestamp=1,
        ),
        make_interaction(
            False,
            concept_id="biology.photosynthesis",
            timestamp=2,
        ),
        make_interaction(True, timestamp=3),
        make_interaction(True, timestamp=4),
    ]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.5,
    )

    assert result == 0.5


def test_does_not_exceed_maximum_difficulty():
    interactions = [make_interaction(True, timestamp=i) for i in range(5)]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.9,
    )

    assert result == 0.9


def test_does_not_go_below_minimum_difficulty():
    interactions = [make_interaction(False, timestamp=i) for i in range(5)]

    result = adjust_difficulty(
        interactions,
        "student_001",
        "biology.cells",
        0.1,
    )

    assert result == 0.1


def test_rejects_invalid_starting_difficulty():
    with pytest.raises(ValueError):
        adjust_difficulty(
            [],
            "student_001",
            "biology.cells",
            1.5,
        )


def test_rejects_invalid_window_size():
    with pytest.raises(ValueError):
        adjust_difficulty(
            [],
            "student_001",
            "biology.cells",
            0.5,
            window_size=0,
        )


def test_rejects_minimum_attempts_greater_than_window():
    with pytest.raises(ValueError):
        adjust_difficulty(
            [],
            "student_001",
            "biology.cells",
            0.5,
            window_size=3,
            minimum_attempts=4,
        )


def test_selects_question_closest_to_target_difficulty():
    questions = [
        make_question("q1", 0.3),
        make_question("q2", 0.6),
        make_question("q3", 0.9),
    ]

    result = select_adaptive_question(
        questions,
        set(),
        0.65,
        "biology.cells",
    )

    assert result.question_id == "q2"


def test_excludes_already_answered_questions():
    questions = [
        make_question("q1", 0.5),
        make_question("q2", 0.6),
    ]

    result = select_adaptive_question(
        questions,
        {"q1"},
        0.5,
        "biology.cells",
    )

    assert result.question_id == "q2"


def test_ignores_questions_from_other_concepts():
    questions = [
        make_question("q1", 0.5, "biology.photosynthesis"),
        make_question("q2", 0.6, "biology.cells"),
    ]

    result = select_adaptive_question(
        questions,
        set(),
        0.5,
        "biology.cells",
    )

    assert result.question_id == "q2"


def test_uses_question_id_to_break_difficulty_ties():
    questions = [
        make_question("q2", 0.6),
        make_question("q1", 0.4),
    ]

    result = select_adaptive_question(
        questions,
        set(),
        0.5,
        "biology.cells",
    )

    assert result.question_id == "q1"


def test_returns_none_when_all_questions_are_answered():
    questions = [
        make_question("q1", 0.4),
        make_question("q2", 0.6),
    ]

    result = select_adaptive_question(
        questions,
        {"q1", "q2"},
        0.5,
        "biology.cells",
    )

    assert result is None


def test_returns_none_when_no_questions_exist():
    result = select_adaptive_question(
        [],
        set(),
        0.5,
        "biology.cells",
    )

    assert result is None


def test_rejects_invalid_target_difficulty():
    questions = [make_question("q1", 0.5)]

    with pytest.raises(ValueError):
        select_adaptive_question(
            questions,
            set(),
            1.5,
            "biology.cells",
        )


def test_rejects_empty_concept_id():
    questions = [make_question("q1", 0.5)]

    with pytest.raises(ValueError):
        select_adaptive_question(
            questions,
            set(),
            0.5,
            "",
        )
