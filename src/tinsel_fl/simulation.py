"""Simulated schools whose learners answer real curriculum questions.

Every simulated learner has a hidden true ability on every concept, and every
question has a hidden true difficulty. Because the truth is known, any way of
estimating difficulty or mastery can be scored exactly.

Learners move through the curriculum with the real engine: the recommender
(``recommend_next_concept``) chooses the concept, ``adjust_difficulty`` the
target difficulty and ``select_adaptive_question`` the question, all using
the *authored* difficulty, as the live system does. Whether a learner gets a
question right is drawn from the Rasch model in ``calibration`` with the
hidden true values.

Assumptions (invented, and the results depend on them):

* authors' difficulties are off by a normal error with sd
  ``authoring_error_sd`` logits, and ``mislabelled_share`` of questions are
  off by a further ``mislabel_shift`` logits in a random direction;
* a learner's ability on a concept is school mean + learner offset + concept
  offset, and rises by ``learning_gain`` logits with every answer on it;
* every answer follows the Rasch model (no guessing, no slips beyond it);
* only fixed questions are used, not question templates.

Nothing here touches a real database.
"""

import random
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace

from tinsel_edu.adaptive import adjust_difficulty, select_adaptive_question
from tinsel_edu.concepts import Concept
from tinsel_edu.data import Interaction
from tinsel_edu.mastery import estimate_mastery
from tinsel_edu.questions import Question
from tinsel_edu.recommender import NoEligibleConceptError, recommend_next_concept

from .calibration import difficulty_to_logit, logit_to_difficulty, probability_correct

# True mastery counts as "mastered" from this probability of answering a
# median (d = 0.5) question right, matching the recommender's 0.70 threshold.
MASTERY_PROBABILITY = 0.70


@dataclass(frozen=True, slots=True)
class SchoolSpec:
    """One simulated school: its size and how strong its learners are."""

    school_id: str
    learners: int
    mean_ability: float

    def __post_init__(self) -> None:
        if not self.school_id.strip():
            raise ValueError("school_id cannot be empty")

        if self.learners < 1:
            raise ValueError("A school needs at least one learner")


# Eight schools of very different sizes and strengths, so the data is uneven
# the way real schools are.
DEFAULT_SCHOOLS: tuple[SchoolSpec, ...] = (
    SchoolSpec("school-a", 25, -0.6),
    SchoolSpec("school-b", 40, 0.4),
    SchoolSpec("school-c", 60, -0.2),
    SchoolSpec("school-d", 90, 0.6),
    SchoolSpec("school-e", 150, 0.0),
    SchoolSpec("school-f", 250, -0.4),
    SchoolSpec("school-g", 400, 0.2),
    SchoolSpec("school-h", 600, 0.3),
)


@dataclass(frozen=True)
class SimulationConfig:
    """Settings for one simulated world. The defaults are the experiment's."""

    schools: tuple[SchoolSpec, ...] = DEFAULT_SCHOOLS
    answers_per_learner: int = 40
    authoring_error_sd: float = 0.6
    mislabelled_share: float = 0.10
    mislabel_shift: float = 2.0
    learner_sd: float = 1.0
    concept_sd: float = 0.5
    learning_gain: float = 0.03
    seed: int = 2026

    def __post_init__(self) -> None:
        if not self.schools:
            raise ValueError("At least one school is needed")

        ids = [school.school_id for school in self.schools]

        if len(ids) != len(set(ids)):
            raise ValueError("School IDs must be unique")

        if self.answers_per_learner < 1:
            raise ValueError("answers_per_learner must be at least 1")

        if not 0.0 <= self.mislabelled_share <= 1.0:
            raise ValueError("mislabelled_share must be between 0 and 1")

        for name in ("authoring_error_sd", "learner_sd", "concept_sd"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} cannot be negative")


@dataclass(frozen=True)
class SimulatedSchool:
    """One school's answers and its learners' hidden final mastery."""

    spec: SchoolSpec
    interactions: tuple[Interaction, ...]
    # Hidden truth: (learner_id, concept_id) -> probability of answering a
    # median question right, after all the learner's practice.
    true_mastery: dict[tuple[str, str], float] = field(repr=False)


@dataclass(frozen=True)
class SimulatedWorld:
    """All simulated schools plus the hidden true question difficulties."""

    concepts: tuple[Concept, ...]
    questions: tuple[Question, ...]
    # Hidden truth on the logit scale; see ``true_difficulty``.
    true_logits: dict[str, float] = field(repr=False)
    schools: tuple[SimulatedSchool, ...]
    seed: int = 0

    @property
    def authored_difficulty(self) -> dict[str, float]:
        """The difficulty every question was given by its author."""

        return {
            question.question_id: question.difficulty for question in self.questions
        }

    @property
    def true_difficulty(self) -> dict[str, float]:
        """Hidden true difficulty on the 0 to 1 scale (clamped)."""

        return {
            question_id: logit_to_difficulty(logit)
            for question_id, logit in self.true_logits.items()
        }


