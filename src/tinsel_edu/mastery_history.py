"""Show how a learner's mastery bands have changed, week by week.

Nothing extra is stored: each point replays the learner's saved answers up to
that moment through the same mastery estimator and band thresholds used
everywhere else, so the last point always agrees with the mastery map.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from .data import Interaction
from .mastery import estimate_mastery
from .mastery_bands import mastery_band

WEEK_SECONDS = 7 * 24 * 60 * 60
DEFAULT_WEEKS = 8


@dataclass(frozen=True, slots=True)
class MasteryPoint:
    """The band of every concept the learner had started by ``at``."""

    at: int
    bands: dict[str, str]


def build_mastery_history(
    learner_id: str,
    interactions: Iterable[Interaction],
    now: int,
    weeks: int = DEFAULT_WEEKS,
) -> list[MasteryPoint]:
    """Return up to ``weeks`` points, seven days apart, oldest first.

    The last point is ``now`` and counts every saved answer. Weeks before the
    learner's first answer are left out, so a learner with no answers gets an
    empty list.
    """

    if weeks <= 0:
        raise ValueError("weeks must be positive")

    own = [item for item in interactions if item.learner_id == learner_id]

    if not own:
        return []

    points = []

    for weeks_ago in range(weeks - 1, -1, -1):
        at = now - weeks_ago * WEEK_SECONDS
        # The current point takes everything, even an answer stamped slightly
        # ahead of this clock, so it cannot disagree with the mastery map.
        answered = (
            own if weeks_ago == 0 else [item for item in own if item.timestamp <= at]
        )

        if answered:
            points.append(
                MasteryPoint(
                    at=at,
                    bands={
                        concept_id: mastery_band(mastery, attempts=1)
                        for (_, concept_id), mastery in estimate_mastery(
                            answered
                        ).items()
                    },
                )
            )

    return points
