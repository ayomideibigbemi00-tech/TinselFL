"""Recommend concepts for learners to practise."""

from collections.abc import Iterable
from dataclasses import dataclass

from .concepts import Concept
from .data import Interaction
from .mastery import estimate_mastery

# Recommendation policies. Keep these thresholds independent.
PREREQUISITE_MASTERY_THRESHOLD = 0.70
STRONG_MASTERY_THRESHOLD = 0.70
LOW_MASTERY_THRESHOLD = 0.40

# Diagnostic reason identifiers.
NO_AVAILABLE_QUESTIONS = "no_available_questions"
PREREQUISITES_NOT_MET = "prerequisites_not_met"


@dataclass(frozen=True)
class UnmetPrerequisite:
    """Describe a prerequisite that has not reached the required mastery."""

    prerequisite_id: str
    mastery: float | None
    attempts: int
    available: bool


class NoEligibleConceptError(ValueError):
    """Raised when no concept can currently be recommended."""

    def __init__(
        self,
        reason: str,
        blockers: dict[str, tuple[UnmetPrerequisite, ...]] | None = None,
    ) -> None:
        self.reason = reason
        self.blockers = blockers if blockers is not None else {}

        if reason == NO_AVAILABLE_QUESTIONS:
            message = "No concepts have available questions"

        elif reason == PREREQUISITES_NOT_MET:
            message = "No available concepts meet their prerequisite requirements"

            details: list[str] = []

            for concept_id, unmet_prerequisites in sorted(self.blockers.items()):
                for blocker in unmet_prerequisites:
                    if blocker.mastery is None:
                        status = "not attempted"
                    else:
                        status = f"mastery {blocker.mastery:.2f}"

                    if not blocker.available:
                        status += "; not among the available concepts"

                    details.append(
                        f"{concept_id} needs {blocker.prerequisite_id} ({status})"
                    )

            visible_details = details[:5]

            if len(details) > 5:
                visible_details.append(f"and {len(details) - 5} more")

            if visible_details:
                message += ": " + "; ".join(visible_details)

        else:
            message = "No eligible concept is available"

        super().__init__(message)


def _count_prerequisites(
    concept_records: dict[str, Concept],
    concept_ids: Iterable[str],
    skip: frozenset[str] = frozenset(),
) -> dict[str, int]:
    """Count distinct direct and indirect prerequisites.

    Missing prerequisite records are still counted. Circular prerequisite
    relationships are handled safely, and a concept is never counted as
    its own prerequisite. Prerequisites in ``skip`` (presumed known) are
    neither counted nor followed.
    """

    counts: dict[str, int] = {}

    for concept_id in concept_ids:
        discovered: set[str] = set()

        record = concept_records.get(concept_id)
        pending = list(record.prerequisites) if record is not None else []

        while pending:
            prerequisite_id = pending.pop()

            if (
                prerequisite_id == concept_id
                or prerequisite_id in discovered
                or prerequisite_id in skip
            ):
                continue

            discovered.add(prerequisite_id)

            prerequisite = concept_records.get(prerequisite_id)

            if prerequisite is not None:
                pending.extend(prerequisite.prerequisites)

        counts[concept_id] = len(discovered)

    return counts


def _builds_on(
    concept_records: dict[str, Concept], concept_id: str, prerequisite_id: str
) -> bool:
    """Whether a concept needs another one first, directly or indirectly."""

    seen: set[str] = set()
    pending = [concept_id]

    while pending:
        record = concept_records.get(pending.pop())

        for item in record.prerequisites if record is not None else ():
            if item == prerequisite_id:
                return True

            if item not in seen:
                seen.add(item)
                pending.append(item)

    return False


