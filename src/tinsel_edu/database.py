"""Manage institution-specific SQLite database connections and schemas."""

import re
import sqlite3
from pathlib import Path

from .class_levels import infer_class_level
from .upgrade_snapshots import snapshot_before_upgrade


class Database:
    """Manage a SQLite database for one institution."""

    def __init__(
        self,
        institution_id: str,
        database_directory: str | Path = "data/institutions",
    ) -> None:
        if not isinstance(institution_id, str):
            raise TypeError("institution_id must be a string")

        if not institution_id.strip():
            raise ValueError("institution_id cannot be empty")

        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", institution_id) is None:
            raise ValueError(
                "institution_id must be a simple identifier containing only "
                "letters, numbers, underscores, and hyphens"
            )

        self.institution_id = institution_id
        self.database_directory = Path(database_directory)

        self.database_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.database_path = self.database_directory / f"{institution_id}.db"

    def connect(self) -> sqlite3.Connection:
        """Open a database connection with foreign keys enabled."""

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")

        return connection

    def initialize(self) -> None:
        """Create the institution's educational database schema."""

        connection = self.connect()

        try:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS academic_fields (
                    field_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS subjects (
                    subject_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    field_id TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    class_level TEXT NOT NULL DEFAULT ''
                        CHECK (class_level IN (
                            '', 'jss1', 'jss2', 'jss3', 'ss1', 'ss2', 'ss3'
                        )),

                    FOREIGN KEY (field_id)
                        REFERENCES academic_fields(field_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS topics (
                    topic_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    subject_id TEXT NOT NULL,
                    parent_topic_id TEXT,
                    description TEXT NOT NULL DEFAULT '',
                    position INTEGER NOT NULL DEFAULT 0
                        CHECK (position >= 0),

                    FOREIGN KEY (subject_id)
                        REFERENCES subjects(subject_id)
                        ON DELETE RESTRICT,

                    FOREIGN KEY (parent_topic_id)
                        REFERENCES topics(topic_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS concepts (
                    concept_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    subject_id TEXT NOT NULL,
                    topic_id TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    position INTEGER NOT NULL DEFAULT 0
                        CHECK (position >= 0),

                    FOREIGN KEY (subject_id)
                        REFERENCES subjects(subject_id)
                        ON DELETE RESTRICT,

                    FOREIGN KEY (topic_id)
                        REFERENCES topics(topic_id)
                        ON DELETE RESTRICT
                );

                CREATE TRIGGER IF NOT EXISTS validate_topic_subject_update
                BEFORE UPDATE OF subject_id ON topics
                WHEN EXISTS (
                    SELECT 1
                    FROM concepts
                    WHERE topic_id = OLD.topic_id
                      AND subject_id != NEW.subject_id
                )
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Topic subject cannot change while concepts use it'
                    );
                END;

                CREATE TRIGGER IF NOT EXISTS validate_concept_topic_subject_insert
                BEFORE INSERT ON concepts
                WHEN EXISTS (
                    SELECT 1
                    FROM topics
                    WHERE topic_id = NEW.topic_id
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM topics
                    WHERE topic_id = NEW.topic_id
                      AND subject_id = NEW.subject_id
                )
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Concept topic must belong to its subject'
                    );
                END;

                CREATE TRIGGER IF NOT EXISTS validate_concept_topic_subject_update
                BEFORE UPDATE OF subject_id, topic_id ON concepts
                WHEN EXISTS (
                    SELECT 1
                    FROM topics
                    WHERE topic_id = NEW.topic_id
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM topics
                    WHERE topic_id = NEW.topic_id
                      AND subject_id = NEW.subject_id
                )
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Concept topic must belong to its subject'
                    );
                END;

                CREATE TABLE IF NOT EXISTS concept_prerequisites (
                    concept_id TEXT NOT NULL,
                    prerequisite_id TEXT NOT NULL,

                    PRIMARY KEY (concept_id, prerequisite_id),

                    CHECK (concept_id != prerequisite_id),

                    FOREIGN KEY (concept_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT,

                    FOREIGN KEY (prerequisite_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS questions (
                    question_id TEXT PRIMARY KEY,
                    concept_id TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    difficulty REAL NOT NULL
                        CHECK (difficulty BETWEEN 0.0 AND 1.0),
                    question_type TEXT NOT NULL
                        CHECK (
                            question_type IN (
                                'multiple_choice',
                                'short_answer',
                                'true_false'
                            )
                        ),
                    options TEXT NOT NULL DEFAULT '[]',
                    correct_answer TEXT NOT NULL DEFAULT '',
                    working TEXT NOT NULL DEFAULT '',
                    working_regular TEXT NOT NULL DEFAULT '',
                    -- Set for a question made from a template for one learner
                    -- (stored when it is answered); '' for the fixed bank.
                    template_id TEXT NOT NULL DEFAULT '',

                    FOREIGN KEY (concept_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT
                );

                -- Question templates: a question pattern whose numbers are
                -- chosen fresh for each learner; spec is the template as JSON
                -- (see tinsel_edu.question_templates).
                CREATE TABLE IF NOT EXISTS question_templates (
                    template_id TEXT PRIMARY KEY,
                    concept_id TEXT NOT NULL,
                    difficulty REAL NOT NULL
                        CHECK (difficulty BETWEEN 0.0 AND 1.0),
                    question_type TEXT NOT NULL,
                    spec TEXT NOT NULL,

                    FOREIGN KEY (concept_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS responses (
                    response_id TEXT PRIMARY KEY,
                    learner_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    submitted_answer TEXT NOT NULL,
                    is_correct INTEGER NOT NULL
                        CHECK (is_correct IN (0, 1)),
                    timestamp INTEGER NOT NULL
                        CHECK (timestamp >= 0),
                    in_evaluation INTEGER
                        CHECK (in_evaluation IN (0, 1)),

                    FOREIGN KEY (question_id)
                        REFERENCES questions(question_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS interactions (
                    interaction_id TEXT PRIMARY KEY,
                    learner_id TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    difficulty REAL NOT NULL
                        CHECK (difficulty BETWEEN 0.0 AND 1.0),
                    correct INTEGER NOT NULL
                        CHECK (correct IN (0, 1)),
                    timestamp INTEGER NOT NULL
                        CHECK (timestamp >= 0),

                    FOREIGN KEY (concept_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT,

                    FOREIGN KEY (question_id)
                        REFERENCES questions(question_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS learning_content (
                    content_id TEXT PRIMARY KEY,
                    concept_id TEXT NOT NULL,
                    kind TEXT NOT NULL
                        CHECK (kind IN ('lesson', 'worked_example')),
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    position INTEGER NOT NULL DEFAULT 0
                        CHECK (position >= 0),
                    regular_body TEXT NOT NULL DEFAULT '',

                    UNIQUE (concept_id, kind, position),

                    FOREIGN KEY (concept_id)
                        REFERENCES concepts(concept_id)
                        ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS content_completions (
                    completion_id TEXT PRIMARY KEY,
                    learner_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    timestamp INTEGER NOT NULL
                        CHECK (timestamp >= 0),

                    FOREIGN KEY (content_id)
                        REFERENCES learning_content(content_id)
                        ON DELETE RESTRICT
                );

                -- A school's uploaded schemes of work and their split into
                -- classes, kept in the school's own database only. The file
                -- itself is not kept, only its extracted text.
                CREATE TABLE IF NOT EXISTS scheme_uploads (
                    upload_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL DEFAULT '',
                    file_kind TEXT NOT NULL
                        CHECK (file_kind IN ('docx', 'pdf', 'text')),
                    uploaded_by TEXT NOT NULL,
                    uploaded_at INTEGER NOT NULL CHECK (uploaded_at >= 0),
                    status TEXT NOT NULL DEFAULT 'draft'
                        CHECK (status IN ('draft', 'confirmed')),
                    training_allowed INTEGER NOT NULL DEFAULT 0
                        CHECK (training_allowed IN (0, 1)),
                    text_lines TEXT NOT NULL,
                    split TEXT NOT NULL,
                    confirmed_by TEXT NOT NULL DEFAULT '',
                    confirmed_at INTEGER NOT NULL DEFAULT 0
                );

                -- What happens to each topic of a confirmed scheme of work:
                -- reused from Tinsel's own content, queued for the generation
                -- worker, written by it, or not possible yet (unsupported).
                CREATE TABLE IF NOT EXISTS content_jobs (
                    job_id TEXT PRIMARY KEY,
                    upload_id TEXT NOT NULL,
                    section_index INTEGER NOT NULL,
                    topic_index INTEGER NOT NULL,
                    class_level TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    term INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL,
                    brief TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL CHECK (status IN (
                        'reused', 'queued', 'running', 'done', 'failed',
                        'unsupported', 'superseded'
                    )),
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT NOT NULL DEFAULT '',
                    topic_id TEXT NOT NULL DEFAULT '',
                    training_allowed INTEGER NOT NULL DEFAULT 0
                        CHECK (training_allowed IN (0, 1)),
                    created_at INTEGER NOT NULL,
                    claimed_at INTEGER NOT NULL DEFAULT 0,
                    finished_at INTEGER NOT NULL DEFAULT 0,

                    UNIQUE (upload_id, section_index, topic_index)
                );

                CREATE INDEX IF NOT EXISTS idx_content_jobs_status
                    ON content_jobs(status);

                -- Every draft, check result and review decision the worker
                -- made for a job (training data for Tinsel's own model; used
                -- for training only when the upload allowed it).
                CREATE TABLE IF NOT EXISTS content_job_logs (
                    log_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL,
                    records TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );

                -- Teachers' lesson notes (tinsel_edu.lesson_notes). The text
                -- is kept, not the file. A note in use shows as its concepts'
                -- lessons through lesson_note_content; Tinsel's own lessons
                -- for those concepts are hidden, never deleted.
                CREATE TABLE IF NOT EXISTS lesson_notes (
                    note_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    filename TEXT NOT NULL DEFAULT '',
                    file_kind TEXT NOT NULL
                        CHECK (file_kind IN ('docx', 'pdf', 'text')),
                    paragraphs TEXT NOT NULL,
                    class_level TEXT NOT NULL DEFAULT '',
                    subject TEXT NOT NULL DEFAULT '',
                    week INTEGER NOT NULL DEFAULT 0,
                    topic TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL CHECK (status IN (
                        'draft', 'waiting', 'in_use', 'withdrawn'
                    )),
                    job_id TEXT NOT NULL DEFAULT '',
                    topic_id TEXT NOT NULL DEFAULT '',
                    previous_status TEXT NOT NULL DEFAULT '',
                    uploaded_by TEXT NOT NULL,
                    uploaded_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL,
                    training_allowed INTEGER NOT NULL DEFAULT 0
                        CHECK (training_allowed IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS lesson_note_content (
                    content_id TEXT PRIMARY KEY,
                    note_id TEXT NOT NULL,
                    concept_id TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
                );

                CREATE INDEX IF NOT EXISTS idx_lesson_note_content_concept
                    ON lesson_note_content(concept_id, active);

                CREATE INDEX IF NOT EXISTS idx_lesson_note_content_note
                    ON lesson_note_content(note_id);

                -- Learners flag a question they think is wrong or unclear.
                -- What they saw is copied in (prompt, options, answer), so
                -- the report still makes sense after the question changes,
                -- and for template questions that were never stored.
                CREATE TABLE IF NOT EXISTS question_reports (
                    report_id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    template_id TEXT NOT NULL DEFAULT '',
                    concept_id TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    options TEXT NOT NULL DEFAULT '[]',
                    correct_answer TEXT NOT NULL DEFAULT '',
                    submitted_answer TEXT NOT NULL DEFAULT '',
                    learner_id TEXT NOT NULL,
                    class_level TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL CHECK (reason IN (
                        'answer', 'unclear', 'display', 'other'
                    )),
                    note TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN (
                        'open', 'fixed', 'dismissed'
                    )),
                    created_at INTEGER NOT NULL CHECK (created_at >= 0),
                    closed_by TEXT NOT NULL DEFAULT '',
                    closed_at INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_question_reports_status
                    ON question_reports(status, created_at);

                -- Who viewed or changed a student's record (audit_log.py).
                -- Entries can be added, never changed or removed.
                CREATE TABLE IF NOT EXISTS audit_log (
                    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    occurred_at INTEGER NOT NULL CHECK (occurred_at >= 0),
                    actor_id TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    action TEXT NOT NULL,
                    student_membership_id TEXT NOT NULL DEFAULT '',
                    class_level TEXT NOT NULL DEFAULT ''
                );

                CREATE INDEX IF NOT EXISTS idx_audit_log_student
                    ON audit_log(student_membership_id, entry_id);

                CREATE TRIGGER IF NOT EXISTS audit_log_no_update
                BEFORE UPDATE ON audit_log
                BEGIN
                    SELECT RAISE(ABORT, 'The audit log cannot be changed');
                END;

                CREATE TRIGGER IF NOT EXISTS audit_log_no_delete
                BEFORE DELETE ON audit_log
                BEGIN
                    SELECT RAISE(ABORT, 'The audit log cannot be changed');
                END;

                CREATE INDEX IF NOT EXISTS idx_subjects_field
                    ON subjects(field_id);

                CREATE INDEX IF NOT EXISTS idx_topics_subject
                    ON topics(subject_id);

                CREATE INDEX IF NOT EXISTS idx_topics_parent
                    ON topics(parent_topic_id);

                CREATE INDEX IF NOT EXISTS idx_concepts_subject
                    ON concepts(subject_id);

                CREATE INDEX IF NOT EXISTS idx_concepts_topic
                    ON concepts(topic_id);

                CREATE INDEX IF NOT EXISTS idx_prerequisites_concept
                    ON concept_prerequisites(concept_id);

                CREATE INDEX IF NOT EXISTS idx_questions_concept
                    ON questions(concept_id);

                CREATE INDEX IF NOT EXISTS idx_responses_learner
                    ON responses(learner_id);

                CREATE INDEX IF NOT EXISTS idx_responses_question
                    ON responses(question_id);

                CREATE INDEX IF NOT EXISTS idx_interactions_learner
                    ON interactions(learner_id);

                CREATE INDEX IF NOT EXISTS idx_interactions_concept
                    ON interactions(concept_id);

                CREATE INDEX IF NOT EXISTS idx_interactions_timestamp
                    ON interactions(timestamp);

                CREATE INDEX IF NOT EXISTS idx_learning_content_concept
                    ON learning_content(concept_id);

                CREATE INDEX IF NOT EXISTS idx_content_completions_learner
                    ON content_completions(learner_id);
                """
            )

            _add_missing_columns(connection, self.database_path)

            with connection:
                connection.executescript(
                    """
                    CREATE INDEX IF NOT EXISTS idx_questions_template
                        ON questions(template_id);

                    CREATE INDEX IF NOT EXISTS idx_question_templates_concept
                        ON question_templates(concept_id);
                    """
                )

        finally:
            connection.close()


# Columns added after the first release. CREATE TABLE IF NOT EXISTS leaves an
# existing table as it is, so older databases get these with ALTER TABLE.
_CLASS_LEVEL_COLUMN = (
    "TEXT NOT NULL DEFAULT '' CHECK (class_level IN "
    "('', 'jss1', 'jss2', 'jss3', 'ss1', 'ss2', 'ss3'))"
)

_LATER_COLUMNS = {
    "subjects": {
        "class_level": _CLASS_LEVEL_COLUMN,
    },
    "topics": {
        "position": "INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0)",
    },
    "concepts": {
        "position": "INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0)",
    },
    "learning_content": {
        "regular_body": "TEXT NOT NULL DEFAULT ''",
    },
    "responses": {
        # NULL for answers stored before evaluations were told apart.
        "in_evaluation": "INTEGER CHECK (in_evaluation IN (0, 1))",
    },
    "questions": {
        "working": "TEXT NOT NULL DEFAULT ''",
        "working_regular": "TEXT NOT NULL DEFAULT ''",
        "template_id": "TEXT NOT NULL DEFAULT ''",
    },
}


def _add_missing_columns(connection: sqlite3.Connection, database_path: Path) -> None:
    """Add columns that databases created by older versions do not have.

    The database is copied aside first (``upgrade_snapshots``), but only when
    a column is actually missing.
    """

    missing = []

    for table, columns in _LATER_COLUMNS.items():
        existing = {
            row["name"] for row in connection.execute(f"PRAGMA table_info({table})")
        }
        missing.extend(
            (table, name, definition)
            for name, definition in columns.items()
            if name not in existing
        )

    if not missing:
        return

    snapshot_before_upgrade(database_path)

    with connection:
        for table, name, definition in missing:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")

            if (table, name) == ("subjects", "class_level"):
                _backfill_class_levels(connection)


def _backfill_class_levels(connection: sqlite3.Connection) -> None:
    """Give subjects seeded before classes were stored their class.

    Only subject IDs that name a class (``jss1_...`` to ``sss3_...``) are
    filled in; everything else stays unclassed.
    """

    rows = connection.execute("SELECT subject_id FROM subjects").fetchall()

    for row in rows:
        class_level = infer_class_level(row["subject_id"])

        if class_level:
            connection.execute(
                "UPDATE subjects SET class_level = ? WHERE subject_id = ?",
                (class_level, row["subject_id"]),
            )
