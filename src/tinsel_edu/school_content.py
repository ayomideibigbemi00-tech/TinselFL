"""Put teaching content into one school's own database.

Content arrives in two ways, both as a ``Curriculum`` (the same shape the
seed uses):

* Tinsel's own NERDC topics that match a topic in the school's confirmed
  scheme of work are copied straight in, with no model involved.
* Topics written by the generation worker are checked by the curriculum
  loader and then copied in the same way.

Concepts keep their prerequisites, so the prerequisite chain a concept needs
(often from an earlier class) is copied with it; otherwise Tinsel could not
find the gaps behind a struggling learner. Anything the school already has is
left alone: copying is safe to repeat and never overwrites a learner's work.
"""

from __future__ import annotations

from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass, field, replace
from pathlib import Path

from .concepts import Concept
from .database import Database
from .repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    LearningContentRepository,
    QuestionRepository,
    SubjectRepository,
    TopicRepository,
)
from .seed import Curriculum


@dataclass
class InstallSummary:
    """What one copy added. Existing records are counted as skipped."""

    topics: list[str] = field(default_factory=list)
    concepts: int = 0
    content: int = 0
    questions: int = 0
    skipped_concepts: int = 0


def concepts_with_prerequisites(
    curriculum: Curriculum, topic_ids: Iterable[str]
) -> list[Concept]:
    """The concepts of ``topic_ids`` and every concept they rest on, in the
    curriculum's own teaching order."""

    by_id = {concept.concept_id: concept for concept in curriculum.concepts}
    wanted = set(topic_ids)
    unknown = wanted - {topic.topic_id for topic in curriculum.topics}

    if unknown:
        raise KeyError(f"Unknown topics: {', '.join(sorted(unknown))}")

    needed: set[str] = set()
    stack = [c.concept_id for c in curriculum.concepts if c.topic_id in wanted]

    while stack:
        concept_id = stack.pop()

        if concept_id in needed:
            continue

        needed.add(concept_id)
        stack.extend(
            prerequisite
            for prerequisite in by_id[concept_id].prerequisites
            if prerequisite in by_id
        )

    return [c for c in curriculum.concepts if c.concept_id in needed]


def install_topics(
    database: Database, curriculum: Curriculum, topic_ids: Iterable[str]
) -> InstallSummary:
    """Copy topics (and the prerequisite chain behind them) into a school's
    database in one transaction. Records the school already has are skipped,
    so a second copy changes nothing."""

    concepts = concepts_with_prerequisites(curriculum, topic_ids)
    topics_needed = {concept.topic_id for concept in concepts}
    topics = [t for t in curriculum.topics if t.topic_id in topics_needed]
    subjects_needed = {topic.subject_id for topic in topics}
    subjects = [s for s in curriculum.subjects if s.subject_id in subjects_needed]
    fields_needed = {subject.field_id for subject in subjects}
    fields = [f for f in curriculum.fields if f.field_id in fields_needed]
    summary = InstallSummary()
    database.initialize()

    with closing(database.connect()) as connection:

        def existing(table: str, column: str) -> set[str]:
            return {
                row[0] for row in connection.execute(f"SELECT {column} FROM {table}")
            }

        have_fields = existing("academic_fields", "field_id")
        have_subjects = existing("subjects", "subject_id")
        have_topics = existing("topics", "topic_id")
        have_concepts = existing("concepts", "concept_id")
        next_topic = _next_position(connection, "topics")
        next_concept = _next_position(connection, "concepts")
        new_concepts = [c for c in concepts if c.concept_id not in have_concepts]
        new_ids = {concept.concept_id for concept in new_concepts}
        summary.skipped_concepts = len(concepts) - len(new_concepts)

        with connection:
            for item in fields:
                if item.field_id not in have_fields:
                    AcademicFieldRepository(database).add(item, connection=connection)

            for item in subjects:
                if item.subject_id not in have_subjects:
                    SubjectRepository(database).add(item, connection=connection)

            for item in topics:
                if item.topic_id not in have_topics:
                    TopicRepository(database).add(
                        replace(item, position=next_topic), connection=connection
                    )
                    next_topic += 1
                    summary.topics.append(item.topic_id)

            # Concepts come in teaching order, which already puts every
            # prerequisite first within a bundle; sort to be sure across them.
            for item in _prerequisite_first(new_concepts):
                ConceptRepository(database).add(
                    replace(item, position=next_concept), connection=connection
                )
                next_concept += 1

            for item in curriculum.content:
                if item.concept_id in new_ids:
                    LearningContentRepository(database).add(item, connection=connection)
                    summary.content += 1

            for item in curriculum.questions:
                if item.concept_id in new_ids:
                    QuestionRepository(database).add(item, connection=connection)
                    summary.questions += 1

        summary.concepts = len(new_concepts)

    return summary