def recommend_next_concept(
    interactions: Iterable[Interaction],
    learner_id: str,
    all_concepts: Iterable[str],
    available_concepts: Iterable[str] | None = None,
    concept_records: Iterable[Concept] | None = None,
    presumed_mastered: Iterable[str] | None = None,
) -> dict[str, object]:
    """Recommend an available concept the learner is ready to study.

    Recommendations use only the selected learner's interactions.

    When concept records are supplied:
    - Concepts with unmet prerequisites are excluded.
    - Prerequisites must meet PREREQUISITE_MASTERY_THRESHOLD.
    - Unattempted concepts are ordered by total prerequisite count,
      including indirect prerequisites (presumed ones that the learner
      has not attempted are not counted), then by curriculum position
      (teaching order; 0 means unordered), then by concept ID.
    - Blocked recommendations include diagnostic information.

    ``presumed_mastered`` names prerequisites to treat as met while the
    learner has never attempted them (for example, concepts from earlier
    school classes; see ``class_levels``). Once attempted, their estimated
    mastery is used as usual. Without it, an unattempted prerequisite is unmet.

    Without concept records, the original alphabetical ID-only behaviour
    is preserved.
    """

    if not isinstance(learner_id, str) or not learner_id.strip():
        raise ValueError("learner_id cannot be empty")

    rows = list(interactions)
    concepts = sorted(set(all_concepts))
    requested = set(concepts)

    if not concepts:
        raise ValueError("At least one concept must be provided")

    available_set: set[str] | None = None

    if available_concepts is not None:
        available_set = set(available_concepts)

        concepts = [
            concept_id for concept_id in concepts if concept_id in available_set
        ]

        if not concepts:
            raise NoEligibleConceptError(NO_AVAILABLE_QUESTIONS)

    # Isolate the learner before calculating mastery or attempt counts.
    learner_rows = [row for row in rows if row.learner_id == learner_id]

    estimates = estimate_mastery(learner_rows)
    presumed = set(presumed_mastered) if presumed_mastered is not None else set()

    concept_map: dict[str, Concept] | None = None
    prerequisite_counts: dict[str, int] = {}
    blockers: dict[str, tuple[UnmetPrerequisite, ...]] = {}

    if concept_records is not None:
        concept_map = {concept.concept_id: concept for concept in concept_records}

        missing = [
            concept_id for concept_id in concepts if concept_id not in concept_map
        ]

        if missing:
            raise KeyError(f"Unknown concepts in recommendation request: {missing}")

        attempted_ids = {row.concept_id for row in learner_rows}

        prerequisite_counts = _count_prerequisites(
            concept_map,
            concepts,
            skip=frozenset(presumed - attempted_ids),
        )

        eligible: list[str] = []

        for concept_id in concepts:
            concept = concept_map[concept_id]
            unmet: list[UnmetPrerequisite] = []

            for prerequisite_id in concept.prerequisites:
                prerequisite_mastery = estimates.get((learner_id, prerequisite_id))

                prerequisite_attempts = sum(
                    1 for row in learner_rows if row.concept_id == prerequisite_id
                )

                if prerequisite_attempts == 0 and prerequisite_id in presumed:
                    continue

                if (
                    prerequisite_mastery is None
                    or prerequisite_mastery < PREREQUISITE_MASTERY_THRESHOLD
                ):
                    prerequisite_available = (
                        available_set is None or prerequisite_id in available_set
                    )

                    unmet.append(
                        UnmetPrerequisite(
                            prerequisite_id=prerequisite_id,
                            mastery=prerequisite_mastery,
                            attempts=prerequisite_attempts,
                            available=prerequisite_available,
                        )
                    )

            if unmet:
                blockers[concept_id] = tuple(unmet)
            else:
                eligible.append(concept_id)

        concepts = eligible

        if not concepts:
            raise NoEligibleConceptError(
                PREREQUISITES_NOT_MET,
                blockers,
            )

    # Build recommendation candidates using this learner's history only.
    ranked: list[dict[str, object]] = []

    for concept_id in concepts:
        mastery = estimates.get((learner_id, concept_id))

        attempts = sum(1 for row in learner_rows if row.concept_id == concept_id)

        ranked.append(
            {
                "concept_id": concept_id,
                "mastery": mastery if mastery is not None else 0.0,
                "attempts": attempts,
            }
        )

    attempted = [item for item in ranked if item["attempts"] > 0]

    unattempted = [item for item in ranked if item["attempts"] == 0]

    # Curriculum-aware ordering applies to unattempted concepts.
    # ID-only calls retain alphabetical ordering.
    if concept_map is not None:
        unattempted.sort(
            key=lambda item: (
                prerequisite_counts.get(item["concept_id"], 0),
                concept_map[item["concept_id"]].position,
                item["concept_id"],
            )
        )

    # Practised concepts below strong mastery that cannot be recommended now:
    # a prerequisite is unmet, or no new questions are left. The reason must
    # not claim the learner has nothing weaker than the recommendation.
    candidates = {item["concept_id"] for item in attempted}
    set_aside = {
        concept_id: mastery
        for (_, concept_id), mastery in estimates.items()
        if concept_id in requested
        and concept_id not in candidates
        and mastery < STRONG_MASTERY_THRESHOLD
    }

    if not attempted:
        recommendation = unattempted[0]

        if any(row.concept_id in requested for row in learner_rows):
            # The learner has history here, but no concept they practised can
            # continue now (no unanswered questions, or a prerequisite is unmet).
            # Practice outside the requested concepts (another class, say)
            # does not count.
            if any(row.concept_id in blockers for row in learner_rows):
                reason = (
                    "The concepts you have practised are not ready to continue "
                    "right now. Start this concept next."
                )

            else:
                reason = (
                    "The concepts you have practised have no new questions right "
                    "now. Start this concept next."
                )

        else:
            reason = (
                "No recorded attempts. Start with this concept to establish a baseline."
            )

    elif unattempted and all(
        item["mastery"] >= STRONG_MASTERY_THRESHOLD for item in attempted
    ):
        recommendation = unattempted[0]

        if set_aside:
            reason = (
                "The concepts you can continue now show strong mastery. "
                "Explore a new concept."
            )

        else:
            reason = (
                "Previously attempted concepts show strong mastery. "
                "Explore a new concept."
            )

    else:
        recommendation = min(
            attempted,
            key=lambda item: (
                item["mastery"],
                item["attempts"],
                item["concept_id"],
            ),
        )

        if all(item["mastery"] >= STRONG_MASTERY_THRESHOLD for item in attempted):
            reason = (
                "All available concepts show strong mastery. "
                "Continue practising to maintain progress."
            )

        elif recommendation["mastery"] < LOW_MASTERY_THRESHOLD:
            reason = (
                "This concept has low estimated mastery. "
                "Additional practice is recommended."
            )

        elif any(mastery < recommendation["mastery"] for mastery in set_aside.values()):
            reason = (
                "This concept has the lowest estimated mastery "
                "among the concepts you can continue now."
            )

        else:
            reason = (
                "This concept has the lowest estimated mastery "
                "among the attempted concepts."
            )

    # When a weaker concept is waiting for this one, that is the real reason.
    if concept_map is not None and recommendation["mastery"] < (
        PREREQUISITE_MASTERY_THRESHOLD
    ):
        waiting = [
            (mastery, concept_id)
            for concept_id, mastery in set_aside.items()
            if concept_id in blockers
            and (recommendation["attempts"] == 0 or mastery < recommendation["mastery"])
            and _builds_on(concept_map, concept_id, recommendation["concept_id"])
        ]

        if waiting:
            name = concept_map[min(waiting)[1]].name
            reason = (
                f"{name} builds on this concept. "
                "Work on this one first, then go back to it."
            )

    # Select a question difficulty based on the recommended concept's mastery.
    mastery = recommendation["mastery"]

    if mastery < LOW_MASTERY_THRESHOLD:
        recommended_difficulty = 0.30

    elif mastery < STRONG_MASTERY_THRESHOLD:
        recommended_difficulty = 0.50

    else:
        recommended_difficulty = 0.70

    result: dict[str, object] = {
        "learner_id": learner_id,
        "recommended_concept": recommendation["concept_id"],
        "estimated_mastery": mastery,
        "attempts": recommendation["attempts"],
        "recommended_difficulty": recommended_difficulty,
        "reason": reason,
    }

    if concept_map is not None:
        selected_concept = concept_map[recommendation["concept_id"]]

        result["concept_name"] = selected_concept.name
        result["prerequisites"] = selected_concept.prerequisites

    return result
