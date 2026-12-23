"""Who viewed or changed a student's record, kept in the school's own database.

Each entry says who acted (their account ID and the role they acted in), what
they did, which student it was about, and when. Names are not stored: they
are looked up in the directory when the log is read. The student is stored as
their *membership* ID, which stops pointing at anybody once their data is
deleted (``student_deletion``), so the log can be kept without keeping them.

Entries can only be added. Triggers in the database refuse to change or
remove one, so neither a bug nor an ordinary query can rewrite the log.
(Someone with the database file itself still could.)

What students do with their own record (answering, picking a class) is not
logged here: those records already say who and when.
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass

from .database import Database

# Views: someone other than the student saw their record.
VIEWED_STUDENT = "viewed_student"
VIEWED_CLASS = "viewed_class"
VIEWED_STUDENT_LIST = "viewed_student_list"

# Changes.
APPROVED_JOIN = "approved_join"
DECLINED_JOIN = "declined_join"
CONFIRMED_CLASS = "confirmed_class"
DECLINED_CLASS = "declined_class"
SET_CLASS = "set_class"
SUSPENDED_STUDENT = "suspended_student"
REINSTATED_STUDENT = "reinstated_student"
DELETED_STUDENT = "deleted_student"

VIEWS = (VIEWED_STUDENT, VIEWED_CLASS, VIEWED_STUDENT_LIST)
CHANGES = (
    APPROVED_JOIN,
    DECLINED_JOIN,
    CONFIRMED_CLASS,
    DECLINED_CLASS,
    SET_CLASS,
    SUSPENDED_STUDENT,
    REINSTATED_STUDENT,
    DELETED_STUDENT,
)
ACTIONS = VIEWS + CHANGES

# Roles beyond the directory's: a Tinsel admin deciding for a school, and
# someone running a command on the server (no account).
PLATFORM_ADMIN = "platform_admin"
COMMAND_LINE = "command_line"

MAX_PAGE = 200


@dataclass(frozen=True, slots=True)
class AuditEntry:
    entry_id: int
    occurred_at: int
    actor_id: str
    actor_role: str
    action: str
    # "" for class and list views, which are about many students.
    student_membership_id: str
    # The class viewed, asked for or set; "" when it does not apply.
    class_level: str


class AuditLog:
    """One school's audit log: add entries and read them, newest first."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def record(
        self,
        action: str,
        *,
        actor_id: str,
        actor_role: str,
        student_membership_id: str = "",
        class_level: str = "",
        connection: sqlite3.Connection | None = None,
    ) -> None:
        """Add one entry.

        Pass ``connection`` to write it in the caller's own transaction, so
        that a change and its entry are saved together or not at all.
        """

        if action not in ACTIONS:
            raise ValueError(f"Unknown audit action: {action}")

        values = (
            int(time.time()),
            actor_id,
            actor_role,
            action,
            student_membership_id,
            class_level,
        )
        statement = (
            "INSERT INTO audit_log (occurred_at, actor_id, actor_role, action, "
            "student_membership_id, class_level) VALUES (?, ?, ?, ?, ?, ?)"
        )

        if connection is not None:
            connection.execute(statement, values)
            return

        with closing(self.database.connect()) as own, own:
            own.execute(statement, values)

    def entries(
        self,
        *,
        actions: tuple[str, ...] = ACTIONS,
        student_membership_id: str | None = None,
        before: int | None = None,
        limit: int = 50,
    ) -> list[AuditEntry]:
        """Entries newest first; ``before`` is the last ``entry_id`` seen."""

        where = [f"action IN ({', '.join('?' for _ in actions)})"]
        parameters: list[object] = list(actions)

        if student_membership_id is not None:
            where.append("student_membership_id = ?")
            parameters.append(student_membership_id)

        if before is not None:
            where.append("entry_id < ?")
            parameters.append(before)

        parameters.append(max(1, min(limit, MAX_PAGE)))

        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT entry_id, occurred_at, actor_id, actor_role, action, "
                "student_membership_id, class_level FROM audit_log "
                f"WHERE {' AND '.join(where)} ORDER BY entry_id DESC LIMIT ?",
                parameters,
            ).fetchall()

        return [AuditEntry(**dict(row)) for row in rows]
