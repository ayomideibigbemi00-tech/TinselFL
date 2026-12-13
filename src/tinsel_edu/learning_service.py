"""Choose a learner's next activity: a lesson, a worked example or a question."""

from collections import Counter

from .assessment_service import AssessmentService
from .class_levels import ClassScope, class_scope
from .content import LESSON, WORKED_EXAMPLE, ContentCompletion, LearningContent
from .learning_paths import (
    ACTIVITY_LESSON,
    ACTIVITY_QUESTION,
    ACTIVITY_REVIEW_EXAMPLE,
    ACTIVITY_WORKED_EXAMPLE,
    EVALUATION_FIRST,
    EVALUATION_QUESTION_COUNT,
    LEARNING_PATHS,
    ConceptState,
    next_step,
)
from .question_templates import QuestionTemplate
from .questions import Question
from .recommender import (
    LOW_MASTERY_THRESHOLD,
    NO_AVAILABLE_QUESTIONS,
    PREREQUISITE_MASTERY_THRESHOLD,
    PREREQUISITES_NOT_MET,
    STRONG_MASTERY_THRESHOLD,
    NoEligibleConceptError,
)
from .repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    LearningContentRepository,
    SubjectRepository,
)

SOURCE_LEARNER_CHOICE = "learner_choice"
SOURCE_RECOMMENDATION = "recommendation"
SOURCE_PREREQUISITE_REVIEW = "prerequisite_review"


