"""Tests for institution-specific database management."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.database import Database
from tinsel_edu.repositories import ConceptRepository


@pytest.fixture
def database(tmp_path):
    return Database(
        institution_id="school_001",
        database_directory=tmp_path,
    )


def test_database_creates_directory(tmp_path):
    directory = tmp_path / "institutions"

    Database(
        institution_id="school_001",
        database_directory=directory,
    )

    assert directory.exists()


def test_database_creates_database_file(database):
    with database.connect():
        pass

    assert database.database_path.exists()


def test_database_enables_foreign_keys(database):
    connection = database.connect()

    try:
        result = connection.execute("PRAGMA foreign_keys").fetchone()

        assert result[0] == 1
    finally:
        connection.close()


def test_initialize_creates_curriculum_tables(database):
    database.initialize()

    connection = database.connect()

    try:
        tables = {
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }

        assert {
            "academic_fields",
            "subjects",
            "topics",
        }.issubset(tables)
    finally:
        connection.close()


def test_initialize_is_safe_to_run_twice(database):
    database.initialize()
    database.initialize()

    assert database.database_path.exists()


def test_subject_requires_existing_academic_field(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO subjects (
                    subject_id,
                    name,
                    field_id
                )
                VALUES (?, ?, ?)
                """,
                ("biology", "Biology", "unknown_field"),
            )
    finally:
        connection.close()


def test_topic_requires_existing_subject(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO topics (
                    topic_id,
                    name,
                    subject_id
                )
                VALUES (?, ?, ?)
                """,
                ("cells", "Cells", "unknown_subject"),
            )
    finally:
        connection.close()


def test_nested_topics_are_supported(database):
    database.initialize()

    connection = database.connect()

    try:
        connection.execute(
            """
            INSERT INTO academic_fields (field_id, name)
            VALUES ('science', 'Science')
            """
        )

        connection.execute(
            """
            INSERT INTO subjects (subject_id, name, field_id)
            VALUES ('biology', 'Biology', 'science')
            """
        )

        connection.execute(
            """
            INSERT INTO topics (
                topic_id,
                name,
                subject_id
            )
            VALUES ('cells', 'Cells', 'biology')
            """
        )

        connection.execute(
            """
            INSERT INTO topics (
                topic_id,
                name,
                subject_id,
                parent_topic_id
            )
            VALUES ('cell_structure', 'Cell Structure',
                    'biology', 'cells')
            """
        )

        connection.execute(
            """
            INSERT INTO topics (
                topic_id,
                name,
                subject_id,
                parent_topic_id
            )
            VALUES ('membrane', 'Cell Membrane',
                    'biology', 'cell_structure')
            """
        )

        result = connection.execute(
            "SELECT name FROM topics WHERE topic_id = 'membrane'"
        ).fetchone()

        assert result["name"] == "Cell Membrane"
    finally:
        connection.close()


def test_empty_institution_id_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="institution_id cannot be empty"):
        Database("", database_directory=tmp_path)


def test_institution_id_with_path_separator_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="simple identifier"):
        Database("../school", database_directory=tmp_path)


def test_initialize_creates_concept_tables(database):
    database.initialize()

    connection = database.connect()

    try:
        tables = {
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }

        assert {
            "concepts",
            "concept_prerequisites",
        }.issubset(tables)
    finally:
        connection.close()


def test_concept_requires_existing_topic(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO concepts (
                    concept_id,
                    name,
                    subject_id,
                    topic_id
                )
                VALUES (?, ?, ?, ?)
                """,
                ("cell_membrane", "Cell Membrane", "biology", "unknown_topic"),
            )
    finally:
        connection.close()