def _next_position(connection, table: str) -> int:
    return connection.execute(
        f"SELECT COALESCE(MAX(position), 0) + 1 FROM {table}"
    ).fetchone()[0]


def _prerequisite_first(concepts: list[Concept]) -> list[Concept]:
    by_id = {concept.concept_id: concept for concept in concepts}
    placed: set[str] = set()
    ordered: list[Concept] = []

    def place(concept_id: str, path: tuple[str, ...] = ()) -> None:
        if concept_id in placed or concept_id not in by_id:
            return

        if concept_id in path:
            raise ValueError(f"Prerequisite cycle at {concept_id}")

        for prerequisite in by_id[concept_id].prerequisites:
            place(prerequisite, (*path, concept_id))

        placed.add(concept_id)
        ordered.append(by_id[concept_id])

    for concept in concepts:
        place(concept.concept_id)

    return ordered


# --------------------------------------------------------------------------
# From a confirmed scheme of work to content jobs

# Subjects whose content the worker can write and Tinsel can check. Other
# subjects need different checks first (see docs/content-generation.md).
GENERATED_SUBJECTS = frozenset({"mathematics"})


@dataclass
class PlanSummary:
    reused: int = 0
    queued: int = 0
    unsupported: int = 0
    installed: InstallSummary = field(default_factory=InstallSummary)


def plan_upload(
    database: Database,
    upload,  # scheme_uploads.SchemeUpload
    reference,  # scheme_import.ClassReference
    curriculum: Curriculum,
) -> PlanSummary | None:
    """Decide what happens to every topic of a confirmed upload: copy
        Tinsel's matching content in now, queue the rest for the worker, or mark
        it as not possible yet. Runs once per upload: returns None if the upload
    already has its jobs."""

    from .content_jobs import (
        DONE,
        QUEUED,
        REUSED,
        UNSUPPORTED,
        ContentJob,
        ContentJobRepository,
        new_job_id,
        topic_key,
    )
    from .scheme_import import match_topics
    from .scheme_import.labels import subject_key

    jobs_repository = ContentJobRepository(database)

    # Safe to call again: an upload that already has its jobs is left alone.
    if jobs_repository.for_upload(upload.upload_id):
        return None

    split = upload.split
    matches = {
        (match.section, match.topic): match.reference
        for match in match_topics(split, reference)
    }
    known_topics = {topic.topic_id for topic in curriculum.topics}
    reuse_ids = sorted(
        {ref.topic_id for ref in matches.values() if ref.topic_id in known_topics}
    )
    summary = PlanSummary()
    # The same topic from an earlier upload: written already (reuse it) or
    # still waiting (the newer upload replaces that request).
    written: dict[tuple, str] = {}
    waiting: dict[tuple, list[str]] = {}

    for job in jobs_repository.all():
        key = topic_key(job.class_level, job.brief.get("subject_key", ""), job.title)

        if job.status == DONE:
            written[key] = job.topic_id
        elif job.status == QUEUED:
            waiting.setdefault(key, []).append(job)

    superseded: list[str] = []
    # A teacher's note waiting with a replaced job moves to its replacement.
    moved_notes: dict[str, str] = {}

    if reuse_ids:
        summary.installed = install_topics(database, curriculum, reuse_ids)

    jobs = []

    for section_index, section in enumerate(split.sections):
        key = subject_key(section.subject) if section.subject else ""
        titles = [topic.title for topic in section.topics]

        for topic_index, topic in enumerate(section.topics):
            match = matches.get((section_index, topic_index))

            same = topic_key(section.class_level, key, topic.title)
            replaced = []

            if match is not None and match.topic_id in known_topics:
                status, topic_id = REUSED, match.topic_id
                summary.reused += 1
            elif same in written:
                status, topic_id = REUSED, written[same]
                summary.reused += 1
            elif key in GENERATED_SUBJECTS and section.class_level:
                status, topic_id = QUEUED, ""
                summary.queued += 1
                replaced = waiting.pop(same, [])
                superseded.extend(job.job_id for job in replaced)
            else:
                status, topic_id = UNSUPPORTED, ""
                summary.unsupported += 1

            job_id = new_job_id()
            note = next(
                (job.brief["note"] for job in replaced if job.brief.get("note")), None
            )

            for job in replaced:
                moved_notes[job.job_id] = job_id

            jobs.append(
                ContentJob(
                    job_id=job_id,
                    upload_id=upload.upload_id,
                    section_index=section_index,
                    topic_index=topic_index,
                    class_level=section.class_level,
                    subject=section.subject,
                    term=section.term,
                    title=topic.title,
                    status=status,
                    topic_id=topic_id,
                    training_allowed=upload.training_allowed,
                    brief={
                        "subject_key": key,
                        "details": list(topic.details),
                        "weeks": list(topic.weeks),
                        # The rest of the term, so the worker can tell what
                        # belongs to this topic and what comes elsewhere.
                        "other_topics": [t for t in titles if t != topic.title],
                        **({"note": note} if note else {}),
                    },
                )
            )

    jobs_repository.add_many(jobs)
    jobs_repository.supersede(superseded)

    if moved_notes:
        from .lesson_notes import move_waiting_notes

        move_waiting_notes(database, moved_notes)

    return summary


