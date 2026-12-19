"""Learners flag a question; staff read and close the flags.

A learner reports a question from their own learning space (school or Tinsel
Independent). The report is stored in that institution's database. In a
school, school admins see every report and teachers see reports from the
classes they teach. Tinsel Independent has no staff, so Tinsel admins read
its reports; they never see a school's reports. Staff see the class a report
came from, never the learner's name.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import Field, field_validator

from tinsel_api.dependencies import (
    CurrentAccount,
    CurrentContext,
    create_assessment_service,
    get_directory,
    get_repositories,
)
from tinsel_api.schemas import APIModel, ClassLevelOrNone
from tinsel_edu.directory import INDEPENDENT_INSTITUTION_ID, SCHOOL_ADMIN, TEACHER
from tinsel_edu.question_reports import (
    MAX_NOTE_CHARACTERS,
    QuestionReport,
    QuestionReportError,
    QuestionReportRepository,
)

router = APIRouter(tags=["question reports"])

Reason = Literal["answer", "unclear", "display", "other"]
Status = Literal["open", "fixed", "dismissed"]
ReportId = Annotated[str, Path(min_length=1, max_length=128)]
LearnerId = Annotated[str, Path(min_length=1, max_length=128)]
StatusFilter = Annotated[Literal["open", "closed", "all"], Query()]


class QuestionReportRequest(APIModel):
    question_id: str = Field(min_length=1, max_length=128)
    reason: Reason
    note: str = Field(default="", max_length=MAX_NOTE_CHARACTERS)

    @field_validator("question_id")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Value cannot contain only whitespace")
        return value


class QuestionReportReceipt(APIModel):
    report_id: str
    status: Status
    # True when this learner had already reported the question.
    already_reported: bool


class QuestionReportOut(APIModel):
    report_id: str
    question_id: str
    from_template: bool
    concept_id: str
    concept_name: str
    prompt: str
    options: list[str]
    correct_answer: str
    submitted_answer: str
    class_level: ClassLevelOrNone
    reason: Reason
    note: str
    status: Status
    created_at: int
    closed_at: int


class CloseReport(APIModel):
    outcome: Literal["fixed", "dismissed"]


# --------------------------------------------------------------------------
# Helpers


def _reports(institution_id: str) -> QuestionReportRepository:
    return QuestionReportRepository(get_repositories(institution_id)["database"])


def _out(report: QuestionReport, names: dict[str, str]) -> QuestionReportOut:
    return QuestionReportOut(
        report_id=report.report_id,
        question_id=report.question_id,
        from_template=bool(report.template_id),
        concept_id=report.concept_id,
        concept_name=names.get(report.concept_id, report.concept_id),
        prompt=report.prompt,
        options=list(report.options),
        correct_answer=report.correct_answer,
        submitted_answer=report.submitted_answer,
        class_level=report.class_level,
        reason=report.reason,
        note=report.note,
        status=report.status,
        created_at=report.created_at,
        closed_at=report.closed_at,
    )


def _concept_names(institution_id: str, reports: list[QuestionReport]) -> dict:
    concepts = get_repositories(institution_id)["concepts"]
    names = {}

    for concept_id in {report.concept_id for report in reports}:
        try:
            names[concept_id] = concepts.get(concept_id).name
        except KeyError:
            # The concept was removed after the report; show its ID.
            pass

    return names


def _list(
    institution_id: str, status: str, class_levels: tuple[str, ...] | None
) -> list[QuestionReportOut]:
    reports = _reports(institution_id).list(
        status=None if status == "all" else status, class_levels=class_levels
    )
    names = _concept_names(institution_id, reports)
    return [_out(report, names) for report in reports]


def _close(
    institution_id: str,
    report_id: str,
    outcome: str,
    closed_by: str,
    class_levels: tuple[str, ...] | None,
) -> QuestionReportOut:
    repository = _reports(institution_id)

    try:
        report = repository.get(report_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Report not found") from exc

    # A teacher cannot see, so cannot close, another class's report.
    if class_levels is not None and report.class_level not in class_levels:
        raise HTTPException(status_code=404, detail="Report not found")

    try:
        report = repository.close(report_id, outcome=outcome, closed_by=closed_by)
    except QuestionReportError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return _out(report, _concept_names(institution_id, [report]))


def _staff_classes(context) -> tuple[str, ...] | None:
    """None for a school admin (every class), else the teacher's classes."""

    role = context.membership.role

    if role == SCHOOL_ADMIN:
        return None

    if role == TEACHER:
        return get_directory().visible_classes(
            context.account.account_id, context.institution_id
        )

    raise HTTPException(
        status_code=403,
        detail="Only teachers and school admins of this school can see this",
    )


