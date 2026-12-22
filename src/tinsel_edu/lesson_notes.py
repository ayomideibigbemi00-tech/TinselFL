"""Teachers' lesson notes: a school's own lessons, used alongside its
curriculum.

A teacher uploads the note they already wrote for a topic (a Word file, a PDF
with text, or pasted text). Tinsel reads it with the same reader as a scheme
of work, suggests the topic of the school's confirmed curriculum it belongs
to, and the teacher confirms. Then:

* **The topic already has content** (Tinsel's own, or written earlier): the
  note's paragraphs are shared out over the topic's concepts in teaching
  order (``assign_paragraphs``, no model), and each concept that gets some
  shows the teacher's words as its lesson instead of Tinsel's. Worked
  examples and questions stay as they are. Tinsel's lessons are hidden, not
  deleted, so withdrawing the note brings them back.
* **The topic has no content yet**: the note travels with the topic's content
  job, and the generation worker makes the note the lesson and writes only
  the missing worked examples and questions (``tools.generate.worker``).
  Because every question can then quote the teacher's own words, this works
  for any subject, not only Mathematics.

Topics without a note keep Tinsel's content. Nothing here calls a model.

Photos and scanned pages are not read yet (see docs/lesson-notes.md): the
teacher is asked to copy the text out with their phone's "copy text from
photo" feature, or to type it.
"""

from __future__ import annotations

import json
import math
import re
import time
import uuid
from collections import Counter
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass, field

from .content import LESSON
from .content_jobs import (
    DONE,
    FAILED,
    QUEUED,
    REUSED,
    RUNNING,
    UNSUPPORTED,
    ContentJob,
    ContentJobRepository,
)
from .database import Database
from .scheme_import.extract import (
    CELL_SEPARATOR,
    SchemeFileError,
    extract_text,
)
from .scheme_import.labels import (
    find_class,
    find_week,
    match_subject,
    subject_key,
)
from .scheme_import.reference import tokens

# A note is one topic's lessons; a whole term's notes in one file are too
# much to match to one topic.
MAX_NOTE_CHARACTERS = 30_000
MIN_NOTE_CHARACTERS = 80
# Longer stretches of a note are shown as several lesson cards.
MAX_LESSON_CHARACTERS = 1_500
# Note lessons sit far after Tinsel's own lessons, so a content refresh that
# adds a Tinsel lesson can never take a note lesson's place.
NOTE_POSITION_START = 10_000
MAX_SUGGESTIONS = 5

DRAFT = "draft"  # read, not used for any topic yet
WAITING = "waiting"  # its topic is waiting for the worker
IN_USE = "in_use"  # learners see it as the lesson
WITHDRAWN = "withdrawn"  # taken back; Tinsel's lessons show again
NOTE_STATUSES = (DRAFT, WAITING, IN_USE, WITHDRAWN)

PHOTO_MESSAGE = (
    "Tinsel can't read photos or scanned pages yet. On your phone, open the "
    'photo and use "copy text" (Google Lens on Android, Live Text on '
    "iPhone), then paste the text here. Or upload the Word file or type it."
)


class LessonNoteError(ValueError):
    """A note can't be read or used. The message is written for a teacher."""


# --------------------------------------------------------------------------
# Reading a note


@dataclass(frozen=True)
class NoteText:
    """What Tinsel read from a note."""

    title: str
    paragraphs: tuple[str, ...]
    file_kind: str
    class_level: str = ""
    subject: str = ""
    week: int = 0
    topic: str = ""

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)


# Header lines Nigerian lesson notes start with. The ones Tinsel uses help
# find the topic; the rest describe the class period, not the lesson, and
# are left out of what learners see.
_USED_LABELS = {
    "subject": "subject",
    "class": "class",
    "week": "week",
    "topic": "topic",
    "sub topic": "subtopic",
    "subtopic": "subtopic",
    "sub-topic": "subtopic",
    "term": "term",
}
# Words a lesson itself may use as a label ("Period: a row of the periodic
# table"), so they are dropped only in the note's header, before the lesson.
_HEADER_ONLY_LABELS = frozenset(
    {
        "date",
        "day",
        "period",
        "periods",
        "time",
        "age",
        "sex",
        "gender",
        "teacher",
        "school",
        "session",
        "reference",
        "references",
    }
)
# Never part of a lesson, wherever they appear.
_ADMIN_LABELS = frozenset(
    {
        "duration",
        "average age",
        "number in class",
        "no in class",
        "class size",
        "instructional materials",
        "instructional material",
        "teaching aids",
        "teaching aid",
        "teaching materials",
        "reference books",
        "reference materials",
        "name of teacher",
        "teacher s name",
        "name of school",
    }
)
# Lines that only say what the document is.
_TITLE_LINES = frozenset(
    {"lesson note", "lesson notes", "lesson plan", "note of lesson"}
)
_LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z.'’\s/-]{1,30}?)\s*[:|]\s*(.*)$")