def plan_waiting_uploads(database: Database, reference, curriculum: Curriculum) -> int:
    """Plan any confirmed upload that has no jobs yet (for example when the
    server stopped between confirming and planning). Returns how many."""

    from .scheme_uploads import CONFIRMED, SchemeUploadRepository

    planned = 0

    for upload in SchemeUploadRepository(database).list():
        if upload.status == CONFIRMED and plan_upload(
            database, upload, reference, curriculum
        ):
            planned += 1

    return planned


def nerdc_curriculum(root: Path | None = None) -> Curriculum:
    """Tinsel's own NERDC bundles, merged (about a second to read)."""

    from .curriculum_files import load_curricula

    root = root or Path(__file__).resolve().parents[2] / "curricula" / "nerdc"
    bundles = sorted(p for p in root.iterdir() if (p / "curriculum.toml").exists())
    return load_curricula(bundles).curriculum


# --------------------------------------------------------------------------
# Topics written by the generation worker

NERDC_ROOT = Path(__file__).resolve().parents[2] / "curricula" / "nerdc"


class GeneratedTopicError(ValueError):
    """A worker's topic that Tinsel refuses. The message says why."""


def class_bundle(class_level: str, root: Path = NERDC_ROOT) -> Path:
    """Tinsel's own Mathematics bundle for a class (``jss1`` ... ``ss3``)."""

    import tomllib

    for directory in sorted(root.iterdir()):
        path = directory / "curriculum.toml"

        if not path.exists():
            continue

        with path.open("rb") as handle:
            data = tomllib.load(handle)

        if any(s.get("class_level") == class_level for s in data.get("subjects", [])):
            return directory

    raise GeneratedTopicError(f"Tinsel has no Mathematics bundle for {class_level}")


MATHEMATICS = "mathematics"
GENERAL_QUESTION_TYPES = ("multiple_choice", "true_false")


def subject_id(class_level: str, subject_key: str) -> str:
    """The ID a generated subject gets: one per class ("jss1_english_studies")."""

    return f"{class_level}_{subject_key}"


def subject_bundle(
    root: Path, class_level: str, subject_key: str, subject_name: str
) -> Path:
    """An empty bundle under ``root`` for a subject other than Mathematics,
    with the same content standards as Tinsel's Maths bundles, so the
    loader can check a generated topic for it. Returns its directory."""

    import json
    import re

    if not re.fullmatch(r"[a-z0-9_]+", subject_key) or subject_key == MATHEMATICS:
        raise GeneratedTopicError(f"Not a subject Tinsel can write: {subject_key!r}")

    if not re.fullmatch(r"(jss|ss)[1-3]", class_level):
        raise GeneratedTopicError(f"Not a class Tinsel knows: {class_level!r}")

    name = subject_name.strip() or subject_key.replace("_", " ").title()
    directory = root / f"{class_level}-{subject_key.replace('_', '-')}"
    (directory / "topics").mkdir(parents=True, exist_ok=True)
    text = "\n".join(
        [
            "[curriculum]",
            f"id = {json.dumps(f'generated_{class_level}_{subject_key}')}",
            f"name = {json.dumps(f'{class_level.upper()} {name}')}",
            'status = "draft"',
            "",
            "[standards]",
            "min_worked_examples = 10",
            "min_questions = 15",
            "increasing_difficulty = true",
            "",
            "[[fields]]",
            f"id = {json.dumps(subject_key)}",
            f"name = {json.dumps(name)}",
            "",
            "[[subjects]]",
            f"id = {json.dumps(subject_id(class_level, subject_key))}",
            f"name = {json.dumps(f'{class_level.upper()} {name}')}",
            f"field = {json.dumps(subject_key)}",
            f"class_level = {json.dumps(class_level)}",
            "",
        ]
    )
    (directory / "curriculum.toml").write_text(text, encoding="utf-8")
    return directory


