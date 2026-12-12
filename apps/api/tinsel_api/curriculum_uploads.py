"""School admins upload their scheme of work and confirm how it was split.

Every route acts on the school of the caller's own active membership (never a
school named in the request). School admins upload, correct and confirm;
teachers can only read confirmed uploads. Uploads are
stored in that school's database only. Nothing here calls a model.
"""

from __future__ import annotations

import base64
import binascii
import logging
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path
from pydantic import Field, field_validator

from tinsel_api.dependencies import CurrentContext, get_database
from tinsel_api.schemas import APIModel, ClassLevel, ClassLevelOrNone
from tinsel_edu.class_levels import CLASS_LABELS
from tinsel_edu.content_jobs import ContentJobRepository
from tinsel_edu.directory import SCHOOL_ADMIN, TEACHER
from tinsel_edu.scheme_import import (
    ClassReference,
    SchemeFileError,
    default_reference,
    match_topics,
    read_scheme,
)
from tinsel_edu.scheme_import.edits import SchemeEditError, SectionEdit, apply_edits
from tinsel_edu.scheme_import.extract import MAX_UPLOAD_BYTES
from tinsel_edu.scheme_uploads import (
    CONFIRMED,
    SchemeUpload,
    SchemeUploadError,
    SchemeUploadRepository,
)
from tinsel_edu.school_content import nerdc_curriculum, plan_upload
from tinsel_edu.seed import Curriculum

LOGGER = logging.getLogger(__name__)

# Base64 makes a file about a third larger.
MAX_BASE64_CHARACTERS = MAX_UPLOAD_BYTES * 4 // 3 + 8
MAX_PASTED_CHARACTERS = 2_000_000

UploadId = Annotated[str, Path(min_length=1, max_length=128)]

router = APIRouter(prefix="/api/v1/school/curriculum", tags=["curriculum upload"])


@lru_cache(maxsize=1)
def get_reference() -> ClassReference:
    """Tinsel's NERDC topics, read once per process."""

    return default_reference()


@lru_cache(maxsize=1)
def get_curriculum() -> Curriculum:
    """Tinsel's own NERDC content, to copy matching topics into a school."""

    return nerdc_curriculum()


# --------------------------------------------------------------------------
# Schemas


class SchemeUploadRequest(APIModel):
    """A file (base64) or pasted text; exactly one of the two."""

    filename: str = Field(default="", max_length=200)
    content_base64: str | None = Field(default=None, max_length=MAX_BASE64_CHARACTERS)
    text: str | None = Field(default=None, max_length=MAX_PASTED_CHARACTERS)
    training_allowed: bool = False


class SchemeTopicOut(APIModel):
    title: str
    details: list[str]
    weeks: list[int]
    line: int
    # Tinsel's own topic with the same content, if there is one to reuse.
    reuse_topic_id: str = ""
    reuse_topic_name: str = ""
    # After confirming: reused, queued, running, done, failed or unsupported.
    content_status: str = ""


class SchemeBreakOut(APIModel):
    text: str
    weeks: list[int]


class SchemeSectionOut(APIModel):
    index: int
    label: str
    class_level: ClassLevelOrNone
    class_label: str
    class_source: Literal["label", "guessed", "missing", "chosen"]
    class_note: str
    subject: str
    subject_known: bool
    term: int
    line: int
    topics: list[SchemeTopicOut]
    breaks: list[SchemeBreakOut]


class SchemeIssueOut(APIModel):
    level: Literal["must_fix", "check", "note"]
    code: str
    message: str
    section: int | None
    line: int | None


class SkippedLineOut(APIModel):
    line: int
    text: str


class SchemeUploadSummary(APIModel):
    upload_id: str
    filename: str
    file_kind: str
    status: Literal["draft", "confirmed"]
    uploaded_at: int
    classes: list[ClassLevel]
    sections: int
    topics: int
    must_fix: int