def _is_heading(line: str) -> bool:
    """ "BEHAVIOURAL OBJECTIVES" or "Evaluation:", not "2/4 = 1/2"."""

    if len(line) > 60:
        return False

    if line.endswith(":"):
        return True

    return not any(ch.islower() for ch in line) and (
        sum(ch.isupper() for ch in line) >= 3
    )


def _label_key(label: str) -> str:
    return " ".join(re.sub(r"[^a-z]+", " ", label.lower()).split())


def read_note(data: bytes, filename: str = "") -> NoteText:
    """Read an uploaded note. Raises ``LessonNoteError`` with a plain reason."""

    name = filename.lower()

    if (
        data[:3] == b"\xff\xd8\xff"
        or data[:8] == b"\x89PNG\r\n\x1a\n"
        or name.endswith(
            (".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".tif", ".tiff")
        )
    ):
        raise LessonNoteError(PHOTO_MESSAGE)

    try:
        extracted = extract_text(data, filename)
    except SchemeFileError as exc:
        message = str(exc)

        if "scanned" in message.lower() or "pictures of" in message.lower():
            raise LessonNoteError(PHOTO_MESSAGE) from exc

        raise LessonNoteError(message.replace("the scheme", "the note")) from exc

    lines = extracted.lines

    if extracted.file_kind == "pdf":
        # PDF layout text splits wide gaps into table cells; in a note those
        # are mostly gaps between words.
        lines = tuple(line.replace(CELL_SEPARATOR, " ") for line in lines)

    return note_from_lines(lines, extracted.file_kind)


def note_from_lines(lines: Sequence[str], file_kind: str = "text") -> NoteText:
    """Paragraphs and header facts from a note's lines."""

    meta: dict[str, str] = {}
    paragraphs: list[list[str]] = []
    current: list[str] = []
    # True until the first line of the lesson itself.
    header = True

    def close() -> None:
        if current:
            paragraphs.append(list(current))
            current.clear()

    for raw in lines:
        line = " ".join(raw.replace("\u00a0", " ").split())

        if not line:
            close()
            continue

        if _label_key(line) in _TITLE_LINES:
            continue

        label = _LABEL.match(line)

        if label:
            key = _label_key(label.group(1))
            value = label.group(2).strip(" |:-–")

            if header and key in _USED_LABELS and value:
                meta.setdefault(_USED_LABELS[key], value)
                continue

            if key in _ADMIN_LABELS or (header and key in _HEADER_ONLY_LABELS):
                continue

        header = False

        # A heading ("BEHAVIOURAL OBJECTIVES", "Evaluation:") starts a new
        # paragraph and stays with what follows it.
        if _is_heading(line):
            close()

        current.append(line)

    close()
    texts = [
        "\n".join(paragraph)
        for paragraph in paragraphs
        if any(ch.isalnum() for ch in "".join(paragraph))
    ]
    # A heading on its own joins the paragraph after it.
    merged: list[str] = []
    pending = ""

    for text in texts:
        if "\n" not in text and _is_heading(text):
            pending = f"{pending}\n{text}" if pending else text
            continue

        merged.append(f"{pending}\n{text}" if pending else text)
        pending = ""

    if pending:
        merged.append(pending)

    total = sum(len(text) for text in merged)

    if total < MIN_NOTE_CHARACTERS:
        raise LessonNoteError(
            "Tinsel found almost no lesson text in this note. Check the file, "
            "or paste the note's text instead."
        )

    if total > MAX_NOTE_CHARACTERS:
        raise LessonNoteError(
            "This note is too long for one topic. Upload one note per topic "
            "(about 10 pages at most)."
        )

    class_label = find_class(meta.get("class", "")) if meta.get("class") else None
    week = find_week(f"Week {meta['week']}") if meta.get("week") else None
    subject = meta.get("subject", "")
    subject = match_subject(subject) or subject
    topic = meta.get("topic", "")

    if meta.get("subtopic"):
        topic = f"{topic}: {meta['subtopic']}" if topic else meta["subtopic"]

    title = topic or merged[0].splitlines()[0]
    return NoteText(
        title=title[:200],
        paragraphs=tuple(merged),
        file_kind=file_kind,
        class_level=class_label.class_level if class_label else "",
        subject=subject[:80],
        week=week[0][0] if week else 0,
        topic=topic[:200],
    )


# --------------------------------------------------------------------------
# Similarity (TF-IDF over the texts being compared, as in scheme matching)


def _vectors(texts: Sequence[str]) -> list[dict[str, float]]:
    counts = [Counter(tokens(text)) for text in texts]
    frequency: Counter[str] = Counter()

    for item in counts:
        frequency.update(item.keys())

    total = max(len(counts), 1)
    idf = {
        word: math.log((1 + total) / (1 + found)) + 1
        for word, found in frequency.items()
    }
    vectors = []

    for item in counts:
        vector = {
            word: (1 + math.log(count)) * idf[word] for word, count in item.items()
        }
        norm = math.sqrt(sum(value * value for value in vector.values()))
        vectors.append({w: v / norm for w, v in vector.items()} if norm else {})

    return vectors


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if len(left) > len(right):
        left, right = right, left

    return sum(value * right.get(word, 0.0) for word, value in left.items())


# --------------------------------------------------------------------------
# Finding the topic a note belongs to


@dataclass(frozen=True)
class TopicSuggestion:
    job: ContentJob
    score: float


# Jobs a note can be attached to. Superseded jobs were replaced by a newer
# upload, whose job is offered instead.
ATTACHABLE = (REUSED, DONE, QUEUED, UNSUPPORTED, FAILED, RUNNING)


def suggest_topics(
    note: NoteText,
    jobs: Sequence[ContentJob],
    *,
    limit: int = MAX_SUGGESTIONS,
) -> list[TopicSuggestion]:
    """The confirmed curriculum topics this note most likely belongs to,
    best first. The note's own Class, Subject and Week lines count most;
    the words of the note and the topic decide the rest."""

    candidates = [job for job in jobs if job.status in ATTACHABLE]

    if not candidates:
        return []

    heading = " ".join(filter(None, (note.topic, note.title)))
    note_text = f"{heading} {heading} {heading} {note.text}"
    topic_texts = [
        " ".join([job.title, job.title, *job.brief.get("details", [])])
        for job in candidates
    ]
    vectors = _vectors([note_text, *topic_texts])
    note_vector = vectors[0]
    note_subject = subject_key(note.subject) if note.subject else ""
    scored = []

    for job, vector in zip(candidates, vectors[1:], strict=True):
        score = _cosine(note_vector, vector)

        if note.class_level and job.class_level == note.class_level:
            score += 0.3
        elif note.class_level and job.class_level:
            score -= 0.3

        job_subject = job.brief.get("subject_key", "")

        if note_subject and job_subject == note_subject:
            score += 0.3
        elif note_subject and job_subject:
            score -= 0.3

        if note.week and note.week in (job.brief.get("weeks") or []):
            score += 0.1

        scored.append(TopicSuggestion(job, round(score, 4)))

    scored.sort(key=lambda item: (-item.score, item.job.created_at, item.job.job_id))
    return scored[:limit]


# --------------------------------------------------------------------------
# Sharing a note out over a topic's concepts


def assign_paragraphs(
    paragraphs: Sequence[str], concept_texts: Sequence[str]
) -> list[int]:
    """For each paragraph, the index of the concept it teaches.

    Paragraphs keep their order and so do concepts (teaching order), so the
    note is cut into consecutive stretches, one per concept, choosing the
    cuts that make each stretch most like its concept's name, description
    and lessons. A concept may get nothing (the note doesn't cover it); a
    paragraph like no concept stays with the stretch it is in.
    """

    if not paragraphs:
        return []

    if len(concept_texts) <= 1:
        return [0] * len(paragraphs)

    vectors = _vectors([*paragraphs, *concept_texts])
    paragraph_vectors = vectors[: len(paragraphs)]
    concept_vectors = vectors[len(paragraphs) :]
    count = len(concept_texts)
    similarity = [[_cosine(p, c) for c in concept_vectors] for p in paragraph_vectors]
    # best[i][j]: best total for paragraphs 0..i with paragraph i on concept j.
    best = [[0.0] * count for _ in paragraphs]
    came_from = [[0] * count for _ in paragraphs]

    for j in range(count):
        best[0][j] = similarity[0][j]

    for i in range(1, len(paragraphs)):
        running, running_from = -math.inf, 0

        for j in range(count):
            # Ties stay on the concept already reached (later k for equal).
            if best[i - 1][j] >= running:
                running, running_from = best[i - 1][j], j

            best[i][j] = similarity[i][j] + running
            came_from[i][j] = running_from

    last = max(range(count), key=lambda j: (best[-1][j], -j))
    assignment = [0] * len(paragraphs)

    for i in range(len(paragraphs) - 1, -1, -1):
        assignment[i] = last
        last = came_from[i][last]

    return assignment


def note_lessons(name: str, paragraphs: Sequence[str]) -> list[dict]:
    """A concept's stretch of a note as lesson cards (title and body), each
    at most about ``MAX_LESSON_CHARACTERS`` long, split between paragraphs
    (or sentences, for a very long paragraph). The teacher's words are kept
    as they are."""

    pieces: list[str] = []

    for paragraph in paragraphs:
        heading, _, rest = paragraph.partition("\n")

        if rest and _is_heading(heading):
            # Its own paragraph, so the lesson shows it on its own line.
            paragraph = f"{heading}\n\n{rest}"

        if len(paragraph) <= MAX_LESSON_CHARACTERS:
            pieces.append(paragraph)
            continue

        # Lines first, so a list keeps its line breaks; a very long line is
        # cut between sentences.
        chunk = ""

        for line in paragraph.splitlines():
            parts = (
                [line]
                if len(line) <= MAX_LESSON_CHARACTERS
                else re.split(r"(?<=[.!?])\s+", line)
            )

            for number, part in enumerate(parts):
                joiner = "\n" if number == 0 else " "

                if chunk and len(chunk) + len(part) + 1 > MAX_LESSON_CHARACTERS:
                    pieces.append(chunk)
                    chunk = part
                else:
                    chunk = f"{chunk}{joiner}{part}" if chunk else part

        if chunk:
            pieces.append(chunk)

    cards: list[str] = []

    for piece in pieces:
        if cards and len(cards[-1]) + len(piece) + 2 <= MAX_LESSON_CHARACTERS:
            cards[-1] = f"{cards[-1]}\n\n{piece}"
        else:
            cards.append(piece)

    title = f"Your teacher's notes: {name}"[:200]
    return [
        {
            "title": title if len(cards) == 1 else f"{title} ({n} of {len(cards)})",
            "body": body + "\n",
        }
        for n, body in enumerate(cards, start=1)
    ]


# --------------------------------------------------------------------------
# Storage


@dataclass
class LessonNote:
    note_id: str
    title: str
    filename: str
    file_kind: str
    paragraphs: list[str]
    class_level: str
    subject: str
    week: int
    topic: str
    status: str
    uploaded_by: str
    uploaded_at: int
    updated_at: int
    training_allowed: bool = False
    job_id: str = ""
    topic_id: str = ""
    previous_status: str = ""
    # concept ID -> how many lesson cards of the note it shows
    concepts: dict[str, int] = field(default_factory=dict)

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)


class LessonNoteRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        note: NoteText,
        *,
        filename: str,
        uploaded_by: str,
        training_allowed: bool = False,
    ) -> LessonNote:
        now = int(time.time())
        note_id = f"note_{uuid.uuid4().hex}"

        with closing(self.database.connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO lesson_notes (
                    note_id, title, filename, file_kind, paragraphs,
                    class_level, subject, week, topic, status, uploaded_by,
                    uploaded_at, updated_at, training_allowed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    note_id,
                    note.title,
                    filename[:200],
                    note.file_kind,
                    json.dumps(list(note.paragraphs)),
                    note.class_level,
                    note.subject,
                    note.week,
                    note.topic,
                    DRAFT,
                    uploaded_by,
                    now,
                    now,
                    int(training_allowed),
                ),
            )

        return self.get(note_id)

    def get(self, note_id: str) -> LessonNote:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT * FROM lesson_notes WHERE note_id = ?", (note_id,)
            ).fetchone()

            if row is None:
                raise KeyError(note_id)

            return self._from_row(connection, row)

    def list(self) -> list[LessonNote]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM lesson_notes ORDER BY uploaded_at DESC, note_id"
            ).fetchall()
            return [self._from_row(connection, row) for row in rows]

    def for_job(self, job_id: str) -> LessonNote | None:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT * FROM lesson_notes WHERE job_id = ? AND status = ?",
                (job_id, WAITING),
            ).fetchone()
            return None if row is None else self._from_row(connection, row)

    @staticmethod
    def _from_row(connection, row) -> LessonNote:
        concepts = Counter(
            r[0]
            for r in connection.execute(
                "SELECT concept_id FROM lesson_note_content "
                "WHERE note_id = ? AND active = 1",
                (row["note_id"],),
            )
        )
        return LessonNote(
            note_id=row["note_id"],
            title=row["title"],
            filename=row["filename"],
            file_kind=row["file_kind"],
            paragraphs=json.loads(row["paragraphs"]),
            class_level=row["class_level"],
            subject=row["subject"],
            week=row["week"],
            topic=row["topic"],
            status=row["status"],
            uploaded_by=row["uploaded_by"],
            uploaded_at=row["uploaded_at"],
            updated_at=row["updated_at"],
            training_allowed=bool(row["training_allowed"]),
            job_id=row["job_id"],
            topic_id=row["topic_id"],
            previous_status=row["previous_status"],
            concepts=dict(concepts),
        )

    def _set(self, connection, note_id: str, **values) -> None:
        values["updated_at"] = int(time.time())
        columns = ", ".join(f"{name} = ?" for name in values)
        connection.execute(
            f"UPDATE lesson_notes SET {columns} WHERE note_id = ?",
            (*values.values(), note_id),
        )


