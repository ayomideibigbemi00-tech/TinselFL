"""Coordinate learner assessments and mastery updates."""

import dataclasses
import hashlib
import logging
import sqlite3
from collections.abc import Iterable
from contextlib import closing

from .adaptive import adjust_difficulty
from .assessment import response_to_interaction
from .content import WORKED_EXAMPLE
from .data import Interaction
from .grader import grade_response
from .mastery import estimate_mastery
from .mastery_history import MasteryPoint, build_mastery_history
from .progress import build_progress_report
from .question_templates import (
    QuestionTemplate,
    TemplateError,
    parse_instance_id,
    question_key,
)
from .questions import Question
from .recommender import recommend_next_concept
from .repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    QuestionTemplateRepository,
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


class StaleQuestionError(QuestionAlreadyAnsweredError):
    """Raised for a template question that is no longer the learner's current
    one (for example, it was answered in another tab, or the template changed).
    """

    def __init__(self, question_id: str) -> None:
        self.question_id = question_id
        ValueError.__init__(
            self,
            f"Question {question_id} is no longer open. Reload the page to get "
            "your next question.",
        )


logger = logging.getLogger(__name__)

# How many different seeds are tried for a template question the learner has
# not seen before (by its wording) before one they have seen is allowed.
_FRESH_TRIES = 25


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
        templates: QuestionTemplateRepository | None = None,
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

        for repository in (content, completions, templates):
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
        self.templates = templates

    def closed_question_ids(self, learner_id: str) -> set[str]:
        """Return the questions (and templates) this learner cannot answer now.

        A question is closed once answered. It reopens when the learner has
        completed every worked example of the question's concept at or after
        their latest answer to it. Without content repositories, answered
        questions stay closed.

        A question template follows the same rule as one question: once the
        learner answers a question made from it, the template ID is closed,
        and when it reopens they get new numbers, not the same question.
        """

        responses = self.responses.get_by_learner(learner_id)

        if not responses:
            return set()

        return self._closed(learner_id, responses, self.questions.slots_by_question())

    def _closed(
        self,
        learner_id: str,
        responses: list[LearnerResponse],
        slots: dict[str, tuple[str, str]],
    ) -> set[str]:
        last_answered: dict[str, int] = {}
        concept_of: dict[str, str] = {}

        for response in responses:
            if response.question_id not in slots:
                raise KeyError(f"Unknown question: {response.question_id}")

            concept_id, template_id = slots[response.question_id]
            key = template_id or response.question_id
            concept_of[key] = concept_id
            previous = last_answered.get(key)

            if previous is None or response.timestamp > previous:
                last_answered[key] = response.timestamp

        if not last_answered or self.content is None or self.completions is None:
            return set(last_answered)

        latest_completion: dict[str, int] = {}

        for completion in self.completions.get_by_learner(learner_id):
            previous = latest_completion.get(completion.content_id)

            if previous is None or completion.timestamp > previous:
                latest_completion[completion.content_id] = completion.timestamp

        closed: set[str] = set()
        # One query for the whole curriculum instead of one per answered
        # question: this runs on every recommendation and question request.
        examples_by_concept = self.content.content_ids_by_concept(WORKED_EXAMPLE)

        for key, answered_at in last_answered.items():
            examples = examples_by_concept.get(concept_of[key], [])
            reopened = bool(examples) and all(
                latest_completion.get(content_id, -1) >= answered_at
                for content_id in examples
            )

            if not reopened:
                closed.add(key)

        return closed

    # Question templates

    def _template_seed(
        self,
        learner_id: str,
        template_id: str,
        round_number: int,
        attempt: int,
    ) -> int:
        """The seed of a learner's question from a template.

        It depends on the learner, the template and how many questions from
        the template they have answered, so the same question is shown until
        it is answered (a reload does not change it), and then a new one.
        """

        text = f"{learner_id}\x1f{template_id}\x1f{round_number}\x1f{attempt}"
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return int.from_bytes(digest[:4], "big")

    def _current_instance(
        self,
        learner_id: str,
        template: QuestionTemplate,
        answered: list[Question],
    ) -> Question | None:
        """The question this learner gets from ``template`` now.

        ``answered`` lists the questions from this template they have already
        answered; one with the same wording (and options) is avoided where
        possible. None if the template is broken (it is logged and skipped,
        never shown).
        """

        seen = {question_key(question) for question in answered}
        seen_ids = {question.question_id for question in answered}
        first: Question | None = None

        try:
            for attempt in range(_FRESH_TRIES):
                question = template.generate(
                    self._template_seed(
                        learner_id, template.template_id, len(answered), attempt
                    )
                )

                if first is None:
                    first = question

                if (
                    question.question_id not in seen_ids
                    and question_key(question) not in seen
                ):
                    return question

        except TemplateError:
            logger.exception("Question template %s is broken", template.template_id)
            return None

        if first is not None and first.question_id in seen_ids:
            return None

        return first

    def _template_questions(
        self,
        learner_id: str,
        concept_id: str,
        closed: set[str],
        responses: list[LearnerResponse],
    ) -> list[Question]:
        """The learner's current question from each open template of a concept."""

        if self.templates is None:
            return []

        templates = [
            template
            for template in self.templates.get_by_concept(concept_id)
            if template.template_id not in closed
        ]

        if not templates:
            return []

        answered_by_template: dict[str, list[Question]] = {}

        for question in self.answered_template_questions(responses):
            if question.concept_id == concept_id:
                answered_by_template.setdefault(question.template_id, []).append(
                    question
                )

        questions = []

        for template in templates:
            question = self._current_instance(
                learner_id,
                template,
                answered_by_template.get(template.template_id, []),
            )

            if question is not None:
                questions.append(question)

        return questions

    def answered_template_questions(
        self,
        responses: list[LearnerResponse],
    ) -> list[Question]:
        """The template questions among a learner's answered questions."""

        instance_ids = {
            response.question_id
            for response in responses
            if parse_instance_id(response.question_id) is not None
        }

        if not instance_ids:
            return []

        return [
            question
            for question in self.questions.get_many(instance_ids)
            if question.template_id
        ]

    def open_questions(
        self,
        learner_id: str,
        concept_id: str,
        closed: set[str] | None = None,
    ) -> list[Question]:
        """Every question the learner can answer now on a concept.

        That is the concept's open fixed questions and, for each open
        template, the learner's current question from it.
        """

        responses = self.responses.get_by_learner(learner_id)

        if closed is None:
            closed = (
                self._closed(learner_id, responses, self.questions.slots_by_question())
                if responses
                else set()
            )

        fixed = [
            question
            for question in self.questions.get_by_concept(concept_id)
            if question.question_id not in closed
        ]

        return fixed + self._template_questions(
            learner_id, concept_id, closed, responses
        )

    def _resolve_question(
        self,
        question_id: str,
        learner_id: str,
        require_open: bool,
    ) -> Question:
        """Find the question being answered, making a template question from
        its template when it has not been stored yet."""

        instance = parse_instance_id(question_id)

        if instance is None or self.templates is None:
            question = self.questions.get(question_id)

            if require_open and question_id in self.closed_question_ids(learner_id):
                raise QuestionAlreadyAnsweredError(question_id)

            return question

        template = self.templates.get(instance.template_id)

        if require_open:
            if template.template_id in self.closed_question_ids(learner_id):
                raise QuestionAlreadyAnsweredError(question_id)

            current = {
                question.question_id: question
                for question in self._template_questions(
                    learner_id,
                    template.concept_id,
                    set(),
                    self.responses.get_by_learner(learner_id),
                )
                if question.template_id == template.template_id
            }

            if question_id not in current:
                raise StaleQuestionError(question_id)

            return current[question_id]

        try:
            return self.questions.get(question_id)
        except KeyError:
            if instance.fingerprint != template.fingerprint:
                raise
            return template.generate(instance.seed)

    def find_question(self, question_id: str) -> Question:
        """The question with this ID, as a learner was shown it.

        A template question that was never stored is made again from its seed.
        KeyError if there is no such question, or its template has changed
        since the learner saw it.
        """

        return self._resolve_question(question_id, "", require_open=False)

    def submit_answer(
        self,
        question_id: str,
        response_id: str,
        learner_id: str,
        submitted_answer: str,
        timestamp: int,
        require_open: bool = False,
        in_evaluation: bool | None = None,
    ) -> LearnerResponse:
        """Grade and persist an answer and interaction atomically.

        Deliberate retakes are allowed by default and every attempt is kept.
        A question made from a template is stored with the answer, so the
        learner's history always shows the numbers they were given.
        With ``require_open=True`` (the learner-facing API), a question the
        learner has answered is rejected until it reopens; see
        ``closed_question_ids``. ``in_evaluation`` records whether the answer
        was given in the concept's evaluation (True) or in practice (False);
        only evaluation answers count towards the evaluation. None means not
        stated, which counts as before (the learner's first answers).
        """

        question = self._resolve_question(question_id, learner_id, require_open)

        response = grade_response(
            question=question,
            response_id=response_id,
            learner_id=learner_id,
            submitted_answer=submitted_answer,
            timestamp=timestamp,
        )

        if in_evaluation is not None:
            response = dataclasses.replace(response, in_evaluation=in_evaluation)

        interaction = response_to_interaction(
            response=response,
            question=question,
            school_id=self.school_id,
        )

        with (
            closing(self.responses.database.connect()) as connection,
            connection,
        ):
            if require_open:
                connection.execute("BEGIN IMMEDIATE")
                if self._is_question_closed(connection, learner_id, question):
                    raise QuestionAlreadyAnsweredError(question_id)

            if question.template_id:
                self.questions.add_instance(question, connection)

            self.responses.add(
                response,
                connection=connection,
            )

            self.interactions.add(
                interaction,
                connection=connection,
            )

        return response

    def _is_question_closed(
        self,
        connection: sqlite3.Connection,
        learner_id: str,
        question: Question,
    ) -> bool:
        """Check whether a single question is closed within an active transaction."""

        if question.template_id:
            row = connection.execute(
                "SELECT MAX(r.timestamp) AS latest "
                "FROM responses r JOIN questions q ON q.question_id = r.question_id "
                "WHERE r.learner_id = ? AND q.template_id = ?",
                (learner_id, question.template_id),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT MAX(timestamp) AS latest FROM responses "
                "WHERE learner_id = ? AND question_id = ?",
                (learner_id, question.question_id),
            ).fetchone()

        if row is None or row["latest"] is None:
            return False

        if self.content is None or self.completions is None:
            return True

        answered_at = int(row["latest"])
        example_rows = connection.execute(
            "SELECT content_id FROM learning_content WHERE concept_id = ? AND kind = ?",
            (question.concept_id, WORKED_EXAMPLE),
        ).fetchall()

        if not example_rows:
            return True

        example_ids = [example_row["content_id"] for example_row in example_rows]
        placeholders = ",".join("?" for _ in example_ids)
        completion_rows = connection.execute(
            f"SELECT content_id, MAX(timestamp) AS latest "
            f"FROM content_completions "
            f"WHERE learner_id = ? AND content_id IN ({placeholders}) "
            f"GROUP BY content_id",
            (learner_id, *example_ids),
        ).fetchall()
        latest_completion = {
            comp_row["content_id"]: int(comp_row["latest"])
            for comp_row in completion_rows
        }
        reopened = all(
            latest_completion.get(content_id, -1) >= answered_at
            for content_id in example_ids
        )
        return not reopened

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

    def get_mastery_history(
        self,
        learner_id: str,
        now: int,
    ) -> list[MasteryPoint]:
        """Return a learner's mastery bands at weekly points up to ``now``."""

        return build_mastery_history(
            learner_id=learner_id,
            interactions=self.get_interactions(learner_id),
            now=now,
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

        responses = self.responses.get_by_learner(learner_id)
        slots = self.questions.slots_by_question()
        closed = self._closed(learner_id, responses, slots) if responses else set()

        # One query for every question's concept, not one query per concept.
        # Questions made from templates count through their template.
        open_concepts = {
            concept_id
            for question_id, (concept_id, template_id) in slots.items()
            if not template_id and question_id not in closed
        }

        if self.templates is not None:
            open_concepts |= {
                concept_id
                for template_id, concept_id in (
                    self.templates.concept_ids_by_template().items()
                )
                if template_id not in closed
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

        candidates = self.open_questions(learner_id, concept_id)

        if not candidates:
            return None

        # Nearest difficulty first; on a tie a template question (new numbers)
        # comes before a fixed one.
        return min(
            candidates,
            key=lambda question: (
                abs(question.difficulty - target_difficulty),
                0 if question.template_id else 1,
                question.question_id,
            ),
        )
