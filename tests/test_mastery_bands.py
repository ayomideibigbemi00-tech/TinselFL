"""Tests for learner-facing mastery bands."""

import pytest

from tinsel_edu.mastery_bands import (
    DEVELOPING,
    MASTERED,
    NEEDS_WORK,
    NOT_STARTED,
    mastery_band,
)


@pytest.mark.parametrize(
    ("mastery", "attempts", "band"),
    [
        (None, 0, NOT_STARTED),
        (0.5, 0, NOT_STARTED),
        (0.39, 3, NEEDS_WORK),
        (0.40, 3, DEVELOPING),
        (0.69, 3, DEVELOPING),
        (0.70, 3, MASTERED),
        (0.95, 3, MASTERED),
    ],
)
def test_bands_follow_recommender_thresholds(mastery, attempts, band):
    assert mastery_band(mastery, attempts) == band
