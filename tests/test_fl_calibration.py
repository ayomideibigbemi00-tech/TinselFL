"""Tests for question-difficulty calibration (tinsel_fl.calibration)."""

import random

import pytest

from tinsel_fl.calibration import (
    LOGIT_SCALE,
    QuestionStatistics,
    Response,
    calibrate_difficulties,
    difficulty_to_logit,
    logit_to_difficulty,
    newton_logit_step,
    probability_correct,
    question_statistics,
)


def test_difficulty_scale_round_trips():
    for difficulty in (0.0, 0.1, 0.5, 0.73, 1.0):
        assert logit_to_difficulty(difficulty_to_logit(difficulty)) == pytest.approx(
            difficulty
        )

    assert difficulty_to_logit(0.5) == 0.0
    assert difficulty_to_logit(1.0) == LOGIT_SCALE / 2


def test_logit_to_difficulty_clamps():
    assert logit_to_difficulty(99.0) == 1.0
    assert logit_to_difficulty(-99.0) == 0.0


@pytest.mark.parametrize("difficulty", [-0.01, 1.01])
def test_difficulty_to_logit_rejects_out_of_range(difficulty):
    with pytest.raises(ValueError):
        difficulty_to_logit(difficulty)


def test_probability_correct():
    assert probability_correct(0.0, 0.0) == pytest.approx(0.5)
    assert probability_correct(2.0, 0.0) > 0.85
    assert probability_correct(-2.0, 0.0) < 0.15
    # Extreme values do not overflow.
    assert probability_correct(-1000.0, 1000.0) == pytest.approx(0.0)
    assert probability_correct(1000.0, -1000.0) == pytest.approx(1.0)


def test_question_statistics_add_up_across_splits():
    """Statistics from two schools sum to those of the pooled answers.

    Federated rounds rely on this: a coordinator can add up each school's
    statistics instead of collecting raw answers.
    """

    rng = random.Random(7)
    rows = [
        Response(f"s/{rng.randrange(20)}", f"q{rng.randrange(5)}", rng.random() < 0.6)
        for _ in range(300)
    ]
    abilities = {f"s/{n}": rng.gauss(0, 1) for n in range(20)}
    logits = {f"q{n}": rng.gauss(0, 1) for n in range(5)}

    pooled = question_statistics(rows, abilities, logits)
    first = question_statistics(rows[:120], abilities, logits)
    second = question_statistics(rows[120:], abilities, logits)

    for question_id, item in pooled.items():
        parts = [part[question_id] for part in (first, second) if question_id in part]
        assert item.gradient == pytest.approx(sum(p.gradient for p in parts))
        assert item.curvature == pytest.approx(sum(p.curvature for p in parts))
        assert item.answers == sum(p.answers for p in parts)


def test_newton_step_with_no_answers_returns_towards_prior():
    empty = QuestionStatistics(gradient=0.0, curvature=0.0, answers=0)

    assert newton_logit_step(1.0, 0.0, empty, prior_sd=1.0) == pytest.approx(0.0)


def _simulated_answers(true_logits, learners, answers_each, seed):
    rng = random.Random(seed)
    abilities = {f"L{n}": rng.gauss(0, 1) for n in range(learners)}
    rows = []

    for learner, ability in abilities.items():
        for question_id in rng.sample(sorted(true_logits), answers_each):
            chance = probability_correct(ability, true_logits[question_id])
            rows.append(Response(learner, question_id, rng.random() < chance))

    return rows


def test_calibration_recovers_true_difficulty_from_plenty_of_answers():
    true_logits = {f"q{n}": -1.8 + 0.4 * n for n in range(10)}
    # The author labelled every question as middling.
    authored = {question_id: 0.5 for question_id in true_logits}
    # Each learner answers several questions, as in the simulation, so their
    # abilities (and through them the difficulties) can be pinned down.
    rows = _simulated_answers(true_logits, learners=600, answers_each=8, seed=1)

    result = calibrate_difficulties(rows, authored)

    assert result.converged
    for question_id, logit in true_logits.items():
        assert result.difficulties[question_id] == pytest.approx(
            logit_to_difficulty(logit), abs=0.06
        )
    assert sum(result.answer_counts.values()) == len(rows)


def test_few_answers_stay_close_to_the_authored_difficulty():
    authored = {"q": 0.3}
    rows = [Response("L1", "q", False)]

    result = calibrate_difficulties(rows, authored)

    # One wrong answer nudges the question harder, but only a little.
    assert 0.3 < result.difficulties["q"] < 0.45


def test_only_answered_questions_are_returned():
    authored = {"q1": 0.5, "q2": 0.5}

    result = calibrate_difficulties([Response("L1", "q1", True)], authored)

    assert set(result.difficulties) == {"q1"}


def test_calibration_rejects_bad_input():
    with pytest.raises(ValueError):
        calibrate_difficulties([], {"q": 0.5})

    with pytest.raises(KeyError):
        calibrate_difficulties([Response("L1", "unknown", True)], {"q": 0.5})

    with pytest.raises(ValueError):
        calibrate_difficulties([Response("L1", "q", True)], {"q": 0.5}, prior_sd=0)

    with pytest.raises(ValueError):
        calibrate_difficulties(
            [Response("L1", "q", True)], {"q": 0.5}, max_iterations=0
        )
