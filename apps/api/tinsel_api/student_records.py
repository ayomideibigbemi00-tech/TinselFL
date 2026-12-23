"""Record who sees or changes a student's record, and delete a student's data.

``record`` is called by every endpoint through which staff see or change a
named student. Views are recorded before the answer is sent: if the entry
cannot be saved, the request fails rather than going unrecorded.

School admins read their own school's log. Tinsel admins cannot: it is the
school's record, like the learning data it is about.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query

from tinsel_api.dependencies import CurrentContext, get_directory, get_repositories
from tinsel_api.schemas import APIModel, ClassLevelOrNone
from tinsel_edu import student_deletion
from tinsel_edu.audit_log import (
    ACTIONS,
    CHANGES,
    MAX_PAGE,
    PLATFORM_ADMIN,
    VIEWS,
    AuditLog,
)
from tinsel_edu.directory import SCHOOL_ADMIN, TEACHER, Account, DirectoryError

router = APIRouter(tags=["student records"])

MembershipId = Annotated[str, Path(min_length=1, max_length=128)]
KINDS = {"all": ACTIONS, "views": VIEWS, "changes": CHANGES}


class ActivityEntry(APIModel):
    entry_id: int
    occurred_at: int
    # "" when the account no longer exists (or a server command did it).
    actor_name: str
    actor_role: str
    action: str
    student_membership_id: str
    # "" once the student's data has been deleted.
    student_name: str
    class_level: ClassLevelOrNone


class DeletedStudentResponse(APIModel):
    membership_id: str
    # False when a copy on the server could not be cleaned and Tinsel has to
    # look at it (the server log says which).
    copies_cleaned: bool


def record(
    institution_id: str,
    account: Account,
    action: str,
    *,
    membership_id: str = "",
    class_level: str = "",
) -> None:
    """Add an entry to a school's audit log for the signed-in caller."""

    membership = get_directory().active_membership(account.account_id, institution_id)
    is_staff = membership is not None and membership.role in (TEACHER, SCHOOL_ADMIN)

    AuditLog(get_repositories(institution_id)["database"]).record(
        action,
        actor_id=account.account_id,
        # Only Tinsel admins get this far without a staff role in the school.
        actor_role=membership.role if is_staff else PLATFORM_ADMIN,
        student_membership_id=membership_id,
        class_level=class_level,
    )


def _require_school_admin(context) -> None:
    if context.membership.role != SCHOOL_ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Only a school admin of this school can do this",
        )


@router.get("/api/v1/school/activity", response_model=list[ActivityEntry])
def school_activity(
    context: CurrentContext,
    kind: Literal["all", "views", "changes"] = "all",
    student: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    before: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 50,
):
    """Who viewed or changed students' records, newest first (school admins).

    ``student`` keeps it to one student's membership ID. For the next page,
    pass the last ``entry_id`` as ``before``.
    """

    _require_school_admin(context)
    directory = get_directory()
    entries = AuditLog(get_repositories(context.institution_id)["database"]).entries(
        actions=KINDS[kind],
        student_membership_id=student,
        before=before,
        limit=limit,
    )
    actors = directory.account_names(entry.actor_id for entry in entries)
    students = directory.membership_names(
        entry.student_membership_id for entry in entries
    )

    return [
        ActivityEntry(
            entry_id=entry.entry_id,
            occurred_at=entry.occurred_at,
            actor_name=actors.get(entry.actor_id, ""),
            actor_role=entry.actor_role,
            action=entry.action,
            student_membership_id=entry.student_membership_id,
            student_name=students.get(entry.student_membership_id, ""),
            class_level=entry.class_level,
        )
        for entry in entries
    ]


@router.post(
    "/api/v1/school/students/{membership_id}/delete-data",
    response_model=DeletedStudentResponse,
)
def delete_student_data(membership_id: MembershipId, context: CurrentContext):
    """Delete a student's data from this school for good (school admins).

    Their answers, progress, question reports, class and membership go. Their
    Tinsel account and independent learning are theirs, and stay.
    """

    _require_school_admin(context)
    directory = get_directory()

    try:
        membership = directory.get_membership(membership_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc

    if membership.institution_id != context.institution_id:
        raise HTTPException(status_code=404, detail="Not found")

    try:
        result = student_deletion.delete_from_school(
            directory, membership_id, deleted_by=context.account.account_id
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except DirectoryError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return DeletedStudentResponse(
        membership_id=membership_id,
        copies_cleaned=not result.copies_not_cleaned,
    )