def test_concept_prerequisite_relationship(database):
    database.initialize()

    connection = database.connect()

    try:
        connection.execute(
            """
            INSERT INTO academic_fields (field_id, name)
            VALUES ('science', 'Science')
            """
        )

        connection.execute(
            """
            INSERT INTO subjects (subject_id, name, field_id)
            VALUES ('biology', 'Biology', 'science')
            """
        )

        connection.execute(
            """
            INSERT INTO topics (topic_id, name, subject_id)
            VALUES ('cells', 'Cell Biology', 'biology')
            """
        )

        connection.executemany(
            """
            INSERT INTO concepts (
                concept_id, name, subject_id, topic_id
            )
            VALUES (?, ?, ?, 'cells')
            """,
            [
                ("cell_structure", "Cell Structure", "biology"),
                ("cell_membrane", "Cell Membrane", "biology"),
            ],
        )

        connection.execute(
            """
            INSERT INTO concept_prerequisites (
                concept_id, prerequisite_id
            )
            VALUES ('cell_membrane', 'cell_structure')
            """
        )

        result = connection.execute(
            """
            SELECT prerequisite_id
            FROM concept_prerequisites
            WHERE concept_id = 'cell_membrane'
            """
        ).fetchone()

        assert result["prerequisite_id"] == "cell_structure"
    finally:
        connection.close()