# --------------------------------------------------------------------------
# Using a note


def note_brief(note: LessonNote) -> dict:
    """What the generation worker is given with a topic's job."""

    return {"note_id": note.note_id, "title": note.title, "paragraphs": note.paragraphs}


def use_note(
    database: Database,
    note_id: str,
    job_id: str,
    *,
    concept_id: str = "",
) -> LessonNote:
    """Use a note for the topic of a content job.

    A topic with content gets the note as its lessons now (``concept_id``
    puts the whole note on one concept instead of sharing it out). A topic
    still to be written is queued for the worker with the note. Any note the
    topic used before is withdrawn."""

    notes = LessonNoteRepository(database)
    jobs = ContentJobRepository(database)
    note = _note(notes, note_id)

    if note.status not in (DRAFT, WITHDRAWN):
        raise LessonNoteError(
            "This note is already used for a topic. Withdraw it first."
        )

    try:
        job = jobs.get(job_id)
    except KeyError as exc:
        raise LessonNoteError("That topic is not in your school's curriculum.") from exc

    if job.status == RUNNING:
        raise LessonNoteError(
            "Tinsel is writing this topic right now. Try again in an hour."
        )

    if job.status in (REUSED, DONE) and job.topic_id:
        return _apply_to_topic(database, note, job, concept_id)

    if job.status not in (QUEUED, UNSUPPORTED, FAILED):
        raise LessonNoteError("This topic can't take a note.")

    if concept_id:
        raise LessonNoteError("This topic has no concepts yet to choose from.")

    earlier = notes.for_job(job.job_id)

    if earlier is not None:
        withdraw_note(database, earlier.note_id)
        job = jobs.get(job_id)

    with closing(database.connect()) as connection, connection:
        brief = {**job.brief, "note": note_brief(note)}
        # The drafts the worker keeps quote the note, so they may be used
        # for training only if both the scheme and the note allowed it.
        changed = connection.execute(
            "UPDATE content_jobs SET brief = ?, status = ?, attempts = 0, "
            "last_error = '', finished_at = 0, training_allowed = "
            "training_allowed * ?, created_at = CASE WHEN status = ? "
            "THEN created_at ELSE ? END WHERE job_id = ? AND status = ?",
            (
                json.dumps(brief),
                QUEUED,
                int(note.training_allowed),
                QUEUED,
                int(time.time()),
                job.job_id,
                job.status,
            ),
        ).rowcount

        if changed != 1:
            raise LessonNoteError("This topic changed just now. Try again.")

        notes._set(
            connection,
            note.note_id,
            status=WAITING,
            job_id=job.job_id,
            topic_id="",
            previous_status=job.status,
        )

    return notes.get(note.note_id)


