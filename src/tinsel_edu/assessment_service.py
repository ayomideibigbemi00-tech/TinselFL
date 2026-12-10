"""Coordinate learner assessments and mastery updates."""

from collections.abc import Iterable
from contextlib import closing

from .adaptive import (
    adjust_difficulty,
    select_adaptive_question,
)
from .assessment import response_to_interaction
from .content import WORKED_EXAMPLE
from .data import Interaction
from .grader import grade_response
from .mastery import estimate_mastery
from .progress import build_progress_report
from .questions import Question
from .recommender import recommend_next_concept
from .repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
)
from .responses import LearnerResponse
from .trends import calculate_performance_trend


class QuestionAlreadyAnsweredError(ValueError):
    """Raised when a learner answers a question that is not open to them."""

    def __init__(self, question_id: str) -> None:
        self.question_id = question_id
        super().__init__(
            f"Question {question_id} has already been answered. Complete the "
            "concept's worked examples to answer it again."
        )


class AssessmentService:
    """Coordinate grading, response storage, and learning recommendations."""

    def __init__(
        self,
        questions: QuestionRepository,
        responses: ResponseRepository,
        school_id: str,
        interactions: InteractionRepository,
        content: LearningContentRepository | None = None,
        completions: ContentCompletionRepository | None = None,
    ) -> None:
        if not isinstance(school_id, str):
            raise TypeError("school_id must be a string")

        if not school_id.strip():
            raise ValueError("school_id cannot be empty")

        if responses.database.database_path != interactions.database.database_path:
            raise ValueError(
                "Response and interaction repositories must use the same database"
            )

        if questions.database.database_path != interactions.database.database_path:
            raise ValueError(
                "Question repository must use the same database as the "
                "response and interaction repositories"
            )

        # Interactions are stored without a school column; their school is
        # taken from the database they live in. A mismatched school_id would
        # therefore be silently relabelled when the interaction is read back.
        institution_id = interactions.database.institution_id

        if school_id != institution_id:
            raise ValueError(
                f"school_id {school_id!r} does not match the database "
                f"institution {institution_id!r}"
            )

        for repository in (content, completions):
            if (
                repository is not None
                and repository.database.database_path
                != interactions.database.database_path
            ):
                raise ValueError(
                    "Content repositories must use the same database as the "
                    "response and interaction repositories"
                )

        self.questions = questions
        self.responses = responses
        self.school_id = school_id
        self.interactions = interactions
        self.content = content
        self.completions = completions

    def closed_question_ids(self, learner_id: str) -> set[str]:
        """Return the questions this learner cannot answer right now.

        A question is closed once answered. It reopens when the learner has
        completed every worked example of the question's concept at or after
        their latest answer to it. Without content repositories, answered
        questions stay closed.
        """

        last_answered: dict[str, int] = {}

        for response in self.responses.get_by_learner(learner_id):
            previous = last_answered.get(response.question_id)

            if previous is None or response.timestamp > previous:
                last_answered[response.question_id] = response.timestamp

        if not last_answered or self.content is None or self.completions is None:
            return set(last_answered)

        latest_completion: dict[str, int] = {}

        for completion in self.completions.get_by_learner(learner_id):
            previous = latest_completion.get(completion.content_id)

            if previous is None or completion.timestamp > previous:
                latest_completion[completion.content_id] = completion.timestamp

        closed: set[str] = set()
        # Two queries for the whole curriculum instead of two per answered
        # question: this runs on every recommendation and question request.
        concept_of = self.questions.concept_ids_by_question()
        examples_by_concept = self.content.content_ids_by_concept(WORKED_EXAMPLE)

        for question_id, answered_at in last_answered.items():
            if question_id not in concept_of:
                raise KeyError(f"Unknown question: {question_id}")

            examples = examples_by_concept.get(concept_of[question_id], [])
            reopened = bool(examples) and all(
                latest_completion.get(content_id, -1) >= answered_at
                for content_id in examples
            )

            if not reopened:
                closed.add(question_id)

        return closed

    def submit_answer(
        self,
        question_id: str,
        response_id: str,
        learner_id: str,
        submitted_answer: str,
        timestamp: int,
        require_open: bool = False,
    ) -> LearnerResponse:
        """Grade and persist an answer and interaction atomically.

        Deliberate retakes are allowed by default and every attempt is kept.
        With ``require_open=True`` (the learner-facing API), a question the
        learner has answered is rejected until it reopens; see
        ``closed_question_ids``.
        """

        question = self.questions.get(question_id)

        if require_open and question_id in self.closed_question_ids(learner_id):
            raise QuestionAlreadyAnsweredError(question_id)

        response = grade_response(
            question=question,
            response_id=response_id,
            learner_id=learner_id,
            submitted_answer=submitted_answer,
            timestamp=timestamp,
        )

        interaction = response_to_interaction(
            response=response,
            question=question,
            school_id=self.school_id,
        )

        with (
            closing(self.responses.database.connect()) as connection,
            connection,
        ):
            self.responses.add(
                response,
                connection=connection,
            )

            self.interactions.add(
                interaction,
                connection=connection,
            )

        return response

    def get_interactions(
        self,
        learner_id: str | None = None,
    ) -> list[Interaction]:
        """Retrieve all interactions or those belonging to one learner."""

        if learner_id is None:
            return self.interactions.get_all()

        return self.interactions.get_by_learner(learner_id)

    def get_mastery(
        self,
        learner_id: str,
    ) -> dict[tuple[str, str], float]:
        """Calculate a learner's current concept mastery."""

        return estimate_mastery(self.get_interactions(learner_id))

    def get_progress(
        self,
        learner_id: str,
    ) -> dict[str, object]:
        """Return a learner's overall progress report."""

        return build_progress_report(
            learner_id=learner_id,
            responses=self.responses.get_by_learner(learner_id),
            interactions=self.get_interactions(learner_id),
        )

    def get_performance_trend(
        self,
        learner_id: str,
    ) -> dict[str, object]:
        """Return a learner's recent performance trend."""

        return calculate_performance_trend(
            learner_id=learner_id,
            responses=self.responses.get_by_learner(learner_id),
        )

    def recommend_next(
        self,
        learner_id: str,
        all_concepts: Iterable[str],
        presumed_mastered: Iterable[str] | None = None,
    ) -> dict[str, object]:
        """Recommend a concept that still has questions open to the learner.

        ``presumed_mastered`` is passed to the recommender unchanged; see
        ``recommend_next_concept``.
        """

        concepts = list(all_concepts)

        answered_question_ids = self.closed_question_ids(learner_id)

        # One query for every question's concept, not one query per concept.
        open_concepts = {
            concept_id
            for question_id, concept_id in (
                self.questions.concept_ids_by_question().items()
            )
            if question_id not in answered_question_ids
        }
        available_concepts = {
            concept_id for concept_id in concepts if concept_id in open_concepts
        }

        concept_records = ConceptRepository(self.questions.database).get_all()

        return recommend_next_concept(
            interactions=self.get_interactions(learner_id),
            learner_id=learner_id,
            all_concepts=concepts,
            available_concepts=available_concepts,
            concept_records=concept_records,
            presumed_mastered=presumed_mastered,
        )

    def get_next_question(
        self,
        learner_id: str,
        concept_id: str,
        starting_difficulty: float,
    ) -> Question | None:
        """Select an unanswered question using adaptive difficulty."""

        interactions = self.get_interactions(learner_id)

        target_difficulty = adjust_difficulty(
            interactions=interactions,
            learner_id=learner_id,
            concept_id=concept_id,
            starting_difficulty=starting_difficulty,
        )

        answered_question_ids = self.closed_question_ids(learner_id)

        questions = self.questions.get_by_concept(concept_id)

        return select_adaptive_question(
            questions=questions,
            answered_question_ids=answered_question_ids,
            target_difficulty=target_difficulty,
            concept_id=concept_id,
        )