class LearningService:
    """Coordinate learning paths over an institution's content and questions.

    Mastery estimation and concept recommendation are unchanged: this service
    decides what to do on a concept, not which concept is valid to recommend.
    Completing content never counts as mastery evidence.
    """

    def __init__(
        self,
        assessment: AssessmentService,
        concepts: ConceptRepository,
        content: LearningContentRepository,
        completions: ContentCompletionRepository,
    ) -> None:
        database_path = assessment.interactions.database.database_path

        for repository in (concepts, content, completions):
            if repository.database.database_path != database_path:
                raise ValueError(
                    "Learning repositories must use the assessment database"
                )

        if assessment.content is None or assessment.completions is None:
            raise ValueError(
                "AssessmentService needs content and completion repositories"
            )

        self.assessment = assessment
        self.concepts = concepts
        self.content = content
        self.completions = completions

    def complete_content(
        self,
        learner_id: str,
        content_id: str,
        completion_id: str,
        timestamp: int,
    ) -> ContentCompletion:
        """Record that a learner finished a lesson or worked example."""

        self.content.get(content_id)

        completion = ContentCompletion(
            completion_id=completion_id,
            learner_id=learner_id,
            content_id=content_id,
            timestamp=timestamp,
        )
        self.completions.add(completion)

        return completion

    def class_scope(self, learner_id: str, class_level: str) -> ClassScope | None:
        """The learner's recommendation scope for their class (see class_levels).

        None when no class is chosen or the class has no concepts here.
        """

        if not class_level:
            return None

        interactions = self.assessment.get_interactions(learner_id)
        mastery = self.assessment.get_mastery(learner_id)

        return class_scope(
            class_level=class_level,
            concepts=self.concepts.get_all(),
            subject_levels={
                subject.subject_id: subject.class_level
                for subject in SubjectRepository(self.concepts.database).get_all()
            },
            mastery={
                concept_id: value
                for (owner, concept_id), value in mastery.items()
                if owner == learner_id
            },
            attempts=Counter(
                row.concept_id for row in interactions if row.learner_id == learner_id
            ),
        )

    def subject_concepts(self, field_id: str) -> set[str]:
        """Concepts in every class's subjects of one field (e.g. mathematics).

        Learners call a field a subject: "Mathematics" spans JSS1 to SS3
        Mathematics. Raises KeyError for a field with no subjects here.
        """

        subject_ids = {
            subject.subject_id
            for subject in SubjectRepository(self.concepts.database).get_all()
            if subject.field_id == field_id
        }

        if not subject_ids:
            raise KeyError(f"Unknown subject: {field_id}")

        return {
            concept.concept_id
            for concept in self.concepts.get_all()
            if concept.subject_id in subject_ids
        }

    def recommend(
        self,
        learner_id: str,
        class_level: str = "",
        field_id: str = "",
    ) -> dict[str, object]:
        """Recommend the next concept, starting at the learner's class.

        Without a class (or when the class has no concepts here) the whole
        curriculum is used, exactly as ``AssessmentService.recommend_next``.
        If the learner has answered every question in their class's scope, the
        whole curriculum is used, still presuming earlier classes.

        ``field_id`` limits recommendations to the subject the learner chose
        to study (see ``subject_concepts``); "" means every subject.
        """

        all_ids = [concept.concept_id for concept in self.concepts.get_all()]

        if field_id:
            chosen = self.subject_concepts(field_id)
            all_ids = [concept_id for concept_id in all_ids if concept_id in chosen]

        scope = self.class_scope(learner_id, class_level)

        if scope is None:
            return self.assessment.recommend_next(learner_id, all_ids)

        allowed = set(all_ids)
        pool = [concept_id for concept_id in scope.pool if concept_id in allowed]

        try:
            if not pool:
                # The chosen subject has nothing in this class.
                raise NoEligibleConceptError(NO_AVAILABLE_QUESTIONS)

            recommendation = self.assessment.recommend_next(
                learner_id,
                pool,
                presumed_mastered=scope.presumed,
            )

        except NoEligibleConceptError as exc:
            if exc.reason != NO_AVAILABLE_QUESTIONS:
                raise

            recommendation = self.assessment.recommend_next(
                learner_id,
                all_ids,
                presumed_mastered=scope.presumed,
            )

        if (
            recommendation["recommended_concept"] in scope.exposed
            and recommendation["attempts"] == 0
        ):
            recommendation["reason"] = (
                "A concept you are finding hard builds on this one from an "
                "earlier class. Check this foundation first."
            )

        return recommendation

    def prerequisite_warning(
        self,
        learner_id: str,
        concept_id: str,
        presumed: frozenset[str] = frozenset(),
    ) -> list[dict[str, object]]:
        """List direct prerequisites the learner has not yet mastered.

        Prerequisites in ``presumed`` (earlier classes) are left out while the
        learner has never attempted them.
        """

        concept = self.concepts.get(concept_id)
        mastery = self.assessment.get_mastery(learner_id)
        warnings = []

        for prerequisite_id in concept.prerequisites:
            value = mastery.get((learner_id, prerequisite_id))

            if value is None and prerequisite_id in presumed:
                continue

            if value is None or value < PREREQUISITE_MASTERY_THRESHOLD:
                warnings.append(
                    {
                        "prerequisite_id": prerequisite_id,
                        "name": self.concepts.get(prerequisite_id).name,
                        "mastery": value,
                    }
                )

        return warnings

    def next_activity(
        self,
        learner_id: str,
        path: str,
        concept_id: str | None = None,
        class_level: str = "",
        field_id: str = "",
    ) -> dict[str, object]:
        """Return the learner's next activity on a learning path.

        With ``concept_id``, the learner's own choice is used, with a warning
        listing unmastered prerequisites. Without it, the recommender chooses,
        starting at the learner's ``class_level`` when one is given.
        If the recommender is blocked by unmet prerequisites, the learner is
        sent to the first blocking prerequisite instead of a dead end.
        """

        if path not in LEARNING_PATHS:
            raise ValueError(f"Unknown learning path: {path}")

        warning: list[dict[str, object]] = []
        scope = self.class_scope(learner_id, class_level)
        presumed = scope.presumed if scope is not None else frozenset()

        if concept_id is not None:
            warning = self.prerequisite_warning(learner_id, concept_id, presumed)
            source = SOURCE_LEARNER_CHOICE

        else:
            concept_id, source = self._choose_concept(
                learner_id,
                class_level,
                presumed,
                field_id,
            )

        concept = self.concepts.get(concept_id)
        activity_type, item, question, evaluation = self._select(
            learner_id, path, concept_id
        )

        return {
            "learner_id": learner_id,
            "path": path,
            "concept_id": concept_id,
            "concept_name": concept.name,
            "source": source,
            "activity_type": activity_type,
            "content": item,
            "question": question,
            "prerequisite_warning": warning,
            "evaluation": evaluation if path == EVALUATION_FIRST else None,
        }

    def _choose_concept(
        self,
        learner_id: str,
        class_level: str,
        presumed: frozenset[str],
        field_id: str = "",
    ) -> tuple[str, str]:
        try:
            recommendation = self.recommend(learner_id, class_level, field_id)

        except NoEligibleConceptError as exc:
            if exc.reason != PREREQUISITES_NOT_MET or not exc.blockers:
                raise

            blocker_ids = sorted(
                blocker.prerequisite_id
                for blockers in exc.blockers.values()
                for blocker in blockers
            )

            return (
                self._foundation(learner_id, blocker_ids[0], presumed),
                SOURCE_PREREQUISITE_REVIEW,
            )

        return str(recommendation["recommended_concept"]), SOURCE_RECOMMENDATION

    def _foundation(
        self,
        learner_id: str,
        concept_id: str,
        presumed: frozenset[str] = frozenset(),
    ) -> str:
        """Follow unmastered prerequisites down to the first concept to fix."""

        visited = {concept_id}

        while True:
            unmet = self.prerequisite_warning(learner_id, concept_id, presumed)
            next_ids = [
                item["prerequisite_id"]
                for item in unmet
                if item["prerequisite_id"] not in visited
            ]

            if not next_ids:
                return concept_id

            concept_id = str(next_ids[0])
            visited.add(concept_id)

    def _select(
        self,
        learner_id: str,
        path: str,
        concept_id: str,
    ) -> tuple[str, LearningContent | None, object, dict[str, object]]:
        items = self.content.get_by_concept(concept_id)
        lessons = [item for item in items if item.kind == LESSON]
        examples = [item for item in items if item.kind == WORKED_EXAMPLE]

        completed_at: dict[str, int] = {}

        for completion in self.completions.get_by_learner(learner_id):
            completed_at.setdefault(completion.content_id, completion.timestamp)

        lessons_left = [item for item in lessons if item.content_id not in completed_at]
        examples_left = [
            item for item in examples if item.content_id not in completed_at
        ]

        # The concept's fixed questions, plus the template questions this
        # learner has answered on it (for the evaluation results).
        concept_questions = self.assessment.questions.get_by_concept(concept_id) + [
            question
            for question in self.assessment.answered_template_questions(
                self.assessment.responses.get_by_learner(learner_id)
            )
            if question.concept_id == concept_id
        ]
        templates = (
            self.assessment.templates.get_by_concept(concept_id)
            if self.assessment.templates is not None
            else []
        )
        evaluation = self._evaluation(learner_id, concept_questions, len(templates))

        if path == EVALUATION_FIRST and evaluation["answered"] < evaluation["total"]:
            question = self._evaluation_question(
                learner_id, concept_id, concept_questions, templates, evaluation
            )
        else:
            question = self.assessment.get_next_question(
                learner_id=learner_id,
                concept_id=concept_id,
                starting_difficulty=self._starting_difficulty(learner_id, concept_id),
            )

        activity = next_step(
            path,
            ConceptState(
                lessons_remaining=len(lessons_left),
                examples_remaining=len(examples_left),
                examples_total=len(examples),
                question_available=question is not None,
                evaluation_answered=evaluation["answered"],
                evaluation_missed=evaluation["answered"] > evaluation["correct"],
            ),
        )

        if activity == ACTIVITY_QUESTION:
            return activity, None, question, evaluation

        if activity == ACTIVITY_LESSON:
            return activity, lessons_left[0], None, evaluation

        if activity == ACTIVITY_WORKED_EXAMPLE:
            return activity, examples_left[0], None, evaluation

        if activity == ACTIVITY_REVIEW_EXAMPLE:
            return (
                activity,
                self._least_recent_example(learner_id, examples),
                None,
                evaluation,
            )

        return activity, None, None, evaluation

    def _evaluation(
        self,
        learner_id: str,
        questions: list[Question],
        template_count: int = 0,
    ) -> dict[str, object]:
        """The learner's evaluation on a concept: their first answers to it.

        Only answers given in the evaluation count, so practice on the
        lessons-first path never fills it: a learner who practised and then
        chooses "Evaluation first" starts at question 1. Answers stored before
        this was recorded (``in_evaluation`` None) still count, so earlier
        evaluations keep their results.

        ``questions`` holds the concept's questions, including those made from
        its templates for learners. ``total`` is the evaluation's length,
        shorter when the concept has fewer fixed questions and templates;
        ``answered`` and ``correct`` count those first answers, and ``items``
        lists them in order (question, difficulty and whether it was right,
        never the correct answer) for the results screen.
        """

        by_id = {question.question_id: question for question in questions}
        slots = template_count + sum(
            1 for question in questions if not question.template_id
        )
        first = sorted(
            (
                response
                for response in self.assessment.responses.get_by_learner(learner_id)
                if response.question_id in by_id and response.in_evaluation is not False
            ),
            key=lambda response: (response.timestamp, response.response_id),
        )[:EVALUATION_QUESTION_COUNT]

        return {
            "total": min(EVALUATION_QUESTION_COUNT, slots),
            "answered": len(first),
            "correct": sum(1 for response in first if response.is_correct),
            "items": [
                {
                    "question_id": response.question_id,
                    "prompt": by_id[response.question_id].prompt,
                    "difficulty": by_id[response.question_id].difficulty,
                    "is_correct": response.is_correct,
                }
                for response in first
            ],
        }

    def _evaluation_question(
        self,
        learner_id: str,
        concept_id: str,
        questions: list[Question],
        templates: list[QuestionTemplate],
        evaluation: dict[str, object],
    ) -> Question | None:
        """The next evaluation question: a ladder from easiest to hardest.

        The concept's fixed questions and templates are ranked by difficulty
        and the evaluation's questions are spread evenly along that ranking,
        so question 1 is the easiest and the last is the hardest. If the rung
        at a step is closed (already answered), the nearest open one is used,
        preferring the harder one.

        Each step covers the stretch of the ladder around its target. A
        template in that stretch is used before a fixed question, because it
        gives this learner their own numbers.
        """

        ladder = sorted(
            [
                *(
                    (question.difficulty, question.question_id, question.question_id)
                    for question in questions
                    if not question.template_id
                ),
                *(
                    (template.difficulty, template.template_id, template.template_id)
                    for template in templates
                ),
            ]
        )
        closed = self.assessment.closed_question_ids(learner_id)
        template_ids = {template.template_id for template in templates}
        open_steps = [
            (rank, key) for rank, (_, _, key) in enumerate(ladder) if key not in closed
        ]

        if not open_steps:
            return None

        step = int(evaluation["answered"])
        last = int(evaluation["total"]) - 1
        target = round(step * (len(ladder) - 1) / last) if last > 0 else 0

        def step_of(rank: int) -> int:
            """The evaluation step whose stretch of the ladder holds a rank.

            Every rank belongs to exactly one step, so no template falls in
            the gap between two steps' targets and goes unused.
            """

            return round(rank * last / (len(ladder) - 1)) if len(ladder) > 1 else 0

        def nearest(steps: list[tuple[int, str]]) -> tuple[int, str]:
            return min(steps, key=lambda item: (abs(item[0] - target), -item[0]))

        if template_ids:
            near_templates = [
                item
                for item in open_steps
                if item[1] in template_ids and step_of(item[0]) == step
            ]
            current = {
                question.template_id: question
                for question in self.assessment.open_questions(
                    learner_id, concept_id, closed
                )
                if question.template_id
            }
            # A broken template gives no question; never choose it.
            near_templates = [item for item in near_templates if item[1] in current]
            open_steps = [
                item
                for item in open_steps
                if item[1] not in template_ids or item[1] in current
            ]

            if not open_steps:
                return None

            if near_templates:
                return current[nearest(near_templates)[1]]

            choice = nearest(open_steps)[1]

            if choice in current:
                return current[choice]
        else:
            choice = nearest(open_steps)[1]

        return next(
            question for question in questions if question.question_id == choice
        )

    def _least_recent_example(
        self,
        learner_id: str,
        examples: list[LearningContent],
    ) -> LearningContent:
        latest: dict[str, int] = {}

        for completion in self.completions.get_by_learner(learner_id):
            latest[completion.content_id] = completion.timestamp

        return min(
            examples,
            key=lambda item: (latest.get(item.content_id, -1), item.position),
        )

    def _starting_difficulty(self, learner_id: str, concept_id: str) -> float:
        mastery = self.assessment.get_mastery(learner_id).get((learner_id, concept_id))

        if mastery is None or mastery < LOW_MASTERY_THRESHOLD:
            return 0.30

        if mastery < STRONG_MASTERY_THRESHOLD:
            return 0.50

        return 0.70
