"""Database repositories for persistent educational data."""

import json
import sqlite3
import uuid
from contextlib import closing
from functools import lru_cache

from .concepts import Concept
from .content import ContentCompletion, LearningContent
from .curriculum import AcademicField, Subject, Topic
from .data import Interaction
from .database import Database
from .question_templates import QuestionTemplate
from .questions import Question
from .responses import LearnerResponse


class AcademicFieldRepository:
    """Store and retrieve academic fields from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        field: AcademicField,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save an academic field, optionally using an existing transaction."""

        def insert_field(active_connection: sqlite3.Connection) -> None:
            active_connection.execute(
                """
                INSERT INTO academic_fields (
                    field_id,
                    name,
                    description
                )
                VALUES (?, ?, ?)
                """,
                (field.field_id, field.name, field.description),
            )

        if connection is not None:
            insert_field(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_field(owned_connection)

    def get(self, field_id: str) -> AcademicField:
        """Retrieve an academic field by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT field_id, name, description
                FROM academic_fields
                WHERE field_id = ?
                """,
                (field_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown academic field: {field_id}")

        return AcademicField(
            field_id=row["field_id"],
            name=row["name"],
            description=row["description"],
        )

    def get_all(self) -> list[AcademicField]:
        """Retrieve every academic field."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT field_id, name, description
                FROM academic_fields
                ORDER BY name
                """
            ).fetchall()

        return [
            AcademicField(
                field_id=row["field_id"],
                name=row["name"],
                description=row["description"],
            )
            for row in rows
        ]


class SubjectRepository:
    """Store and retrieve subjects from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        subject: Subject,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a subject, optionally using an existing transaction."""

        def insert_subject(active_connection: sqlite3.Connection) -> None:
            active_connection.execute(
                """
                INSERT INTO subjects (
                    subject_id,
                    name,
                    field_id,
                    description,
                    class_level
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    subject.subject_id,
                    subject.name,
                    subject.field_id,
                    subject.description,
                    subject.class_level,
                ),
            )

        if connection is not None:
            insert_subject(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_subject(owned_connection)

    def get(self, subject_id: str) -> Subject:
        """Retrieve a subject by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT subject_id, name, field_id, description, class_level
                FROM subjects
                WHERE subject_id = ?
                """,
                (subject_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown subject: {subject_id}")

        return Subject(
            subject_id=row["subject_id"],
            name=row["name"],
            field_id=row["field_id"],
            description=row["description"],
            class_level=row["class_level"],
        )

    def get_all(self) -> list[Subject]:
        """Retrieve every subject."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT subject_id, name, field_id, description, class_level
                FROM subjects
                ORDER BY name
                """
            ).fetchall()

        return [
            Subject(
                subject_id=row["subject_id"],
                name=row["name"],
                field_id=row["field_id"],
                description=row["description"],
                class_level=row["class_level"],
            )
            for row in rows
        ]

    def get_by_field(self, field_id: str) -> list[Subject]:
        """Retrieve all subjects belonging to an academic field."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT subject_id, name, field_id, description, class_level
                FROM subjects
                WHERE field_id = ?
                ORDER BY name
                """,
                (field_id,),
            ).fetchall()

        return [
            Subject(
                subject_id=row["subject_id"],
                name=row["name"],
                field_id=row["field_id"],
                description=row["description"],
                class_level=row["class_level"],
            )
            for row in rows
        ]


class TopicRepository:
    """Store and retrieve hierarchical topics from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        topic: Topic,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a topic, optionally using an existing transaction."""

        def insert_topic(active_connection: sqlite3.Connection) -> None:
            active_connection.execute(
                """
                INSERT INTO topics (
                    topic_id,
                    name,
                    subject_id,
                    parent_topic_id,
                    description,
                    position
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    topic.topic_id,
                    topic.name,
                    topic.subject_id,
                    topic.parent_topic_id,
                    topic.description,
                    topic.position,
                ),
            )

        if connection is not None:
            insert_topic(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_topic(owned_connection)

    def get(self, topic_id: str) -> Topic:
        """Retrieve a topic by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT
                    topic_id,
                    name,
                    subject_id,
                    parent_topic_id,
                    description,
                    position
                FROM topics
                WHERE topic_id = ?
                """,
                (topic_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown topic: {topic_id}")

        return Topic(
            topic_id=row["topic_id"],
            name=row["name"],
            subject_id=row["subject_id"],
            parent_topic_id=row["parent_topic_id"],
            description=row["description"],
            position=row["position"],
        )

    def get_all(self) -> list[Topic]:
        """Retrieve every topic."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    topic_id,
                    name,
                    subject_id,
                    parent_topic_id,
                    description,
                    position
                FROM topics
                ORDER BY position, name
                """
            ).fetchall()

        return [
            Topic(
                topic_id=row["topic_id"],
                name=row["name"],
                subject_id=row["subject_id"],
                parent_topic_id=row["parent_topic_id"],
                description=row["description"],
                position=row["position"],
            )
            for row in rows
        ]

    def get_by_subject(self, subject_id: str) -> list[Topic]:
        """Retrieve all topics belonging to a subject."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    topic_id,
                    name,
                    subject_id,
                    parent_topic_id,
                    description,
                    position
                FROM topics
                WHERE subject_id = ?
                ORDER BY position, name
                """,
                (subject_id,),
            ).fetchall()

        return [
            Topic(
                topic_id=row["topic_id"],
                name=row["name"],
                subject_id=row["subject_id"],
                parent_topic_id=row["parent_topic_id"],
                description=row["description"],
                position=row["position"],
            )
            for row in rows
        ]

    def get_subtopics(self, parent_topic_id: str) -> list[Topic]:
        """Retrieve the direct children of a topic."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    topic_id,
                    name,
                    subject_id,
                    parent_topic_id,
                    description,
                    position
                FROM topics
                WHERE parent_topic_id = ?
                ORDER BY position, name
                """,
                (parent_topic_id,),
            ).fetchall()

        return [
            Topic(
                topic_id=row["topic_id"],
                name=row["name"],
                subject_id=row["subject_id"],
                parent_topic_id=row["parent_topic_id"],
                description=row["description"],
                position=row["position"],
            )
            for row in rows
        ]

    def get_topic_tree(self, subject_id: str) -> list[Topic]:
        """Retrieve a subject's topics in depth-first hierarchical order."""

        topics = self.get_by_subject(subject_id)

        children: dict[str | None, list[Topic]] = {}

        for topic in topics:
            children.setdefault(topic.parent_topic_id, []).append(topic)

        ordered_topics: list[Topic] = []
        visited: set[str] = set()

        def visit(parent_topic_id: str | None) -> None:
            for topic in children.get(parent_topic_id, []):
                if topic.topic_id in visited:
                    continue

                visited.add(topic.topic_id)
                ordered_topics.append(topic)
                visit(topic.topic_id)

        visit(None)

        return ordered_topics