def mastery_from_ability(ability: float) -> float:
    """Probability of answering a median (d = 0.5) question right."""

    return probability_correct(ability, 0.0)


def simulate(
    concepts: Iterable[Concept],
    questions: Iterable[Question],
    config: SimulationConfig | None = None,
) -> SimulatedWorld:
    """Build hidden truths and run every school's learners through the engine."""

    config = config or SimulationConfig()
    concept_list = tuple(concepts)
    question_list = tuple(
        sorted(
            (question for question in questions if not question.template_id),
            key=lambda question: question.question_id,
        )
    )

    if not concept_list or not question_list:
        raise ValueError("A curriculum with concepts and questions is needed")

    rng = random.Random(config.seed)
    true_logits = _true_logits(question_list, config, rng)

    schools = tuple(
        _simulate_school(spec, concept_list, question_list, true_logits, config, rng)
        for spec in config.schools
    )

    return SimulatedWorld(
        concepts=concept_list,
        questions=question_list,
        true_logits=true_logits,
        schools=schools,
        seed=config.seed,
    )


def _true_logits(
    questions: Sequence[Question],
    config: SimulationConfig,
    rng: random.Random,
) -> dict[str, float]:
    truth: dict[str, float] = {}

    for question in questions:
        logit = difficulty_to_logit(question.difficulty)
        logit += rng.gauss(0.0, config.authoring_error_sd)

        if rng.random() < config.mislabelled_share:
            logit += config.mislabel_shift * rng.choice((-1.0, 1.0))

        # Keep the truth inside the range the 0 to 1 scale can express.
        truth[question.question_id] = max(-2.0, min(2.0, logit))

    return truth


def _simulate_school(
    spec: SchoolSpec,
    concepts: Sequence[Concept],
    questions: Sequence[Question],
    true_logits: dict[str, float],
    config: SimulationConfig,
    rng: random.Random,
) -> SimulatedSchool:
    by_concept: dict[str, list[Question]] = defaultdict(list)

    for question in questions:
        by_concept[question.concept_id].append(question)

    concept_ids = [concept.concept_id for concept in concepts]
    interactions: list[Interaction] = []
    true_mastery: dict[tuple[str, str], float] = {}
    timestamp = 0

    for number in range(1, spec.learners + 1):
        learner_id = f"{spec.school_id}-learner-{number:04d}"
        learner_offset = rng.gauss(0.0, config.learner_sd)
        ability = {
            concept_id: spec.mean_ability
            + learner_offset
            + rng.gauss(0.0, config.concept_sd)
            for concept_id in concept_ids
        }

        history: list[Interaction] = []
        answered: set[str] = set()
        open_counts = {
            concept_id: len(by_concept[concept_id]) for concept_id in concept_ids
        }

        for _ in range(config.answers_per_learner):
            available = [
                concept_id for concept_id in concept_ids if open_counts[concept_id]
            ]

            if not available:
                break

            try:
                recommendation = recommend_next_concept(
                    interactions=history,
                    learner_id=learner_id,
                    all_concepts=concept_ids,
                    available_concepts=available,
                    concept_records=concepts,
                )
            except NoEligibleConceptError:
                break

            concept_id = str(recommendation["recommended_concept"])
            target = adjust_difficulty(
                interactions=history,
                learner_id=learner_id,
                concept_id=concept_id,
                starting_difficulty=float(recommendation["recommended_difficulty"]),
            )
            question = select_adaptive_question(
                by_concept[concept_id], answered, target, concept_id
            )

            if question is None:  # pragma: no cover - open_counts prevents it
                break

            chance = probability_correct(
                ability[concept_id], true_logits[question.question_id]
            )
            timestamp += 1
            row = Interaction(
                learner_id=learner_id,
                school_id=spec.school_id,
                concept_id=concept_id,
                question_id=question.question_id,
                difficulty=question.difficulty,
                correct=rng.random() < chance,
                timestamp=timestamp,
            )
            history.append(row)
            answered.add(question.question_id)
            open_counts[concept_id] -= 1
            ability[concept_id] += config.learning_gain

        interactions.extend(history)

        for concept_id in {row.concept_id for row in history}:
            true_mastery[(learner_id, concept_id)] = mastery_from_ability(
                ability[concept_id]
            )

    return SimulatedSchool(
        spec=spec,
        interactions=tuple(interactions),
        true_mastery=true_mastery,
    )


