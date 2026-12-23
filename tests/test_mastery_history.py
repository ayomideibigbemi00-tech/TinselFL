"""Tests for the week-by-week mastery history."""

import pytest

from tinsel_edu.data import Interaction
from tinsel_edu.mastery_history import WEEK_SECONDS, build_mastery_history

NOW = 100 * WEEK_SECONDS


def answer(concept_id, correct, weeks_ago, learner_id="ada", offset=0):
    return Interaction(
        learner_id=learner_id,
        school_id="school",
        concept_id=concept_id,
        question_id="q",
        difficulty=0.5,
        correct=correct,
        timestamp=NOW - weeks_ago * WEEK_SECONDS + offset,
    )


def test_no_answers_gives_no_points():
    assert build_mastery_history("ada", [], NOW) == []
    assert (
        build_mastery_history("ada", [answer("a", True, 1, learner_id="bola")], NOW)
        == []
    )


def test_bands_move_as_answers_arrive():
    answers = [answer("fractions", False, 2) for _ in range(3)]
    answers += [answer("fractions", True, 1) for _ in range(3)]
    answers += [answer("fractions", True, 0) for _ in range(6)]
    answers += [answer("ratio", False, 0)]

    points = build_mastery_history("ada", answers, NOW)

    assert [point.at for point in points] == [
        NOW - 2 * WEEK_SECONDS,
        NOW - WEEK_SECONDS,
        NOW,
    ]
    assert [point.bands for point in points] == [
        {"fractions": "needs_work"},
        {"fractions": "developing"},
        # ratio: one wrong answer, (0 + 1) / (1 + 2) = 0.33.
        {"fractions": "mastered", "ratio": "needs_work"},
    ]


def test_a_point_counts_answers_up_to_and_including_its_moment():
    answers = [answer("a", True, 1), answer("b", True, 1, offset=1)]

    points = build_mastery_history("ada", answers, NOW)

    assert set(points[0].bands) == {"a"}
    assert set(points[1].bands) == {"a", "b"}


def test_old_answers_still_count_but_only_the_last_weeks_are_shown():
    points = build_mastery_history("ada", [answer("a", True, 30)], NOW, weeks=4)

    assert len(points) == 4
    assert {tuple(point.bands) for point in points} == {("a",)}


def test_the_current_point_includes_answers_ahead_of_the_clock():
    points = build_mastery_history("ada", [answer("a", True, 0, offset=30)], NOW)

    assert [point.at for point in points] == [NOW]


def test_weeks_must_be_positive():
    with pytest.raises(ValueError):
        build_mastery_history("ada", [], NOW, weeks=0)