class ConceptRepository:
    """Store and retrieve concepts and their prerequisite relationships."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        concept: Concept,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a concept, optionally using an existing transaction."""

        def insert_concept(active_connection: sqlite3.Connection) -> None:
            active_connection.execute(
                """
                INSERT INTO concepts (
                    concept_id,
                    name,
                    subject_id,
                    topic_id,
                    description,
                    position
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    concept.concept_id,
                    concept.name,
                    concept.subject_id,
                    concept.topic_id,
                    concept.description,
                    concept.position,
                ),
            )

            for prerequisite_id in concept.prerequisites:
                active_connection.execute(
                    """
                    INSERT INTO concept_prerequisites (
                        concept_id,
                        prerequisite_id
                    )
                    VALUES (?, ?)
                    """,
                    (concept.concept_id, prerequisite_id),
                )

        if connection is not None:
            insert_concept(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_concept(owned_connection)

    def _build_concept(self, connection, row) -> Concept:
        """Build a concept object, including its prerequisites."""

        prerequisite_rows = connection.execute(
            """
            SELECT prerequisite_id
            FROM concept_prerequisites
            WHERE concept_id = ?
            ORDER BY prerequisite_id
            """,
            (row["concept_id"],),
        ).fetchall()

        return self._concept_from_row(
            row,
            tuple(
                prerequisite_row["prerequisite_id"]
                for prerequisite_row in prerequisite_rows
            ),
        )

    @staticmethod
    def _concept_from_row(row, prerequisites: tuple[str, ...]) -> Concept:
        return Concept(
            concept_id=row["concept_id"],
            name=row["name"],
            subject_id=row["subject_id"],
            topic_id=row["topic_id"],
            description=row["description"],
            position=row["position"],
            prerequisites=prerequisites,
        )

    def _build_concepts(self, connection, rows) -> list[Concept]:
        """Build many concepts with one prerequisite query, not one per concept.

        A full curriculum has hundreds of concepts; a query per concept made
        every list request hundreds of round trips to the database file.
        """

        prerequisites: dict[str, list[str]] = {}

        for prerequisite_row in connection.execute(
            """
            SELECT concept_id, prerequisite_id
            FROM concept_prerequisites
            ORDER BY concept_id, prerequisite_id
            """
        ):
            prerequisites.setdefault(prerequisite_row["concept_id"], []).append(
                prerequisite_row["prerequisite_id"]
            )

        return [
            self._concept_from_row(row, tuple(prerequisites.get(row["concept_id"], ())))
            for row in rows
        ]

    def get(self, concept_id: str) -> Concept:
        """Retrieve a concept by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT
                    concept_id,
                    name,
                    subject_id,
                    topic_id,
                    description,
                    position
                FROM concepts
                WHERE concept_id = ?
                """,
                (concept_id,),
            ).fetchone()

            if row is None:
                raise KeyError(f"Unknown concept: {concept_id}")

            return self._build_concept(connection, row)

    def get_all(self) -> list[Concept]:
        """Retrieve every concept."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    concept_id,
                    name,
                    subject_id,
                    topic_id,
                    description,
                    position
                FROM concepts
                ORDER BY position, name
                """
            ).fetchall()

            return self._build_concepts(connection, rows)

    def get_by_topic(self, topic_id: str) -> list[Concept]:
        """Retrieve all concepts belonging to a topic."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    concept_id,
                    name,
                    subject_id,
                    topic_id,
                    description,
                    position
                FROM concepts
                WHERE topic_id = ?
                ORDER BY position, name
                """,
                (topic_id,),
            ).fetchall()

            return self._build_concepts(connection, rows)

    def get_by_subject(self, subject_id: str) -> list[Concept]:
        """Retrieve all concepts belonging to a subject."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    concept_id,
                    name,
                    subject_id,
                    topic_id,
                    description,
                    position
                FROM concepts
                WHERE subject_id = ?
                ORDER BY position, name
                """,
                (subject_id,),
            ).fetchall()

            return self._build_concepts(connection, rows)


class QuestionRepository:
    """Store and retrieve educational questions from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        question: Question,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a question, optionally using an existing transaction."""

        if connection is not None:
            self._insert(question, connection)
            return

        with closing(self.database.connect()) as owned_connection, owned_connection:
            self._insert(question, owned_connection)

    def _insert(
        self,
        question: Question,
        connection: sqlite3.Connection,
    ) -> None:
        """Insert a question using the supplied connection."""

        connection.execute(
            """
            INSERT INTO questions (
                question_id,
                concept_id,
                prompt,
                difficulty,
                question_type,
                options,
                correct_answer,
                working,
                working_regular,
                template_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                question.question_id,
                question.concept_id,
                question.prompt,
                question.difficulty,
                question.question_type,
                json.dumps(question.options),
                question.correct_answer,
                question.working,
                question.working_regular,
                question.template_id,
            ),
        )

    def add_instance(
        self,
        question: Question,
        connection: sqlite3.Connection,
    ) -> None:
        """Store a question made from a template, if it is not stored yet.

        Two answers to the same new question can arrive together; the second
        finds it stored and leaves it as it is.
        """

        if not question.template_id:
            raise ValueError("Only questions made from a template are instances")

        exists = connection.execute(
            "SELECT 1 FROM questions WHERE question_id = ?",
            (question.question_id,),
        ).fetchone()

        if exists is None:
            self._insert(question, connection)

    def _build_question(self, row) -> Question:
        """Convert a database row into a Question object."""

        columns = set(row.keys())

        return Question(
            question_id=row["question_id"],
            concept_id=row["concept_id"],
            prompt=row["prompt"],
            difficulty=row["difficulty"],
            question_type=row["question_type"],
            options=tuple(json.loads(row["options"])),
            correct_answer=row["correct_answer"],
            # Only ``get`` reads the working; lists of questions leave it out.
            # (``in`` on a sqlite3.Row tests values, so look at its column names.)
            working=row["working"] if "working" in columns else "",
            working_regular=row["working_regular"]
            if "working_regular" in columns
            else "",
            template_id=row["template_id"] if "template_id" in columns else "",
        )

    def get(self, question_id: str) -> Question:
        """Retrieve a question by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type,
                    options,
                    correct_answer,
                    working,
                    working_regular,
                    template_id
                FROM questions
                WHERE question_id = ?
                """,
                (question_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown question: {question_id}")

        return self._build_question(row)

    def get_all(self, include_instances: bool = False) -> list[Question]:
        """Retrieve every question of the fixed bank.

        With ``include_instances``, questions made from templates for
        learners (stored once answered) are included too.
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type,
                    options,
                    correct_answer,
                    template_id
                FROM questions
                WHERE ? OR template_id = ''
                ORDER BY question_id
                """,
                (include_instances,),
            ).fetchall()

        return [self._build_question(row) for row in rows]

    def get_by_concept(
        self,
        concept_id: str,
        include_instances: bool = False,
    ) -> list[Question]:
        """Retrieve a concept's questions from the fixed bank.

        With ``include_instances``, questions made from its templates for
        learners (stored once answered) are included too.
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type,
                    options,
                    correct_answer,
                    template_id
                FROM questions
                WHERE concept_id = ? AND (? OR template_id = '')
                ORDER BY question_id
                """,
                (concept_id, include_instances),
            ).fetchall()

        return [self._build_question(row) for row in rows]

    def get_many(self, question_ids) -> list[Question]:
        """Retrieve the questions with these IDs (unknown IDs are skipped).

        Used for one learner's answered questions, so the cost follows that
        learner's history, not every learner's stored template questions.
        """

        ids = sorted(set(question_ids))
        questions: list[Question] = []

        with closing(self.database.connect()) as connection:
            for start in range(0, len(ids), 500):
                chunk = ids[start : start + 500]
                marks = ", ".join("?" for _ in chunk)
                rows = connection.execute(
                    f"""
                    SELECT
                        question_id,
                        concept_id,
                        prompt,
                        difficulty,
                        question_type,
                        options,
                        correct_answer,
                        template_id
                    FROM questions
                    WHERE question_id IN ({marks})
                    ORDER BY question_id
                    """,
                    chunk,
                ).fetchall()
                questions += [self._build_question(row) for row in rows]

        return questions

    def concept_ids_by_question(self) -> dict[str, str]:
        """Map every question ID to its concept ID, in one query.

        Lets callers look up many questions' concepts without loading each
        question (or its text) separately.
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT question_id, concept_id FROM questions"
            ).fetchall()

        return {row["question_id"]: row["concept_id"] for row in rows}

    def slots_by_question(self) -> dict[str, tuple[str, str]]:
        """Map every question ID to (concept ID, template ID), in one query.

        The template ID is "" for fixed questions. A learner's answers to
        questions made from one template count against that template.
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT question_id, concept_id, template_id FROM questions"
            ).fetchall()

        return {
            row["question_id"]: (row["concept_id"], row["template_id"]) for row in rows
        }

    def get_by_difficulty(
        self,
        minimum: float = 0.0,
        maximum: float = 1.0,
    ) -> list[Question]:
        """Retrieve questions within a difficulty range."""

        if not 0.0 <= minimum <= maximum <= 1.0:
            raise ValueError(
                "Difficulty range must satisfy 0.0 <= minimum <= maximum <= 1.0"
            )

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type,
                    options,
                    correct_answer
                FROM questions
                WHERE difficulty BETWEEN ? AND ? AND template_id = ''
                ORDER BY difficulty, question_id
                """,
                (minimum, maximum),
            ).fetchall()

        return [self._build_question(row) for row in rows]


@lru_cache(maxsize=2048)
def _template_from_json(spec: str) -> QuestionTemplate:
    return QuestionTemplate.from_spec(json.loads(spec))


class QuestionTemplateRepository:
    """Store and retrieve question templates from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        template: QuestionTemplate,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a template, optionally using an existing transaction."""

        if connection is not None:
            self._insert(template, connection)
            return

        with closing(self.database.connect()) as owned_connection, owned_connection:
            self._insert(template, owned_connection)

    @staticmethod
    def spec_json(template: QuestionTemplate) -> str:
        """The template as JSON. Key order is kept: values are worked out in
        the order ``vars`` lists them."""

        return json.dumps(template.spec, ensure_ascii=False)

    def _insert(
        self,
        template: QuestionTemplate,
        connection: sqlite3.Connection,
    ) -> None:
        connection.execute(
            """
            INSERT INTO question_templates (
                template_id,
                concept_id,
                difficulty,
                question_type,
                spec
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                template.template_id,
                template.concept_id,
                template.difficulty,
                template.question_type,
                self.spec_json(template),
            ),
        )

    def get(self, template_id: str) -> QuestionTemplate:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT spec FROM question_templates WHERE template_id = ?",
                (template_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown question template: {template_id}")

        return _template_from_json(row["spec"])

    def get_all(self) -> list[QuestionTemplate]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT spec FROM question_templates ORDER BY template_id"
            ).fetchall()

        return [_template_from_json(row["spec"]) for row in rows]

    def get_by_concept(self, concept_id: str) -> list[QuestionTemplate]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT spec FROM question_templates
                WHERE concept_id = ?
                ORDER BY template_id
                """,
                (concept_id,),
            ).fetchall()

        return [_template_from_json(row["spec"]) for row in rows]

    def concept_ids_by_template(self) -> dict[str, str]:
        """Map every template ID to its concept ID, in one query."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT template_id, concept_id FROM question_templates"
            ).fetchall()

        return {row["template_id"]: row["concept_id"] for row in rows}