def _require_platform_admin(account) -> None:
    if not account.is_platform_admin:
        raise HTTPException(status_code=403, detail="Tinsel admins only")


# --------------------------------------------------------------------------
# Learners


@router.post(
    "/api/v1/learners/{learner_id}/question-reports",
    response_model=QuestionReportReceipt,
    status_code=201,
)
def report_question(
    learner_id: LearnerId,
    request: QuestionReportRequest,
    context: CurrentContext,
):
    """Flag a question as wrong, unclear or shown badly.

    Works before or after answering it. A question the learner already has an
    open report for is not reported twice.
    """

    if learner_id != context.account.account_id:
        raise HTTPException(
            status_code=403,
            detail="You can only access your own learning record",
        )

    repositories = get_repositories(context.institution_id)
    assessment = create_assessment_service(repositories)

    try:
        question = assessment.find_question(request.question_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Question not found") from exc

    answers = [
        response
        for response in repositories["responses"].get_by_learner(learner_id)
        if response.question_id == question.question_id
    ]
    latest = max(answers, key=lambda response: response.timestamp, default=None)

    try:
        result = _reports(context.institution_id).add(
            question=question,
            learner_id=learner_id,
            class_level=context.membership.effective_class_level,
            reason=request.reason,
            note=request.note,
            submitted_answer=latest.submitted_answer if latest else "",
        )
    except QuestionReportError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return QuestionReportReceipt(
        report_id=result.report.report_id,
        status=result.report.status,
        already_reported=result.already_open,
    )


# --------------------------------------------------------------------------
# School staff


@router.get(
    "/api/v1/school/question-reports",
    response_model=list[QuestionReportOut],
)
def school_question_reports(context: CurrentContext, status: StatusFilter = "open"):
    """Reports from this school, newest first (at most 200)."""

    return _list(context.institution_id, status, _staff_classes(context))


@router.post(
    "/api/v1/school/question-reports/{report_id}/close",
    response_model=QuestionReportOut,
)
def close_school_question_report(
    report_id: ReportId, change: CloseReport, context: CurrentContext
):
    """Mark a report fixed, or dismissed when the question needs no change."""

    return _close(
        context.institution_id,
        report_id,
        change.outcome,
        context.account.account_id,
        _staff_classes(context),
    )


# --------------------------------------------------------------------------
# Tinsel admins: Tinsel Independent only


@router.get(
    "/api/v1/platform/question-reports",
    response_model=list[QuestionReportOut],
)
def independent_question_reports(
    account: CurrentAccount, status: StatusFilter = "open"
):
    """Reports from Tinsel Independent learners (Tinsel admins)."""

    _require_platform_admin(account)
    return _list(INDEPENDENT_INSTITUTION_ID, status, None)


@router.post(
    "/api/v1/platform/question-reports/{report_id}/close",
    response_model=QuestionReportOut,
)
def close_independent_question_report(
    report_id: ReportId, change: CloseReport, account: CurrentAccount
):
    _require_platform_admin(account)
    return _close(
        INDEPENDENT_INSTITUTION_ID,
        report_id,
        change.outcome,
        account.account_id,
        None,
    )
