"""Teachers upload their lesson notes; a note becomes a topic's lesson.

Every route acts on the school of the caller's own active membership (never a
school named in the request). Teachers and school admins may upload. A
teacher may use a note only for topics of the classes they teach, and sees
only the notes they uploaded; a school admin sees and manages them all.
Nothing here calls a model: a topic still to be written is queued for the
generation worker with its note (see ``tinsel_edu.lesson_notes``).
"""

from __future__ import annotations

import base64
import binascii
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path
from pydantic import Field

from tinsel_api.curriculum_uploads import (
    MAX_BASE64_CHARACTERS,
    _require_staff,
)
from tinsel_api.dependencies import CurrentContext, get_database, get_directory
from tinsel_api.schemas import APIModel, ClassLevelOrNone
from tinsel_edu.class_levels import CLASS_LABELS
from tinsel_edu.content_jobs import ContentJob, ContentJobRepository
from tinsel_edu.lesson_notes import (
    ATTACHABLE,
    MAX_NOTE_CHARACTERS,
    LessonNote,
    LessonNoteError,
    LessonNoteRepository,
    NoteText,
    read_note,
    suggest_topics,
    topic_concepts,
    use_note,
    withdraw_note,
)
from tinsel_edu.scheme_uploads import CONFIRMED, SchemeUploadRepository

NoteId = Annotated[str, Path(min_length=1, max_length=128)]

router = APIRouter(prefix="/api/v1/school/lesson-notes", tags=["lesson notes"])


# --------------------------------------------------------------------------
# Schemas


class LessonNoteUploadRequest(APIModel):
    """A file (base64) or pasted text; exactly one of the two."""

    filename: str = Field(default="", max_length=200)
    content_base64: str | None = Field(default=None, max_length=MAX_BASE64_CHARACTERS)
    # Generous: the reader refuses notes over MAX_NOTE_CHARACTERS of text.
    text: str | None = Field(default=None, max_length=MAX_NOTE_CHARACTERS * 4)
    training_allowed: bool = False


class UseNoteRequest(APIModel):
    job_id: str = Field(min_length=1, max_length=128)
    # Put the whole note on one concept instead of sharing it out.
    concept_id: str = Field(default="", max_length=200)


class NoteConceptOut(APIModel):
    concept_id: str
    name: str
    # Lesson cards of this note the concept shows (0: Tinsel's own lessons).
    note_lessons: int


class CurriculumTopicOut(APIModel):
    job_id: str
    class_level: ClassLevelOrNone
    class_label: str
    subject: str
    term: int
    title: str
    # reused / done: has content now; queued / unsupported / failed: the
    # worker writes it around the note; running: try again later.
    content_status: str
    score: float | None = None


class LessonNoteSummary(APIModel):
    note_id: str
    title: str
    filename: str
    status: Literal["draft", "waiting", "in_use", "withdrawn"]
    class_level: ClassLevelOrNone
    subject: str
    week: int
    uploaded_at: int
    updated_at: int
    topic: CurriculumTopicOut | None


class LessonNoteResponse(LessonNoteSummary):
    paragraphs: list[str]
    training_allowed: bool
    suggestions: list[CurriculumTopicOut]
    concepts: list[NoteConceptOut]


# --------------------------------------------------------------------------
# Helpers


def _classes(context) -> tuple[str, ...]:
    return get_directory().visible_classes(
        context.account.account_id, context.institution_id
    )


def _topics(context) -> list[ContentJob]:
    """Topics of the school's confirmed curriculum the caller may use."""

    database = get_database(context.institution_id)
    confirmed = {
        upload.upload_id
        for upload in SchemeUploadRepository(database).list()
        if upload.status == CONFIRMED
    }
    classes = set(_classes(context))
    return [
        job
        for job in ContentJobRepository(database).all()
        if job.upload_id in confirmed
        and job.status in ATTACHABLE
        and job.class_level in classes
    ]


def _topic_out(job: ContentJob, score: float | None = None) -> CurriculumTopicOut:
    return CurriculumTopicOut(
        job_id=job.job_id,
        class_level=job.class_level,
        class_label=CLASS_LABELS.get(job.class_level, ""),
        subject=job.subject,
        term=job.term,
        title=job.title,
        content_status=job.status,
        score=score,
    )


def _note_text(note: LessonNote) -> NoteText:
    return NoteText(
        title=note.title,
        paragraphs=tuple(note.paragraphs),
        file_kind=note.file_kind,
        class_level=note.class_level,
        subject=note.subject,
        week=note.week,
        topic=note.topic,
    )


def _job(context, job_id: str) -> ContentJob | None:
    if not job_id:
        return None

    try:
        return ContentJobRepository(get_database(context.institution_id)).get(job_id)
    except KeyError:
        return None


