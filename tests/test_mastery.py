"""Tests for learner mastery estimation."""

import pytest

from tinsel_edu.data import Interaction
from tinsel_edu.mastery import estimate_mastery


def make_interaction(
    learner_id: str = "learner1",
    concept_id: str = "algebra",
    correct: bool = True,
    difficulty: float = 0.5,
    timestamp: int = 1_800_000_000,
) -> Interaction:
    """Create an interaction for testing."""

    return Interaction(
        learner_id=learner_id,
        school_id="institution1",
        concept_id=concept_id,
        question_id="q1",
        difficulty=difficulty,
        correct=correct,
        timestamp=timestamp,
    )


def test_empty_interactions_return_empty_estimates() -> None:
    assert estimate_mastery([]) == {}


def test_mastery_estimate_with_prior() -> None:
    interactions = [
        make_interaction(correct=True),
        make_interaction(correct=True),
        make_interaction(correct=False),
    ]

    estimates = estimate_mastery(interactions)

    assert estimates[("learner1", "algebra")] == pytest.approx(0.6)


def test_perfect_answers_produce_high_mastery() -> None:
    interactions = [make_interaction(correct=True) for _ in range(5)]

    estimates = estimate_mastery(interactions)

    assert estimates[("learner1", "algebra")] > 0.5


def test_incorrect_answers_produce_low_mastery() -> None:
    interactions = [make_interaction(correct=False) for _ in range(5)]

    estimates = estimate_mastery(interactions)

    assert estimates[("learner1", "algebra")] < 0.5


def test_difficult_correct_answer_contributes_more_evidence() -> None:
    easy = estimate_mastery([make_interaction(correct=True, difficulty=0.0)])

    difficult = estimate_mastery([make_interaction(correct=True, difficulty=1.0)])

    assert difficult[("learner1", "algebra")] > easy[("learner1", "algebra")]


def test_easy_incorrect_answer_contributes_more_evidence() -> None:
    """Missing an easy question is stronger evidence of low mastery."""

    easy = estimate_mastery([make_interaction(correct=False, difficulty=0.0)])

    difficult = estimate_mastery([make_interaction(correct=False, difficulty=1.0)])

    assert easy[("learner1", "algebra")] < difficult[("learner1", "algebra")]


def test_incorrect_answer_weights_match_documented_formula() -> None:
    easy = estimate_mastery([make_interaction(correct=False, difficulty=0.0)])
    difficult = estimate_mastery([make_interaction(correct=False, difficulty=1.0)])

    # Incorrect weight is 1.5 - difficulty; prior adds 2 * 0.5 = 1 to the
    # numerator and 2 to the denominator.
    assert easy[("learner1", "algebra")] == pytest.approx(1.0 / 3.5)
    assert difficult[("learner1", "algebra")] == pytest.approx(1.0 / 2.5)


def test_correct_answer_weights_match_documented_formula() -> None:
    easy = estimate_mastery([make_interaction(correct=True, difficulty=0.0)])
    difficult = estimate_mastery([make_interaction(correct=True, difficulty=1.0)])

    # Correct weight is 0.5 + difficulty.
    assert easy[("learner1", "algebra")] == pytest.approx(1.5 / 2.5)
    assert difficult[("learner1", "algebra")] == pytest.approx(2.5 / 3.5)


def test_correct_and_incorrect_weights_are_equal_at_mid_difficulty() -> None:
    correct = estimate_mastery([make_interaction(correct=True, difficulty=0.5)])
    incorrect = estimate_mastery([make_interaction(correct=False, difficulty=0.5)])

    # Equal weights of 1.0 make the two outcomes mirror images around the
    # prior mean.
    assert (
        correct[("learner1", "algebra")] + incorrect[("learner1", "algebra")]
    ) == pytest.approx(1.0)


def test_missing_easy_question_lowers_mastery_more_than_missing_hard() -> None:
    after_easy_miss = estimate_mastery(
        [
            make_interaction(correct=True, difficulty=0.5),
            make_interaction(correct=False, difficulty=0.1),
        ]
    )

    after_hard_miss = estimate_mastery(
        [
            make_interaction(correct=True, difficulty=0.5),
            make_interaction(correct=False, difficulty=0.9),
        ]
    )

    assert after_easy_miss[("learner1", "algebra")] == pytest.approx(2.0 / 4.4)
    assert after_hard_miss[("learner1", "algebra")] == pytest.approx(2.0 / 3.6)
    assert (
        after_easy_miss[("learner1", "algebra")]
        < after_hard_miss[("learner1", "algebra")]
    )


def test_all_correct_estimates_are_unchanged_by_incorrect_weighting() -> None:
    interactions = [
        make_interaction(correct=True, difficulty=0.9),
    ]

    estimates = estimate_mastery(interactions)

    # (1.4 + 1.0) / (1.4 + 2.0)
    assert estimates[("learner1", "algebra")] == pytest.approx(2.4 / 3.4)


def test_mastery_is_calculated_separately_per_concept() -> None:
    interactions = [
        make_interaction(concept_id="algebra", correct=True),
        make_interaction(concept_id="geometry", correct=False),
    ]

    estimates = estimate_mastery(interactions)

    assert estimates[("learner1", "algebra")] > 0.5
    assert estimates[("learner1", "geometry")] < 0.5


def test_mastery_is_calculated_separately_per_learner() -> None:
    interactions = [
        make_interaction(learner_id="learner1", correct=True),
        make_interaction(learner_id="learner2", correct=False),
    ]

    estimates = estimate_mastery(interactions)

    assert estimates[("learner1", "algebra")] > 0.5
    assert estimates[("learner2", "algebra")] < 0.5


@pytest.mark.parametrize("prior_strength", [0, -1])
def test_invalid_prior_strength_is_rejected(
    prior_strength: float,
) -> None:
    with pytest.raises(ValueError):
        estimate_mastery([], prior_strength=prior_strength)


@pytest.mark.parametrize("prior_mean", [-0.1, 1.1])
def test_invalid_prior_mean_is_rejected(prior_mean: float) -> None:
    with pytest.raises(ValueError):
        estimate_mastery([], prior_mean=prior_mean)
