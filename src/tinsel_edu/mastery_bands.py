"""Turn mastery estimates into the bands learners see.

Learners see a band, not a number. The cut-offs are the recommender's own
thresholds, so "mastered" here means the same as "mastered" when the
recommender decides whether a prerequisite is met.
"""

from .recommender import LOW_MASTERY_THRESHOLD, STRONG_MASTERY_THRESHOLD

NOT_STARTED = "not_started"
NEEDS_WORK = "needs_work"
DEVELOPING = "developing"
MASTERED = "mastered"


def mastery_band(mastery: float | None, attempts: int) -> str:
    """Return the band for a concept's mastery estimate."""

    if mastery is None or attempts <= 0:
        return NOT_STARTED

    if mastery >= STRONG_MASTERY_THRESHOLD:
        return MASTERED

    if mastery < LOW_MASTERY_THRESHOLD:
        return NEEDS_WORK

    return DEVELOPING
