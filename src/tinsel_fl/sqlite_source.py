"""Read local calibration data from a real Tinsel SQLite institution database.

Raw learner IDs and responses stay strictly inside the school node: this
module only loads them into memory for local Rasch ability updates and
clipped/noised per-question aggregate computation.
"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    InteractionRepository,
    QuestionRepository,
    SubjectRepository,
    TopicRepository,
)

from .calibration import Response
from .simulation import SimulatedWorld


@dataclass(frozen=True)
class SchoolDatabaseSnapshot:
    """Fixed-bank authored difficulties and interaction responses from one DB."""

    institution_id: str
    authored_difficulties: dict[str, float]
    responses: tuple[Response, ...]


def _connect_readonly(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite file read-only, falling back to immutable=1 on :ro mounts."""

    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        connection.execute("SELECT 1").fetchone()
        return connection
    except sqlite3.OperationalError:
        immutable_uri = f"{uri}&immutable=1"
        connection = sqlite3.connect(immutable_uri, uri=True)
        connection.row_factory = sqlite3.Row
        return connection


def load_school_data(
    institution_id: str,
    database_directory: str | Path = "data/institutions",
) -> SchoolDatabaseSnapshot:
    """Load fixed-bank question difficulties and learner interactions from SQLite."""

    db_path = Path(database_directory) / f"{institution_id}.db"

    if not db_path.exists():
        raise FileNotFoundError(f"Institution database not found: {db_path}")

    with closing(_connect_readonly(db_path)) as connection:
        question_rows = connection.execute(
            "SELECT question_id, difficulty FROM questions "
            "WHERE template_id = '' ORDER BY question_id"
        ).fetchall()
        authored = {
            str(row["question_id"]): float(row["difficulty"]) for row in question_rows
        }

        interaction_rows = connection.execute(
            "SELECT i.learner_id, i.question_id, i.correct "
            "FROM interactions i "
            "JOIN questions q ON q.question_id = i.question_id "
            "WHERE q.template_id = '' "
            "ORDER BY i.timestamp, i.interaction_id"
        ).fetchall()

    responses = tuple(
        Response(
            learner_key=f"{institution_id}/{row['learner_id']}",
            question_id=str(row["question_id"]),
            correct=bool(row["correct"]),
        )
        for row in interaction_rows
    )

    return SchoolDatabaseSnapshot(
        institution_id=institution_id,
        authored_difficulties=authored,
        responses=responses,
    )


def seed_simulated_school_dbs(
    world: SimulatedWorld,
    database_directory: str | Path,
) -> list[Path]:
    """Write a ``SimulatedWorld`` into real per-institution SQLite databases.

    Useful for end-to-end edge-sync testing and local Docker Compose demos.
    """

    db_dir = Path(database_directory)
    db_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    subject_ids = sorted({c.subject_id for c in world.concepts})
    topic_pairs = sorted({(c.topic_id, c.subject_id) for c in world.concepts})

    for school in world.schools:
        institution_id = school.spec.school_id.replace("-", "_")
        database = Database(institution_id, db_dir)
        database.initialize()

        fields_repo = AcademicFieldRepository(database)
        subjects_repo = SubjectRepository(database)
        topics_repo = TopicRepository(database)
        concepts_repo = ConceptRepository(database)
        questions_repo = QuestionRepository(database)
        interactions_repo = InteractionRepository(database)

        field_id = "mathematics"
        fields_repo.add(AcademicField(field_id=field_id, name="Mathematics"))

        for subject_id in subject_ids:
            subjects_repo.add(
                Subject(subject_id=subject_id, name=subject_id, field_id=field_id)
            )

        for topic_id, subject_id in topic_pairs:
            topics_repo.add(
                Topic(topic_id=topic_id, name=topic_id, subject_id=subject_id)
            )

        for concept in world.concepts:
            concepts_repo.add(concept)

        for question in world.questions:
            questions_repo.add(question)

        with closing(database.connect()) as connection, connection:
            for row in school.interactions:
                interactions_repo.add(row, connection=connection)

        # Checkpoint and switch to rollback journal so single-file :ro mounts
        # work cleanly without needing -wal/-shm sidecars.
        with closing(database.connect()) as connection:
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("PRAGMA journal_mode = DELETE")

        paths.append(database.database_path)

    return paths
