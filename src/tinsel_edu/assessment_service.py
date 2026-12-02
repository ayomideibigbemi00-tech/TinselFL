"""Coordinate learner assessments and mastery updates."""

from collections.abc import Iterable
from contextlib import closing

from .adaptive import (
    adjust_difficulty,
    select_adaptive_question,
)
from .assessment import response_to_interaction
from .data import Interaction
from .grader import grade_response
from .mastery import estimate_mastery
from .progress import build_progress_report
from .questions import Question
from .recommender import recommend_next_concept
from .repositories import (
    ConceptRepository,
    InteractionRepository,
    QuestionRepository,
    ResponseRepository,
)
from .responses import LearnerResponse
from .trends import calculate_performance_trend


class AssessmentService:
    """Coordinate grading, response storage, and learning recommendations."""

    def __init__(
        self,
        questions: QuestionRepository,
        responses: ResponseRepository,
        school_id: str,
        interactions: InteractionRepository,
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

        self.questions = questions
        self.responses = responses
        self.school_id = school_id
        self.interactions = interactions

    def submit_answer(
        self,
        question_id: str,
        response_id: str,
        learner_id: str,
        submitted_answer: str,
        timestamp: int,
    ) -> LearnerResponse:
        """Grade and persist an answer and interaction atomically."""

        question = self.questions.get(question_id)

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
    ) -> dict[str, object]:
        """Recommend a concept that still has unanswered questions."""

        concepts = list(all_concepts)

        answered_question_ids = {
            response.question_id
            for response in self.responses.get_by_learner(learner_id)
        }

        available_concepts = {
            concept_id
            for concept_id in concepts
            if any(
                question.question_id not in answered_question_ids
                for question in self.questions.get_by_concept(concept_id)
            )
        }

        concept_records = ConceptRepository(self.questions.database).get_all()

        return recommend_next_concept(
            interactions=self.get_interactions(learner_id),
            learner_id=learner_id,
            all_concepts=concepts,
            available_concepts=available_concepts,
            concept_records=concept_records,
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

        answered_question_ids = {
            response.question_id
            for response in self.responses.get_by_learner(learner_id)
        }

        questions = self.questions.get_by_concept(concept_id)

        return select_adaptive_question(
            questions=questions,
            answered_question_ids=answered_question_ids,
            target_difficulty=target_difficulty,
            concept_id=concept_id,
        )
