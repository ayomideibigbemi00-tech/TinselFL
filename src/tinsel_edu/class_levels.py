"""School classes (JSS1 to SS3) and class-aware recommendation scope.

A learner chooses the class they are in. Recommendations then start at that
class instead of at the first concept of JSS1, while staying prerequisite-aware:

- The pool of concepts to recommend is the learner's class, plus any concept
  from an earlier class that the learner has already practised, plus the direct
  prerequisites of any concept they are struggling with.
- A prerequisite from an earlier class that the learner has never attempted is
  *presumed* known, because they have already been taught it. Once they attempt
  it, their real mastery counts, with the usual 0.70 threshold.
- When the learner struggles with a concept (at least
  ``STRUGGLING_MIN_ATTEMPTS`` answers and mastery below the low-mastery
  threshold), its prerequisites are no longer presumed. They join the pool, so
  the recommender sends the learner back one step to check the foundation, and
  further back only if that foundation is also weak.

Prerequisites inside the learner's own class are never presumed.
Concepts whose subject has no class (for example the demo arithmetic
curriculum) are left out of class scoping; if the learner's class has no
concepts at all, there is no scope and the whole curriculum is used as before.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .concepts import Concept
from .recommender import LOW_MASTERY_THRESHOLD

CLASS_LEVELS = ("jss1", "jss2", "jss3", "ss1", "ss2", "ss3")

CLASS_LABELS = {
    "jss1": "JSS1",
    "jss2": "JSS2",
    "jss3": "JSS3",
    "ss1": "SS1",
    "ss2": "SS2",
    "ss3": "SS3",
}

# Answers needed on a concept before low mastery counts as struggling, so a
# single slip does not send a learner back to an earlier class.
STRUGGLING_MIN_ATTEMPTS = 3

_SUBJECT_PREFIX = re.compile(r"^(jss[1-3]|s?ss[1-3])_")


def validate_class_level(class_level: str, allow_empty: bool = False) -> str:
    """Return a known class level, or raise ValueError."""

    if allow_empty and class_level == "":
        return class_level

    if class_level not in CLASS_LEVELS:
        raise ValueError(
            f"Unknown class {class_level!r}; expected one of " + ", ".join(CLASS_LEVELS)
        )

    return class_level


def class_rank(class_level: str) -> int:
    """Position of a class in the school sequence (JSS1 is 0)."""

    return CLASS_LEVELS.index(validate_class_level(class_level))


def infer_class_level(subject_id: str) -> str:
    """Guess a subject's class from an ID such as ``sss2_mathematics``.

    Used only to fill in databases seeded before subjects stored their class.
    Returns an empty string when the ID does not name a class.
    """

    match = _SUBJECT_PREFIX.match(subject_id)

    if match is None:
        return ""

    prefix = match.group(1)

    # NERDC bundles write senior classes as sss1..sss3; Tinsel uses ss1..ss3.
    return prefix[1:] if prefix.startswith("sss") else prefix


@dataclass(frozen=True)
class ClassScope:
    """Which concepts to recommend from, and which prerequisites to presume."""

    class_level: str
    pool: tuple[str, ...]
    presumed: frozenset[str]
    # Earlier-class prerequisites of concepts the learner is struggling with.
    exposed: frozenset[str] = frozenset()


def class_scope(
    class_level: str,
    concepts: Iterable[Concept],
    subject_levels: Mapping[str, str],
    mastery: Mapping[str, float],
    attempts: Mapping[str, int],
) -> ClassScope | None:
    """Work out the recommendation scope for a learner in ``class_level``.

    ``subject_levels`` maps subject IDs to class levels ("" for none).
    ``mastery`` and ``attempts`` are this learner's, keyed by concept ID.
    Returns None when the learner's class has no concepts, so callers fall
    back to the whole curriculum.
    """

    rank = class_rank(class_level)
    records = list(concepts)

    def level_of(concept: Concept) -> str:
        return subject_levels.get(concept.subject_id, "")

    in_class = {
        concept.concept_id for concept in records if level_of(concept) == class_level
    }

    if not in_class:
        return None

    earlier = {
        concept.concept_id
        for concept in records
        if level_of(concept) in CLASS_LEVELS and class_rank(level_of(concept)) < rank
    }

    struggling = {
        concept_id
        for concept_id, count in attempts.items()
        if count >= STRUGGLING_MIN_ATTEMPTS
        and mastery.get(concept_id, 0.0) < LOW_MASTERY_THRESHOLD
    }

    # The foundations of a concept the learner is struggling with must be shown,
    # not assumed.
    exposed = {
        prerequisite_id
        for concept in records
        if concept.concept_id in struggling
        for prerequisite_id in concept.prerequisites
        if prerequisite_id in earlier
    }

    practised_earlier = {
        concept_id for concept_id in earlier if attempts.get(concept_id, 0) > 0
    }

    pool = in_class | practised_earlier | exposed

    return ClassScope(
        class_level=class_level,
        pool=tuple(sorted(pool)),
        presumed=frozenset(earlier - exposed),
        exposed=frozenset(exposed),
    )