class SchemeUploadResponse(SchemeUploadSummary):
    training_allowed: bool
    can_confirm: bool
    confirmed_at: int
    section_list: list[SchemeSectionOut]
    issues: list[SchemeIssueOut]
    skipped: list[SkippedLineOut]


class SectionEditIn(APIModel):
    section: int = Field(ge=0, le=10_000)
    class_level: ClassLevel | None = None
    subject: str | None = Field(default=None, max_length=80)
    term: int | None = Field(default=None, ge=0, le=3)
    drop: bool = False
    drop_topics: list[int] = Field(default_factory=list, max_length=500)
    rename_topics: dict[int, str] = Field(default_factory=dict, max_length=500)

    @field_validator("rename_topics")
    @classmethod
    def short_titles(cls, value: dict[int, str]) -> dict[int, str]:
        if any(len(title) > 200 for title in value.values()):
            raise ValueError("A topic title can be at most 200 characters")

        return value


class SchemeEditsRequest(APIModel):
    edits: list[SectionEditIn] = Field(min_length=1, max_length=500)


# --------------------------------------------------------------------------
# Helpers


def _require_school_admin(context) -> None:
    if context.membership.role != SCHOOL_ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Only a school admin of this school can do this",
        )


def _require_staff(context) -> bool:
    """School admins and teachers may read. Returns True for a school admin."""

    if context.membership.role == SCHOOL_ADMIN:
        return True

    if context.membership.role == TEACHER:
        return False

    raise HTTPException(
        status_code=403,
        detail="Only teachers and school admins of this school can see this",
    )


def _uploads(context) -> SchemeUploadRepository:
    return SchemeUploadRepository(get_database(context.institution_id))