def _note(notes: LessonNoteRepository, note_id: str) -> LessonNote:
    try:
        return notes.get(note_id)
    except KeyError as exc:
        raise LessonNoteError("That note doesn't exist.") from exc


def _apply_to_topic(
    database: Database, note: LessonNote, job: ContentJob, concept_id: str
) -> LessonNote:
    from .repositories import LearningContentRepository

    concepts = topic_concepts(database, job.topic_id)

    if not concepts:
        raise LessonNoteError("This topic has no concepts yet.")

    if concept_id and concept_id not in {c.concept_id for c in concepts}:
        raise LessonNoteError("That concept is not part of this topic.")

    with closing(database.connect()) as connection:
        tinsel_lessons = _lesson_text_by_concept(connection, concepts)

    if concept_id:
        index = [c.concept_id for c in concepts].index(concept_id)
        assignment = [index] * len(note.paragraphs)
    else:
        assignment = assign_paragraphs(
            note.paragraphs,
            [
                f"{c.name} {c.name} {c.description} {tinsel_lessons[c.concept_id]}"
                for c in concepts
            ],
        )

    # Earlier notes on any of these concepts make way for this one.
    with closing(database.connect()) as connection:
        earlier = {
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT note_id FROM lesson_note_content WHERE active = 1 "
                f"AND concept_id IN ({','.join('?' * len(concepts))})",
                [c.concept_id for c in concepts],
            )
        } - {note.note_id}

    for earlier_id in sorted(earlier):
        withdraw_note(database, earlier_id)

    # A note the worker wrote this topic around has no rows of its own: its
    # lessons are the topic's lessons, which this note now covers.
    with closing(database.connect()) as connection, connection:
        connection.execute(
            "UPDATE lesson_notes SET status = ?, updated_at = ? WHERE job_id = ? "
            "AND status = ? AND note_id != ? AND note_id NOT IN "
            "(SELECT note_id FROM lesson_note_content)",
            (WITHDRAWN, int(time.time()), job.job_id, IN_USE, note.note_id),
        )

    content_repository = LearningContentRepository(database)
    # New IDs each time, so a note withdrawn and used again never clashes
    # with its own earlier rows.
    tag = uuid.uuid4().hex[:10]
    notes = LessonNoteRepository(database)

    from .content import LearningContent

    with closing(database.connect()) as connection, connection:
        for index, concept in enumerate(concepts):
            stretch = [
                paragraph
                for paragraph, owner in zip(note.paragraphs, assignment, strict=True)
                if owner == index
            ]

            if not stretch:
                continue

            start = connection.execute(
                "SELECT COALESCE(MAX(position) + 1, ?) FROM learning_content "
                "WHERE concept_id = ? AND kind = ? AND position >= ?",
                (NOTE_POSITION_START, concept.concept_id, LESSON, NOTE_POSITION_START),
            ).fetchone()[0]

            for offset, card in enumerate(note_lessons(concept.name, stretch)):
                content_id = f"{concept.concept_id}_note_{tag}_{offset + 1}"
                content_repository.add(
                    LearningContent(
                        content_id=content_id,
                        concept_id=concept.concept_id,
                        kind=LESSON,
                        title=card["title"],
                        body=card["body"].strip(),
                        position=start + offset,
                    ),
                    connection=connection,
                )
                connection.execute(
                    "INSERT INTO lesson_note_content "
                    "(content_id, note_id, concept_id, active) VALUES (?, ?, ?, 1)",
                    (content_id, note.note_id, concept.concept_id),
                )

        notes._set(
            connection,
            note.note_id,
            status=IN_USE,
            job_id=job.job_id,
            topic_id=job.topic_id,
            previous_status="",
        )

    return notes.get(note.note_id)