def _summary_fields(note: LessonNote, context) -> dict:
    job = _job(context, note.job_id)
    return {
        "note_id": note.note_id,
        "title": note.title,
        "filename": note.filename,
        "status": note.status,
        "class_level": note.class_level,
        "subject": note.subject,
        "week": note.week,
        "uploaded_at": note.uploaded_at,
        "updated_at": note.updated_at,
        "topic": _topic_out(job) if job is not None else None,
    }


def _response(note: LessonNote, context) -> LessonNoteResponse:
    suggestions = []

    if note.status in ("draft", "withdrawn"):
        suggestions = [
            _topic_out(item.job, item.score)
            for item in suggest_topics(_note_text(note), _topics(context))
        ]

    concepts = []
    topic_id = note.topic_id

    if topic_id:
        concepts = [
            NoteConceptOut(
                concept_id=concept.concept_id,
                name=concept.name,
                note_lessons=note.concepts.get(concept.concept_id, 0),
            )
            for concept in topic_concepts(
                get_database(context.institution_id), topic_id
            )
        ]

    return LessonNoteResponse(
        **_summary_fields(note, context),
        paragraphs=note.paragraphs,
        training_allowed=note.training_allowed,
        suggestions=suggestions,
        concepts=concepts,
    )


def _notes(context) -> LessonNoteRepository:
    return LessonNoteRepository(get_database(context.institution_id))


def _get(context, note_id: str, admin: bool) -> LessonNote:
    try:
        note = _notes(context).get(note_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc

    # Teachers see only their own notes.
    if not admin and note.uploaded_by != context.account.account_id:
        raise HTTPException(status_code=404, detail="Not found")

    return note


# --------------------------------------------------------------------------
# Routes


@router.post("", response_model=LessonNoteResponse, status_code=201)
def upload_note(request: LessonNoteUploadRequest, context: CurrentContext):
    """Read a lesson note and suggest the topic it belongs to. Nothing is
    used or generated until the teacher chooses the topic."""

    _require_staff(context)

    if (request.content_base64 is None) == (request.text is None):
        raise HTTPException(
            status_code=422, detail="Send either a file or pasted text, not both"
        )

    if request.text is not None:
        data = request.text.encode("utf-8")
        filename = request.filename or "Pasted text"
        reader_name = "pasted.txt"
    else:
        try:
            data = base64.b64decode(request.content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=422, detail="The file was not sent correctly"
            ) from exc

        filename = reader_name = request.filename

    try:
        text = read_note(data, reader_name)
    except LessonNoteError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    note = _notes(context).add(
        text,
        filename=filename,
        uploaded_by=context.account.account_id,
        training_allowed=request.training_allowed,
    )
    return _response(note, context)


@router.get("", response_model=list[LessonNoteSummary])
def list_notes(context: CurrentContext):
    admin = _require_staff(context)
    return [
        LessonNoteSummary(**_summary_fields(note, context))
        for note in _notes(context).list()
        if admin or note.uploaded_by == context.account.account_id
    ]


@router.get("/topics", response_model=list[CurriculumTopicOut])
def list_topics(context: CurrentContext):
    """Every topic of the confirmed curriculum the caller may add a note to."""

    _require_staff(context)
    return [_topic_out(job) for job in _topics(context)]


@router.get("/{note_id}", response_model=LessonNoteResponse)
def get_note(note_id: NoteId, context: CurrentContext):
    admin = _require_staff(context)
    return _response(_get(context, note_id, admin), context)


@router.post("/{note_id}/use", response_model=LessonNoteResponse)
def use_lesson_note(note_id: NoteId, request: UseNoteRequest, context: CurrentContext):
    """Make the note the lesson of a topic (now, or when Tinsel writes it)."""

    admin = _require_staff(context)
    note = _get(context, note_id, admin)

    if request.job_id not in {job.job_id for job in _topics(context)}:
        raise HTTPException(
            status_code=404,
            detail="That topic isn't in your classes' confirmed curriculum",
        )

    try:
        note = use_note(
            get_database(context.institution_id),
            note.note_id,
            request.job_id,
            concept_id=request.concept_id,
        )
    except LessonNoteError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return _response(note, context)


@router.post("/{note_id}/withdraw", response_model=LessonNoteResponse)
def withdraw_lesson_note(note_id: NoteId, context: CurrentContext):
    """Take the note back; Tinsel's own lessons show again."""

    admin = _require_staff(context)
    note = _get(context, note_id, admin)

    try:
        note = withdraw_note(get_database(context.institution_id), note.note_id)
    except LessonNoteError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return _response(note, context)