class ResponseRepository:
    """Store and retrieve learner responses from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        response: LearnerResponse,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save a learner response to the database.

        An optional connection allows the response to participate in an
        existing transaction without committing or closing that connection.
        """

        def insert_response(
            active_connection: sqlite3.Connection,
        ) -> None:
            try:
                active_connection.execute(
                    """
                    INSERT INTO responses (
                        response_id,
                        learner_id,
                        question_id,
                        submitted_answer,
                        is_correct,
                        timestamp,
                        in_evaluation
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        response.response_id,
                        response.learner_id,
                        response.question_id,
                        response.submitted_answer,
                        int(response.is_correct),
                        response.timestamp,
                        None
                        if response.in_evaluation is None
                        else int(response.in_evaluation),
                    ),
                )

            except sqlite3.IntegrityError as error:
                if "UNIQUE constraint failed: responses.response_id" in str(error):
                    raise ValueError(
                        f"Response already exists: {response.response_id}"
                    ) from error

                raise

        if connection is not None:
            insert_response(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_response(owned_connection)

    def _build_response(self, row) -> LearnerResponse:
        """Convert a database row into a LearnerResponse object."""

        return LearnerResponse(
            response_id=row["response_id"],
            learner_id=row["learner_id"],
            question_id=row["question_id"],
            submitted_answer=row["submitted_answer"],
            is_correct=bool(row["is_correct"]),
            timestamp=row["timestamp"],
            in_evaluation=(
                None if row["in_evaluation"] is None else bool(row["in_evaluation"])
            ),
        )

    def get(self, response_id: str) -> LearnerResponse:
        """Retrieve a learner response by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp,
                    in_evaluation
                FROM responses
                WHERE response_id = ?
                """,
                (response_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown response: {response_id}")

        return self._build_response(row)

    def get_all(self) -> list[LearnerResponse]:
        """Retrieve every learner response."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp,
                    in_evaluation
                FROM responses
                ORDER BY timestamp, response_id
                """
            ).fetchall()

        return [self._build_response(row) for row in rows]

    def get_by_learner(self, learner_id: str) -> list[LearnerResponse]:
        """Retrieve all responses belonging to a learner."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp,
                    in_evaluation
                FROM responses
                WHERE learner_id = ?
                ORDER BY timestamp, response_id
                """,
                (learner_id,),
            ).fetchall()

        return [self._build_response(row) for row in rows]

    def get_by_question(self, question_id: str) -> list[LearnerResponse]:
        """Retrieve all responses submitted for a question."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp,
                    in_evaluation
                FROM responses
                WHERE question_id = ?
                ORDER BY timestamp, response_id
                """,
                (question_id,),
            ).fetchall()

        return [self._build_response(row) for row in rows]

    def __len__(self) -> int:
        """Return the total number of stored learner responses."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT COUNT(*) AS response_count
                FROM responses
                """
            ).fetchone()

        return row["response_count"]


class InteractionRepository:
    """Store and retrieve learner interactions from an institution database."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        interaction: Interaction,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save an interaction, optionally using an existing transaction."""

        def insert_interaction(
            active_connection: sqlite3.Connection,
        ) -> None:
            active_connection.execute(
                """
                INSERT INTO interactions (
                    interaction_id,
                    learner_id,
                    concept_id,
                    question_id,
                    difficulty,
                    correct,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uuid.uuid4().hex,
                    interaction.learner_id,
                    interaction.concept_id,
                    interaction.question_id,
                    interaction.difficulty,
                    int(interaction.correct),
                    interaction.timestamp,
                ),
            )

        if connection is not None:
            insert_interaction(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_interaction(owned_connection)

    def _build_interaction(self, row) -> Interaction:
        """Convert a database row into an Interaction object."""

        return Interaction(
            learner_id=row["learner_id"],
            school_id=self.database.institution_id,
            concept_id=row["concept_id"],
            question_id=row["question_id"],
            difficulty=row["difficulty"],
            correct=bool(row["correct"]),
            timestamp=row["timestamp"],
        )

    def get_all(self) -> list[Interaction]:
        """Retrieve every learner interaction."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    learner_id,
                    concept_id,
                    question_id,
                    difficulty,
                    correct,
                    timestamp
                FROM interactions
                ORDER BY timestamp, interaction_id
                """
            ).fetchall()

        return [self._build_interaction(row) for row in rows]

    def get_by_learner(self, learner_id: str) -> list[Interaction]:
        """Retrieve all interactions belonging to a learner."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    learner_id,
                    concept_id,
                    question_id,
                    difficulty,
                    correct,
                    timestamp
                FROM interactions
                WHERE learner_id = ?
                ORDER BY timestamp, interaction_id
                """,
                (learner_id,),
            ).fetchall()

        return [self._build_interaction(row) for row in rows]

    def get_by_concept(self, concept_id: str) -> list[Interaction]:
        """Retrieve all interactions associated with a concept."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    learner_id,
                    concept_id,
                    question_id,
                    difficulty,
                    correct,
                    timestamp
                FROM interactions
                WHERE concept_id = ?
                ORDER BY timestamp, interaction_id
                """,
                (concept_id,),
            ).fetchall()

        return [self._build_interaction(row) for row in rows]


# Teachers' lesson notes (tinsel_edu.lesson_notes): a withdrawn note's
# lessons are hidden, and while a concept has a note in use, its other lessons
# are hidden. Neither is ever deleted, so learners' completions stay valid.
_VISIBLE_CONTENT = """
    NOT EXISTS (
        SELECT 1 FROM lesson_note_content AS own
        WHERE own.content_id = learning_content.content_id AND own.active = 0
    )
    AND NOT (
        learning_content.kind = 'lesson'
        AND NOT EXISTS (
            SELECT 1 FROM lesson_note_content AS own
            WHERE own.content_id = learning_content.content_id
        )
        AND EXISTS (
            SELECT 1 FROM lesson_note_content AS note
            WHERE note.concept_id = learning_content.concept_id
                AND note.active = 1
        )
    )
"""


class LearningContentRepository:
    """Store and retrieve lessons and worked examples for concepts."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        content: LearningContent,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Save teaching content, optionally using an existing transaction."""

        def insert_content(active_connection: sqlite3.Connection) -> None:
            active_connection.execute(
                """
                INSERT INTO learning_content (
                    content_id,
                    concept_id,
                    kind,
                    title,
                    body,
                    position,
                    regular_body
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    content.content_id,
                    content.concept_id,
                    content.kind,
                    content.title,
                    content.body,
                    content.position,
                    content.regular_body,
                ),
            )

        if connection is not None:
            insert_content(connection)
        else:
            with (
                closing(self.database.connect()) as owned_connection,
                owned_connection,
            ):
                insert_content(owned_connection)

    def _build_content(self, row) -> LearningContent:
        """Convert a database row into a LearningContent object."""

        return LearningContent(
            content_id=row["content_id"],
            concept_id=row["concept_id"],
            kind=row["kind"],
            title=row["title"],
            body=row["body"],
            position=row["position"],
            regular_body=row["regular_body"],
        )

    def get(self, content_id: str) -> LearningContent:
        """Retrieve teaching content by its ID."""

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                """
                SELECT content_id, concept_id, kind, title, body, position,
                    regular_body
                FROM learning_content
                WHERE content_id = ?
                """,
                (content_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown learning content: {content_id}")

        return self._build_content(row)

    def get_by_concept(self, concept_id: str) -> list[LearningContent]:
        """Return a concept's lessons, then its worked examples, in order."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT content_id, concept_id, kind, title, body, position,
                    regular_body
                FROM learning_content
                WHERE concept_id = ? AND """
                + _VISIBLE_CONTENT
                + """
                ORDER BY
                    CASE kind WHEN 'lesson' THEN 0 ELSE 1 END,
                    position,
                    content_id
                """,
                (concept_id,),
            ).fetchall()

        return [self._build_content(row) for row in rows]

    def content_ids_by_concept(self, kind: str) -> dict[str, list[str]]:
        """Map each concept to the IDs of its content of one kind, in one query.

        Concepts without such content are absent from the result.
        """

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT concept_id, content_id
                FROM learning_content
                WHERE kind = ? AND """
                + _VISIBLE_CONTENT
                + """
                ORDER BY concept_id, position, content_id
                """,
                (kind,),
            ).fetchall()

        result: dict[str, list[str]] = {}

        for row in rows:
            result.setdefault(row["concept_id"], []).append(row["content_id"])

        return result


class ContentCompletionRepository:
    """Store and retrieve learners' completed lessons and worked examples."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def add(self, completion: ContentCompletion) -> None:
        """Save a completion record."""

        with closing(self.database.connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO content_completions (
                    completion_id,
                    learner_id,
                    content_id,
                    timestamp
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    completion.completion_id,
                    completion.learner_id,
                    completion.content_id,
                    completion.timestamp,
                ),
            )

    def get_by_learner(self, learner_id: str) -> list[ContentCompletion]:
        """Return a learner's completions, oldest first."""

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                """
                SELECT completion_id, learner_id, content_id, timestamp
                FROM content_completions
                WHERE learner_id = ?
                ORDER BY timestamp, completion_id
                """,
                (learner_id,),
            ).fetchall()

        return [
            ContentCompletion(
                completion_id=row["completion_id"],
                learner_id=row["learner_id"],
                content_id=row["content_id"],
                timestamp=row["timestamp"],
            )
            for row in rows
        ]