# Productive learning zone: neither trivially easy (> 0.85) nor frustrating (< 0.35).
IN_ZONE_LOW = 0.35
IN_ZONE_HIGH = 0.85


@dataclass(frozen=True, slots=True)
class DownstreamMetrics:
    """Impact of a difficulty map on a fresh cohort's adaptive question picking."""

    picking_error: float
    in_zone_rate: float
    mastery_error: float
    mastered_agreement: float


def simulate_downstream(
    world: SimulatedWorld,
    spec: SchoolSpec,
    difficulties: Mapping[str, float],
    config: SimulationConfig | None = None,
    seed: int = 0,
) -> DownstreamMetrics:
    """Re-run a paired cohort of learners using ``difficulties`` in the engine.

    Every approach evaluated with the same ``(spec, seed)`` faces identical
    learner initial abilities, isolating the effect of the calibrated ``d``
    values on adaptive question picking and mastery estimation.
    """

    config = config or SimulationConfig()
    relabelled_questions = tuple(
        replace(question, difficulty=difficulties[question.question_id])
        for question in world.questions
    )
    by_concept: dict[str, list[Question]] = defaultdict(list)

    for question in relabelled_questions:
        by_concept[question.concept_id].append(question)

    concept_ids = [concept.concept_id for concept in world.concepts]
    true_diff = world.true_difficulty
    rng = random.Random(seed)

    interactions: list[Interaction] = []
    true_mastery: dict[tuple[str, str], float] = {}
    picking_errors: list[float] = []
    in_zone_hits = 0
    timestamp = 0

    for number in range(1, spec.learners + 1):
        learner_id = f"{spec.school_id}-eval-{number:04d}"
        learner_offset = rng.gauss(0.0, config.learner_sd)
        ability = {
            concept_id: spec.mean_ability
            + learner_offset
            + rng.gauss(0.0, config.concept_sd)
            for concept_id in concept_ids
        }
        # Draw independent response noise per learner so ability draws stay paired
        # even when different approaches pick different numbers of steps.
        response_rng = random.Random(rng.randrange(1 << 30))

        history: list[Interaction] = []
        answered: set[str] = set()
        open_counts = {
            concept_id: len(by_concept[concept_id]) for concept_id in concept_ids
        }

        for _ in range(config.answers_per_learner):
            available = [
                concept_id for concept_id in concept_ids if open_counts[concept_id]
            ]

            if not available:
                break

            try:
                recommendation = recommend_next_concept(
                    interactions=history,
                    learner_id=learner_id,
                    all_concepts=concept_ids,
                    available_concepts=available,
                    concept_records=world.concepts,
                )
            except NoEligibleConceptError:
                break

            concept_id = str(recommendation["recommended_concept"])
            target = adjust_difficulty(
                interactions=history,
                learner_id=learner_id,
                concept_id=concept_id,
                starting_difficulty=float(recommendation["recommended_difficulty"]),
            )
            question = select_adaptive_question(
                by_concept[concept_id], answered, target, concept_id
            )

            if question is None:  # pragma: no cover - open_counts prevents it
                break

            chance = probability_correct(
                ability[concept_id], world.true_logits[question.question_id]
            )
            picking_errors.append(abs(target - true_diff[question.question_id]))
            if IN_ZONE_LOW <= chance <= IN_ZONE_HIGH:
                in_zone_hits += 1

            timestamp += 1
            row = Interaction(
                learner_id=learner_id,
                school_id=spec.school_id,
                concept_id=concept_id,
                question_id=question.question_id,
                difficulty=question.difficulty,
                correct=response_rng.random() < chance,
                timestamp=timestamp,
            )
            history.append(row)
            answered.add(question.question_id)
            open_counts[concept_id] -= 1
            ability[concept_id] += config.learning_gain

        interactions.extend(history)

        for concept_id in {row.concept_id for row in history}:
            true_mastery[(learner_id, concept_id)] = mastery_from_ability(
                ability[concept_id]
            )

    estimates = estimate_mastery(interactions)
    gaps: list[float] = []
    agreements = 0

    for key, truth in true_mastery.items():
        estimate = estimates[key]
        gaps.append(abs(estimate - truth))
        if (estimate >= MASTERY_PROBABILITY) == (truth >= MASTERY_PROBABILITY):
            agreements += 1

    total_picked = len(picking_errors)
    return DownstreamMetrics(
        picking_error=(sum(picking_errors) / total_picked) if total_picked else 0.0,
        in_zone_rate=(in_zone_hits / total_picked) if total_picked else 0.0,
        mastery_error=(sum(gaps) / len(gaps)) if gaps else 0.0,
        mastered_agreement=(agreements / len(gaps)) if gaps else 0.0,
    )
