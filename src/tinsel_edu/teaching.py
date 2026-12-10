"""What a class knows: the teacher's view of one school's learning records.

Everything here reads one institution's database. The caller decides which
students may be shown (the directory's roster, filtered to the classes the
teacher may see); this module only summarises their learning records.

Teachers see mastery as bands (``mastery_bands``), never as numbers, and
nothing here writes mastery: it comes only from the estimator and answers.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from .assessment_service import AssessmentService
from .mastery_bands import DEVELOPING, MASTERED, NEEDS_WORK, NOT_STARTED, mastery_band
from .repositories import ConceptRepository, SubjectRepository, TopicRepository

BANDS = (MASTERED, DEVELOPING, NEEDS_WORK, NOT_STARTED)

# A student needs attention when they are in "needs work" on at least one
# concept after this many answers there, so one early slip does not flag them.
ATTENTION_MIN_ATTEMPTS = 3

# Days without an answer before a student counts as inactive this week.
ACTIVE_WINDOW_SECONDS = 7 * 86_400


@dataclass(frozen=True)
class Learner:
    """One student to summarise. ``learner_id`` is their account ID."""

    membership_id: str
    learner_id: str
    display_name: str
    class_level: str
    awaiting_confirmation: bool = False


@dataclass(frozen=True)
class ConceptInfo:
    concept_id: str
    name: str
    topic_id: str
    topic_name: str
    class_level: str
    prerequisites: tuple[str, ...]


@dataclass
class LearnerSummary:
    membership_id: str
    display_name: str
    class_level: str
    awaiting_confirmation: bool
    bands: dict[str, str]
    band_counts: dict[str, int]
    needs_attention: bool
    # Concept IDs from ``summarise_learner``; names in a ``ClassReport``.
    struggling_with: list[str]
    last_answer_at: int | None
    answers: int


@dataclass
class ConceptGap:
    """A concept, and the students who are in "needs work" on it."""

    concept_id: str
    name: str
    students: list[str] = field(default_factory=list)


@dataclass
class ClassReport:
    class_level: str
    concepts: list[ConceptInfo]
    students: list[LearnerSummary]
    band_totals: dict[str, int]
    weak_concepts: list[ConceptGap]
    missing_prerequisites: list[ConceptGap]
    active_this_week: int


class TeachingService:
    """Summaries of learners' records in one institution database."""

    def __init__(
        self,
        assessment: AssessmentService,
        concepts: ConceptRepository,
        subjects: SubjectRepository,
        topics: TopicRepository,
    ) -> None:
        self.assessment = assessment
        self.concepts = concepts
        self.subjects = subjects
        self.topics = topics

    def concept_catalogue(self) -> dict[str, ConceptInfo]:
        """Every concept with its topic name and class, in teaching order."""

        subject_levels = {
            subject.subject_id: subject.class_level
            for subject in self.subjects.get_all()
        }
        topic_names = {topic.topic_id: topic.name for topic in self.topics.get_all()}

        return {
            concept.concept_id: ConceptInfo(
                concept_id=concept.concept_id,
                name=concept.name,
                topic_id=concept.topic_id,
                topic_name=topic_names.get(concept.topic_id, ""),
                class_level=subject_levels.get(concept.subject_id, ""),
                prerequisites=tuple(concept.prerequisites),
            )
            for concept in self.concepts.get_all()
        }

    def learner_progress(self, learner_id: str) -> dict[str, dict]:
        """Per-concept attempts and mastery for one learner (internal use)."""

        return self.assessment.get_progress(learner_id)["concepts"]

    def summarise_learner(
        self,
        learner: Learner,
        concept_ids: Sequence[str],
    ) -> tuple[LearnerSummary, dict[str, str]]:
        """A learner's bands on the given concepts, plus bands on everything."""

        progress = self.learner_progress(learner.learner_id)
        all_bands = {
            concept_id: mastery_band(stats.get("mastery"), stats.get("attempts", 0))
            for concept_id, stats in progress.items()
        }
        bands = {
            concept_id: all_bands.get(concept_id, NOT_STARTED)
            for concept_id in concept_ids
        }
        struggling = [
            concept_id
            for concept_id, stats in progress.items()
            if all_bands[concept_id] == NEEDS_WORK
            and stats.get("attempts", 0) >= ATTENTION_MIN_ATTEMPTS
        ]
        responses = self.assessment.responses.get_by_learner(learner.learner_id)
        last = max((response.timestamp for response in responses), default=None)
        counts = Counter(bands.values())

        summary = LearnerSummary(
            membership_id=learner.membership_id,
            display_name=learner.display_name,
            class_level=learner.class_level,
            awaiting_confirmation=learner.awaiting_confirmation,
            bands=bands,
            band_counts={band: counts.get(band, 0) for band in BANDS},
            needs_attention=bool(struggling),
            struggling_with=struggling,
            last_answer_at=last,
            answers=len(responses),
        )
        return summary, all_bands

    def class_report(
        self,
        class_level: str,
        learners: Iterable[Learner],
        now: int,
        limit: int = 6,
    ) -> ClassReport:
        """Bands for every student and concept in a class, and its gaps.

        ``weak_concepts`` are the class's concepts with the most students in
        "needs work". ``missing_prerequisites`` are prerequisites (from any
        class) that students are not secure on, counted only for students who
        are in "needs work" on a concept that builds on them: the gaps most
        likely to explain why the class is stuck.
        """

        catalogue = self.concept_catalogue()
        concepts = [
            info for info in catalogue.values() if info.class_level == class_level
        ]
        concept_ids = [info.concept_id for info in concepts]

        summaries: list[LearnerSummary] = []
        weak: dict[str, ConceptGap] = {}
        missing: dict[str, ConceptGap] = {}

        for learner in learners:
            summary, all_bands = self.summarise_learner(learner, concept_ids)
            summaries.append(summary)
            name = learner.display_name

            for concept_id, band in summary.bands.items():
                if band != NEEDS_WORK:
                    continue

                gap = weak.setdefault(
                    concept_id,
                    ConceptGap(concept_id, catalogue[concept_id].name),
                )
                gap.students.append(name)

                for prerequisite in catalogue[concept_id].prerequisites:
                    if prerequisite not in catalogue:
                        continue

                    if all_bands.get(prerequisite) not in (NEEDS_WORK, DEVELOPING):
                        continue

                    entry = missing.setdefault(
                        prerequisite,
                        ConceptGap(prerequisite, catalogue[prerequisite].name),
                    )

                    if name not in entry.students:
                        entry.students.append(name)

        # Teachers read names; stuck concepts may be from earlier classes.
        for summary in summaries:
            summary.struggling_with = [
                catalogue[concept_id].name
                for concept_id in summary.struggling_with
                if concept_id in catalogue
            ]

        totals = Counter()

        for summary in summaries:
            totals.update(summary.band_counts)

        def ranked(gaps: dict[str, ConceptGap]) -> list[ConceptGap]:
            order = {concept_id: index for index, concept_id in enumerate(catalogue)}
            return sorted(
                gaps.values(),
                key=lambda gap: (-len(gap.students), order[gap.concept_id]),
            )[:limit]

        return ClassReport(
            class_level=class_level,
            concepts=concepts,
            students=summaries,
            band_totals={band: totals.get(band, 0) for band in BANDS},
            weak_concepts=ranked(weak),
            missing_prerequisites=ranked(missing),
            active_this_week=sum(
                1
                for summary in summaries
                if summary.last_answer_at is not None
                and now - summary.last_answer_at <= ACTIVE_WINDOW_SECONDS
            ),
        )

    def recent_answers(self, learner_id: str, limit: int = 10) -> list[dict]:
        """The learner's latest answers: concept, right or wrong, when."""

        catalogue = self.concept_catalogue()
        interactions = sorted(
            self.assessment.get_interactions(learner_id),
            key=lambda row: row.timestamp,
            reverse=True,
        )[:limit]

        return [
            {
                "concept_id": row.concept_id,
                "concept_name": (
                    catalogue[row.concept_id].name
                    if row.concept_id in catalogue
                    else row.concept_id
                ),
                "correct": bool(row.correct),
                "timestamp": row.timestamp,
            }
            for row in interactions
        ]