def topic_concepts(database: Database, topic_id: str) -> list:
    """A topic's concepts in teaching order: every prerequisite before the
    concepts that need it (stored positions alone can be out of order in a
    school's copy), then by position."""

    from .repositories import ConceptRepository
    from .school_content import _prerequisite_first

    return _prerequisite_first(ConceptRepository(database).get_by_topic(topic_id))


def _lesson_text_by_concept(connection, concepts) -> dict[str, str]:
    """Tinsel's own lessons for each concept (not earlier notes)."""

    found = {concept.concept_id: [] for concept in concepts}

    for row in connection.execute(
        "SELECT concept_id, body FROM learning_content WHERE kind = ? "
        "AND content_id NOT IN (SELECT content_id FROM lesson_note_content) "
        f"AND concept_id IN ({','.join('?' * len(concepts))})",
        [LESSON, *found],
    ):
        found[row[0]].append(row[1])

    return {key: " ".join(bodies) for key, bodies in found.items()}


def withdraw_note(database: Database, note_id: str) -> LessonNote:
    """Take a note back. Lessons it replaced show again; a topic still
    waiting for the worker goes back to how it was before the note."""

    notes = LessonNoteRepository(database)
    note = _note(notes, note_id)

    if note.status in (DRAFT, WITHDRAWN):
        return note

    if note.status == IN_USE and not note.concepts:
        # The worker wrote this topic around the note: its lessons are the
        # topic's only lessons, so they can't be taken away.
        raise LessonNoteError(
            "Tinsel wrote this topic from your note, so the note is its "
            "lesson. Upload a new note for the topic to replace it."
        )

    with closing(database.connect()) as connection, connection:
        if note.status == WAITING:
            row = connection.execute(
                "SELECT status, brief, upload_id FROM content_jobs WHERE job_id = ?",
                (note.job_id,),
            ).fetchone()

            if row is not None and row["status"] == RUNNING:
                raise LessonNoteError(
                    "Tinsel is writing this topic with your note right now. "
                    "Try again in an hour."
                )

            if row is not None and row["status"] in (QUEUED, FAILED):
                # Still to be written: it goes back to how it was before the
                # note (a failed topic stays failed), without the note.
                brief = json.loads(row["brief"])
                brief.pop("note", None)
                back = (
                    note.previous_status or QUEUED
                    if row["status"] == QUEUED
                    else FAILED
                )
                allowed = connection.execute(
                    "SELECT training_allowed FROM scheme_uploads WHERE upload_id = ?",
                    (row["upload_id"],),
                ).fetchone()
                connection.execute(
                    "UPDATE content_jobs SET brief = ?, status = ?, finished_at = ?, "
                    "training_allowed = ? WHERE job_id = ? AND status = ?",
                    (
                        json.dumps(brief),
                        back,
                        int(time.time()) if back in (UNSUPPORTED, FAILED) else 0,
                        allowed[0] if allowed is not None else 0,
                        note.job_id,
                        row["status"],
                    ),
                )

        connection.execute(
            "UPDATE lesson_note_content SET active = 0 WHERE note_id = ?",
            (note.note_id,),
        )
        notes._set(connection, note.note_id, status=WITHDRAWN, previous_status="")

    return notes.get(note.note_id)


def mark_written(database: Database, job: ContentJob, topic_id: str) -> None:
    """The worker wrote the topic around its note: the note is now in use."""

    note = (job.brief.get("note") or {}).get("note_id")

    if not note:
        return

    with closing(database.connect()) as connection, connection:
        connection.execute(
            "UPDATE lesson_notes SET status = ?, topic_id = ?, previous_status = '', "
            "updated_at = ? WHERE note_id = ? AND status = ?",
            (IN_USE, topic_id, int(time.time()), note, WAITING),
        )


def move_waiting_notes(database: Database, moves: dict[str, str]) -> None:
    """Notes waiting with jobs a newer upload replaced follow the new jobs
    (``school_content.plan_upload`` copies the note into the new brief)."""

    with closing(database.connect()) as connection, connection:
        for old, new in moves.items():
            connection.execute(
                "UPDATE lesson_notes SET job_id = ?, updated_at = ? "
                "WHERE job_id = ? AND status = ?",
                (new, int(time.time()), old, WAITING),
            )