def _get(uploads: SchemeUploadRepository, upload_id: str) -> SchemeUpload:
    try:
        return uploads.get(upload_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc


def _summary_fields(upload: SchemeUpload) -> dict:
    split = upload.split
    return {
        "upload_id": upload.upload_id,
        "filename": upload.filename,
        "file_kind": upload.file_kind,
        "status": upload.status,
        "uploaded_at": upload.uploaded_at,
        "classes": split.classes(),
        "sections": len(split.sections),
        "topics": sum(len(section.topics) for section in split.sections),
        "must_fix": sum(1 for issue in split.issues if issue.level == "must_fix"),
    }


def _summary(upload: SchemeUpload) -> SchemeUploadSummary:
    return SchemeUploadSummary(**_summary_fields(upload))


def _response(upload: SchemeUpload, context) -> SchemeUploadResponse:
    split = upload.split
    statuses = {
        (job.section_index, job.topic_index): job.status
        for job in ContentJobRepository(
            get_database(context.institution_id)
        ).for_upload(upload.upload_id)
    }
    reuse = {
        (match.section, match.topic): match.reference
        for match in match_topics(split, get_reference())
    }

    return SchemeUploadResponse(
        **_summary_fields(upload),
        training_allowed=upload.training_allowed,
        can_confirm=upload.status == "draft"
        and split.can_confirm
        and bool(split.sections),
        confirmed_at=upload.confirmed_at,
        section_list=[
            SchemeSectionOut(
                index=index,
                label=section.label,
                class_level=section.class_level,
                class_label=CLASS_LABELS.get(section.class_level, ""),
                class_source=section.class_source,
                class_note=section.class_note,
                subject=section.subject,
                subject_known=section.subject_known,
                term=section.term,
                line=section.line,
                topics=[
                    SchemeTopicOut(
                        title=topic.title,
                        details=topic.details,
                        weeks=list(topic.weeks),
                        line=topic.line,
                        reuse_topic_id=reuse[(index, position)].topic_id
                        if (index, position) in reuse
                        else "",
                        reuse_topic_name=reuse[(index, position)].name
                        if (index, position) in reuse
                        else "",
                        content_status=statuses.get((index, position), ""),
                    )
                    for position, topic in enumerate(section.topics)
                ],
                breaks=[
                    SchemeBreakOut(text=item.text, weeks=list(item.weeks))
                    for item in section.breaks
                ],
            )
            for index, section in enumerate(split.sections)
        ],
        issues=[
            SchemeIssueOut(
                level=issue.level,
                code=issue.code,
                message=issue.message,
                section=issue.section,
                line=issue.line,
            )
            for issue in split.issues
        ],
        skipped=[SkippedLineOut(line=line, text=text) for line, text in split.skipped],
    )


# --------------------------------------------------------------------------
# Routes


@router.post("/uploads", response_model=SchemeUploadResponse, status_code=201)
def upload_scheme(request: SchemeUploadRequest, context: CurrentContext):
    """Read a scheme of work and split it. Nothing is generated yet."""

    _require_school_admin(context)

    if (request.content_base64 is None) == (request.text is None):
        raise HTTPException(
            status_code=422, detail="Send either a file or pasted text, not both"
        )

    if request.text is not None:
        data = request.text.encode("utf-8")
        filename = request.filename or "Pasted text"
    else:
        try:
            data = base64.b64decode(request.content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise HTTPException(
                status_code=422, detail="The file was not sent correctly"
            ) from exc

        filename = request.filename

    try:
        extracted, split = read_scheme(
            data,
            "pasted.txt" if request.text is not None else filename,
            get_reference(),
        )
    except SchemeFileError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    upload = _uploads(context).add(
        filename=filename,
        file_kind=extracted.file_kind,
        uploaded_by=context.account.account_id,
        training_allowed=request.training_allowed,
        lines=extracted.lines,
        split=split,
    )
    return _response(upload, context)


@router.get("/uploads", response_model=list[SchemeUploadSummary])
def list_uploads(context: CurrentContext):
    admin = _require_staff(context)
    return [
        _summary(upload)
        for upload in _uploads(context).list()
        if admin or upload.status == CONFIRMED
    ]


@router.get("/uploads/{upload_id}", response_model=SchemeUploadResponse)
def get_upload(upload_id: UploadId, context: CurrentContext):
    admin = _require_staff(context)
    upload = _get(_uploads(context), upload_id)

    # Teachers see only what the school admin has confirmed.
    if not admin and upload.status != CONFIRMED:
        raise HTTPException(status_code=404, detail="Not found")

    return _response(upload, context)


@router.post("/uploads/{upload_id}/edits", response_model=SchemeUploadResponse)
def edit_upload(
    upload_id: UploadId, request: SchemeEditsRequest, context: CurrentContext
):
    """Correct the split: class, subject or term of a section, or drop and
    rename topics. Every section's problems are worked out again."""

    _require_school_admin(context)
    uploads = _uploads(context)
    upload = _get(uploads, upload_id)

    if upload.status != "draft":
        raise HTTPException(status_code=409, detail="This upload is already confirmed")

    try:
        split = apply_edits(
            upload.split,
            [SectionEdit(**edit.model_dump()) for edit in request.edits],
            get_reference(),
        )
        upload = uploads.save_split(upload_id, split)
    except SchemeEditError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SchemeUploadError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return _response(upload, context)


@router.post("/uploads/{upload_id}/confirm", response_model=SchemeUploadResponse)
def confirm_upload(upload_id: UploadId, context: CurrentContext):
    """Accept the split. Generation (a later stage) works from confirmed
    uploads only."""

    _require_school_admin(context)
    uploads = _uploads(context)
    _get(uploads, upload_id)

    try:
        upload = uploads.confirm(upload_id, context.account.account_id)
    except SchemeUploadError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    # Copy in the topics Tinsel already teaches and queue the rest for the
    # worker. If this stops half way, the worker's next claim finishes it.
    try:
        plan_upload(
            get_database(context.institution_id),
            upload,
            get_reference(),
            get_curriculum(),
        )
    except Exception:
        # The upload stays confirmed; the worker's next claim plans it again.
        LOGGER.exception("Planning a confirmed upload failed")

    return _response(upload, context)