def install_generated_topic(
    database: Database,
    class_level: str,
    id_prefix: str,
    topic_toml: str,
    *,
    root: Path = NERDC_ROOT,
    subject_key: str = MATHEMATICS,
    subject_name: str = "",
) -> InstallSummary:
    """Check a worker's topic with the same loader the seed uses (answer
    checks, content standards, prerequisites) inside a copy of Tinsel's
    bundles (Mathematics) or a bundle of its own (other subjects), then copy
    it into the school. Every ID it introduces must start with ``id_prefix``
    (unique to the job), so it can never replace or merge with anything
    that exists. Other subjects may only hold multiple choice and true/false
    questions, since their answers cannot be computed."""

    import shutil
    import tempfile
    import tomllib

    from .curriculum_files import CurriculumFileError, load_curricula

    try:
        data = tomllib.loads(topic_toml)
        topic_id = data["topic"]["id"]
        concept_ids = [concept["id"] for concept in data["concepts"]]
    except (tomllib.TOMLDecodeError, KeyError, TypeError) as exc:
        raise GeneratedTopicError(f"The topic file is not readable: {exc}") from exc

    for item in (topic_id, *concept_ids):
        if not isinstance(item, str) or not item.startswith(id_prefix):
            raise GeneratedTopicError(f"{item!r} is not one of this job's IDs")

    if not concept_ids:
        raise GeneratedTopicError("The topic has no concepts")

    if subject_key != MATHEMATICS:
        _check_general_questions(data)

    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / "bundles"

        if subject_key == MATHEMATICS:
            shutil.copytree(root, copy)
            bundle = class_bundle(class_level, copy)
        else:
            bundle = subject_bundle(copy, class_level, subject_key, subject_name)

        (bundle / "topics" / f"99-{topic_id}.toml").write_text(
            topic_toml, encoding="utf-8"
        )

        try:
            curriculum = load_curricula([bundle]).curriculum
        except (CurriculumFileError, ValueError) as exc:
            raise GeneratedTopicError(f"Tinsel's checks refused it: {exc}") from exc

    topic = next(t for t in curriculum.topics if t.topic_id == topic_id)
    subject = next(s for s in curriculum.subjects if s.subject_id == topic.subject_id)

    if subject.class_level != class_level:
        raise GeneratedTopicError("The topic is filed under the wrong class")

    with closing(database.connect()) as connection:
        taken = (
            connection.execute(
                "SELECT COUNT(*) FROM topics WHERE topic_id = ?", (topic_id,)
            ).fetchone()[0]
            + connection.execute(
                f"SELECT COUNT(*) FROM concepts WHERE concept_id IN "
                f"({','.join('?' * len(concept_ids))})",
                concept_ids,
            ).fetchone()[0]
        )

    if taken:
        raise GeneratedTopicError("This school already has a topic with these IDs")

    return install_topics(database, curriculum, [topic_id])


def _check_general_questions(data: dict) -> None:
    """Questions whose answers cannot be computed must be graded by choice:
    multiple choice with the answer among the options, or true/false."""

    for concept in data.get("concepts", []):
        for number, question in enumerate(concept.get("questions", []), start=1):
            kind = question.get("type")
            answer = question.get("answer")
            where = f"{concept.get('id')} question {number}"

            if kind not in GENERAL_QUESTION_TYPES:
                raise GeneratedTopicError(
                    f"{where}: only multiple choice and true/false are allowed"
                )

            if kind == "multiple_choice" and answer not in question.get("options", []):
                raise GeneratedTopicError(f"{where}: the answer is not an option")

            if kind == "true_false" and answer not in ("True", "False"):
                raise GeneratedTopicError(f"{where}: the answer must be True or False")