def test_concept_cannot_depend_on_itself(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO concept_prerequisites (
                    concept_id, prerequisite_id
                )
                VALUES ('concept_a', 'concept_a')
                """
            )
    finally:
        connection.close()


def test_initialize_creates_questions_table(database):
    database.initialize()

    connection = database.connect()

    try:
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(questions)")
        }

        assert {
            "question_id",
            "concept_id",
            "prompt",
            "difficulty",
            "question_type",
            "options",
            "correct_answer",
        }.issubset(columns)
    finally:
        connection.close()


def test_question_requires_existing_concept(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO questions (
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "question_001",
                    "unknown_concept",
                    "What is a cell?",
                    0.3,
                    "multiple_choice",
                ),
            )
    finally:
        connection.close()


@pytest.mark.parametrize("difficulty", [-0.1, 1.1])
def test_question_rejects_invalid_difficulty(database, difficulty):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO questions (
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "question_001",
                    "concept_001",
                    "What is a cell?",
                    difficulty,
                    "multiple_choice",
                ),
            )
    finally:
        connection.close()


def test_question_rejects_unsupported_type(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO questions (
                    question_id,
                    concept_id,
                    prompt,
                    difficulty,
                    question_type
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "question_001",
                    "concept_001",
                    "What is a cell?",
                    0.5,
                    "essay",
                ),
            )
    finally:
        connection.close()


def test_initialize_creates_responses_table(database):
    database.initialize()

    connection = database.connect()

    try:
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(responses)")
        }

        assert {
            "response_id",
            "learner_id",
            "question_id",
            "submitted_answer",
            "is_correct",
            "timestamp",
        }.issubset(columns)
    finally:
        connection.close()


def test_response_requires_existing_question(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO responses (
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "response_001",
                    "learner_001",
                    "unknown_question",
                    "Option A",
                    1,
                    1000,
                ),
            )
    finally:
        connection.close()


@pytest.mark.parametrize("is_correct", [-1, 2])
def test_response_rejects_invalid_correctness_value(
    database,
    is_correct,
):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO responses (
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "response_001",
                    "learner_001",
                    "question_001",
                    "Option A",
                    is_correct,
                    1000,
                ),
            )
    finally:
        connection.close()


def test_response_rejects_negative_timestamp(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO responses (
                    response_id,
                    learner_id,
                    question_id,
                    submitted_answer,
                    is_correct,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "response_001",
                    "learner_001",
                    "question_001",
                    "Option A",
                    1,
                    -1,
                ),
            )
    finally:
        connection.close()


def test_initialize_creates_interactions_table(database):
    database.initialize()

    connection = database.connect()

    try:
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(interactions)")
        }

        assert {
            "interaction_id",
            "learner_id",
            "concept_id",
            "question_id",
            "difficulty",
            "correct",
            "timestamp",
        }.issubset(columns)
    finally:
        connection.close()


def test_interaction_requires_existing_concept(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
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
                    "interaction_001",
                    "learner_001",
                    "unknown_concept",
                    "question_001",
                    0.5,
                    1,
                    1000,
                ),
            )
    finally:
        connection.close()


@pytest.mark.parametrize("difficulty", [-0.1, 1.1])
def test_interaction_rejects_invalid_difficulty(
    database,
    difficulty,
):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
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
                    "interaction_001",
                    "learner_001",
                    "concept_001",
                    "question_001",
                    difficulty,
                    1,
                    1000,
                ),
            )
    finally:
        connection.close()


def test_interaction_rejects_invalid_correctness(database):
    database.initialize()

    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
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
                    "interaction_001",
                    "learner_001",
                    "concept_001",
                    "question_001",
                    0.5,
                    2,
                    1000,
                ),
            )
    finally:
        connection.close()


def test_concept_topic_must_belong_to_its_subject(database):
    database.initialize()

    connection = database.connect()

    try:
        connection.execute(
            "INSERT INTO academic_fields (field_id, name) VALUES (?, ?)",
            ("science", "Science"),
        )
        connection.executemany(
            """
            INSERT INTO subjects (subject_id, name, field_id)
            VALUES (?, ?, ?)
            """,
            [
                ("biology", "Biology", "science"),
                ("physics", "Physics", "science"),
            ],
        )
        connection.executemany(
            """
            INSERT INTO topics (topic_id, name, subject_id)
            VALUES (?, ?, ?)
            """,
            [
                ("cells", "Cells", "biology"),
                ("mechanics", "Mechanics", "physics"),
            ],
        )

        with pytest.raises(
            sqlite3.IntegrityError,
            match="Concept topic must belong to its subject",
        ):
            connection.execute(
                """
                INSERT INTO concepts (
                    concept_id, name, subject_id, topic_id
                )
                VALUES (?, ?, ?, ?)
                """,
                ("cell_motion", "Cell Motion", "biology", "mechanics"),
            )
    finally:
        connection.close()


def test_concept_update_cannot_assign_topic_from_another_subject(database):
    database.initialize()

    connection = database.connect()

    try:
        connection.execute(
            "INSERT INTO academic_fields (field_id, name) VALUES (?, ?)",
            ("science", "Science"),
        )
        connection.executemany(
            """
            INSERT INTO subjects (subject_id, name, field_id)
            VALUES (?, ?, ?)
            """,
            [
                ("biology", "Biology", "science"),
                ("physics", "Physics", "science"),
            ],
        )
        connection.executemany(
            """
            INSERT INTO topics (topic_id, name, subject_id)
            VALUES (?, ?, ?)
            """,
            [
                ("cells", "Cells", "biology"),
                ("mechanics", "Mechanics", "physics"),
            ],
        )
        connection.execute(
            """
            INSERT INTO concepts (concept_id, name, subject_id, topic_id)
            VALUES (?, ?, ?, ?)
            """,
            ("cell_structure", "Cell Structure", "biology", "cells"),
        )

        with pytest.raises(
            sqlite3.IntegrityError,
            match="Concept topic must belong to its subject",
        ):
            connection.execute(
                "UPDATE concepts SET topic_id = ? WHERE concept_id = ?",
                ("mechanics", "cell_structure"),
            )
    finally:
        connection.close()


def test_topic_subject_cannot_change_when_concepts_use_topic(database):
    database.initialize()

    connection = database.connect()

    try:
        connection.execute(
            "INSERT INTO academic_fields (field_id, name) VALUES (?, ?)",
            ("science", "Science"),
        )
        connection.executemany(
            """
            INSERT INTO subjects (subject_id, name, field_id)
            VALUES (?, ?, ?)
            """,
            [
                ("biology", "Biology", "science"),
                ("physics", "Physics", "science"),
            ],
        )
        connection.execute(
            """
            INSERT INTO topics (topic_id, name, subject_id)
            VALUES (?, ?, ?)
            """,
            ("cells", "Cells", "biology"),
        )
        connection.execute(
            """
            INSERT INTO concepts (concept_id, name, subject_id, topic_id)
            VALUES (?, ?, ?, ?)
            """,
            ("cell_structure", "Cell Structure", "biology", "cells"),
        )

        with pytest.raises(
            sqlite3.IntegrityError,
            match="Topic subject cannot change while concepts use it",
        ):
            connection.execute(
                "UPDATE topics SET subject_id = ? WHERE topic_id = ?",
                ("physics", "cells"),
            )
    finally:
        connection.close()


def test_different_institutions_use_separate_database_files(tmp_path):
    school_a = Database(
        institution_id="school_a",
        database_directory=tmp_path,
    )
    school_b = Database(
        institution_id="school_b",
        database_directory=tmp_path,
    )

    assert school_a.database_path != school_b.database_path


def test_institution_databases_do_not_share_records(tmp_path):
    school_a = Database(
        institution_id="school_a",
        database_directory=tmp_path,
    )
    school_b = Database(
        institution_id="school_b",
        database_directory=tmp_path,
    )

    school_a.initialize()
    school_b.initialize()

    with school_a.connect() as connection:
        connection.execute(
            """
            INSERT INTO academic_fields (field_id, name)
            VALUES (?, ?)
            """,
            ("science", "Science"),
        )

    with school_b.connect() as connection:
        result = connection.execute("SELECT * FROM academic_fields").fetchall()

    assert result == []


@pytest.mark.parametrize("institution_id", [None, 5, b"school_a"])
def test_institution_id_must_be_a_string(tmp_path, institution_id):
    with pytest.raises(TypeError, match="institution_id must be a string"):
        Database(institution_id, database_directory=tmp_path)


@pytest.mark.parametrize(
    "institution_id",
    [
        " school_a",
        "school_a ",
        "school/a",
        "school\\\\a",
        "school.name",
        "a" * 65,
    ],
)
def test_institution_id_rejects_unsafe_or_noncanonical_values(
    tmp_path,
    institution_id,
):
    with pytest.raises(ValueError, match="simple identifier"):
        Database(institution_id, database_directory=tmp_path)


def test_initialize_adds_position_to_a_database_from_an_older_version(tmp_path):
    database = Database("legacy_school", database_directory=tmp_path)
    connection = sqlite3.connect(database.database_path)
    connection.executescript(
        """
        CREATE TABLE academic_fields (
            field_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE subjects (
            subject_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            field_id TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE topics (
            topic_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            parent_topic_id TEXT,
            description TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE concepts (
            concept_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            topic_id TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        );
        INSERT INTO academic_fields VALUES ('maths', 'Maths', '');
        INSERT INTO subjects VALUES ('jss1', 'JSS1', 'maths', '');
        INSERT INTO topics VALUES ('t1', 'Topic', 'jss1', NULL, '');
        INSERT INTO concepts VALUES ('b', 'Bravo', 'jss1', 't1', '');
        INSERT INTO concepts VALUES ('a', 'Alpha', 'jss1', 't1', '');
        """
    )
    connection.close()

    database.initialize()
    database.initialize()  # running it again changes nothing

    with closing(database.connect()) as connection:
        for table in ("topics", "concepts"):
            columns = [
                row["name"] for row in connection.execute(f"PRAGMA table_info({table})")
            ]
            assert columns.count("position") == 1

    concepts = ConceptRepository(database).get_by_topic("t1")

    # Old rows have no teaching order yet, so they stay in name order.
    assert [c.concept_id for c in concepts] == ["a", "b"]
    assert all(c.position == 0 for c in concepts)


def test_initialize_adds_regular_body_to_older_learning_content(tmp_path):
    database = Database("legacy_content", database_directory=tmp_path)
    connection = sqlite3.connect(database.database_path)
    connection.executescript(
        """
        CREATE TABLE learning_content (
            content_id TEXT PRIMARY KEY,
            concept_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            position INTEGER NOT NULL DEFAULT 0
        );
        INSERT INTO learning_content VALUES ('c1', 'a', 'lesson', 'T', 'B', 0);
        """
    )
    connection.close()

    database.initialize()
    database.initialize()

    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT body, regular_body FROM learning_content"
        ).fetchone()

    assert (row["body"], row["regular_body"]) == ("B", "")


def test_initialize_adds_in_evaluation_to_older_responses(tmp_path):
    database = Database("legacy_responses", database_directory=tmp_path)
    connection = sqlite3.connect(database.database_path)
    connection.executescript(
        """
        CREATE TABLE responses (
            response_id TEXT PRIMARY KEY,
            learner_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            submitted_answer TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            timestamp INTEGER NOT NULL
        );
        INSERT INTO responses VALUES ('r1', 'ana', 'q1', '5', 1, 10);
        """
    )
    connection.close()

    database.initialize()
    database.initialize()

    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT response_id, in_evaluation FROM responses"
        ).fetchone()

    # Older answers say nothing about where they were given.
    assert (row["response_id"], row["in_evaluation"]) == ("r1", None)
