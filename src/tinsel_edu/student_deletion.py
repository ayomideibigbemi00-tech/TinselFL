"""Delete one student's data for good.

Two sizes of deletion:

- ``delete_from_school``: a school admin removes a student from their school.
  Everything the student did there goes (answers, mastery evidence, finished
  lessons, question reports) with their membership and class. Their Tinsel
  account and their independent learning stay: those are not the school's.
- ``delete_account``: Tinsel removes a student everywhere: the same in every
  institution, then their name, email and account. Run on the server
  (``python -m tinsel_edu.student_deletion account``).

Where copies live, and what happens to each:

- **The live databases**: deleted at once, and overwritten on disk
  (SQLite ``secure_delete``).
- **Copies on the server** (``upgrade_snapshots`` and the files a restore set
  aside): the same rows are deleted from them too.
- **Encrypted nightly backups**: cannot be edited, by design; the server
  cannot even read them. They expire on their own (12 months at most, see
  docs/backups.md). Until then a restore could bring the student back, so
  every deletion is written to ``student_deletions`` in the directory, and
  ``backup.restore_backup`` calls ``reapply_deletions`` to delete them again.

That list holds opaque IDs and a time, never a name. The time matters: a
student who joins again later keeps what they did after the deletion.
"""

from __future__ import annotations

import argparse
import logging
import os
import sqlite3
import sys
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from .audit_log import COMMAND_LINE, DELETED_STUDENT, AuditLog
from .directory import (
    DELETIONS_TABLE,
    SCHOOL_ADMIN,
    STUDENT,
    SUSPENDED,
    Account,
    Directory,
    DirectoryError,
    Membership,
)
from .upgrade_snapshots import snapshots_of

LOGGER = logging.getLogger(__name__)

RESTORE_ASIDE_DIRECTORY = "restore-aside"

# Every table in an institution's database that holds rows about one learner,
# with the column that says when. tests/test_student_deletion.py fails if a new
# table with a learner_id is missing here.
LEARNER_TABLES = {
    "responses": "timestamp",
    "interactions": "timestamp",
    "content_completions": "timestamp",
    "question_reports": "created_at",
}


class ReapplyError(Exception):
    """Some databases could not be checked for deleted students."""


@dataclass
class DeletionResult:
    """Rows deleted per table, and server copies that could not be cleaned."""

    deleted: Counter = field(default_factory=Counter)
    copies_not_cleaned: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Deletion:
    """One row of ``student_deletions``. Empty IDs mean "all of them"."""

    account_id: str
    institution_id: str
    membership_id: str
    deleted_at: int


# --------------------------------------------------------------------------
# Deleting


def delete_from_school(
    directory: Directory, membership_id: str, deleted_by: str
) -> DeletionResult:
    """Delete a student's data from one school. School admins of it only.

    Safe to run again if it is interrupted: the student is locked out first
    and their membership goes last, so they stay listed until it is finished.
    """

    membership = directory.get_membership(membership_id)

    if not directory.is_school_admin(deleted_by, membership.institution_id):
        raise PermissionError("Only a school admin can delete a student's data")

    if membership.role != STUDENT:
        raise DirectoryError("Only a student's data can be deleted here")

    deletion = Deletion(
        account_id=membership.account_id,
        institution_id=membership.institution_id,
        membership_id=membership_id,
        deleted_at=int(time.time()),
    )
    _lock_out(directory, deletion, [membership], deleted_by, SCHOOL_ADMIN)

    result = DeletionResult()
    _delete_records(directory, membership, result, deleted_by, SCHOOL_ADMIN)

    with closing(_connect(directory.path)) as connection:
        with connection:
            _delete_directory_rows(connection, deletion)
        _flush(connection)

    _clean_copies(directory, deletion, result)
    return result


def check_account_deletable(directory: Directory, account_id: str) -> Account:
    """The account, or ``DirectoryError`` if it is not only a student's."""

    account = directory.get_account(account_id)

    if account.is_platform_admin or any(
        membership.role != STUDENT for membership in directory.memberships(account_id)
    ):
        raise DirectoryError("This account is staff. Only students can be deleted")

    with closing(directory.connect()) as connection:
        acted = connection.execute(
            "SELECT EXISTS (SELECT 1 FROM invite_codes WHERE created_by = ?) "
            "OR EXISTS (SELECT 1 FROM memberships WHERE decided_by = ?)",
            (account_id, account_id),
        ).fetchone()[0]

    if acted:
        raise DirectoryError(
            "This account has issued invite codes or decided join requests, so "
            "it is not only a student's"
        )

    return account


def delete_account(directory: Directory, account_id: str) -> DeletionResult:
    """Delete a student everywhere: every institution, then the account."""

    check_account_deletable(directory, account_id)
    memberships = directory.memberships(account_id)
    deletion = Deletion(account_id, "", "", int(time.time()))
    _lock_out(directory, deletion, memberships, "", COMMAND_LINE)

    result = DeletionResult()

    for membership in memberships:
        if _institution_path(directory, membership.institution_id).is_file():
            _delete_records(directory, membership, result, "", COMMAND_LINE)

    # Anything left in an institution they no longer have a membership of.
    for path in _institution_files(directory):
        with closing(_connect(path)) as connection:
            with connection:
                result.deleted.update(_delete_learner_rows(connection, account_id))
            _flush(connection)

    with closing(_connect(directory.path)) as connection:
        with connection:
            _delete_directory_rows(connection, deletion)
        _flush(connection)

    _clean_copies(directory, deletion, result)
    return result


def reapply_deletions(directory: Directory) -> int:
    """Delete again whoever a restored backup brought back. Returns rows deleted.

    Only rows from before each deletion go, so a student who joined again
    afterwards keeps their new work. Uses the files as they are, without
    upgrading them first (an upgrade would copy them aside).

    A database that cannot be read does not stop the others; ``ReapplyError``
    names it at the end.
    """

    total = 0
    failed: set[str] = set()

    def clean(clean_file, path: Path, deletion: Deletion) -> int:
        try:
            return clean_file(path, deletion)
        except sqlite3.Error:
            LOGGER.exception("Could not delete students again from %s", path)
            failed.add(path.name)
            return 0

    for deletion in read_deletions(directory.path):
        paths = (
            [_institution_path(directory, deletion.institution_id)]
            if deletion.institution_id
            else _institution_files(directory)
        )

        for path in paths:
            if path.is_file():
                total += clean(_clean_institution_file, path, deletion)

        total += clean(_clean_directory_file, directory.path, deletion)

    if failed:
        raise ReapplyError(f"Could not read or change: {', '.join(sorted(failed))}")

    return total


# --------------------------------------------------------------------------
# The list of deletions


def read_deletions(directory_path: Path) -> list[Deletion]:
    """Every recorded deletion ([] when there is no directory or no list)."""

    if not directory_path.is_file():
        return []

    with closing(_connect(directory_path)) as connection:
        if "student_deletions" not in _tables(connection):
            return []

        rows = connection.execute(
            "SELECT account_id, institution_id, membership_id, deleted_at "
            "FROM student_deletions ORDER BY deleted_at"
        ).fetchall()

    return [Deletion(*row) for row in rows]


def add_deletions(directory_path: Path, deletions: list[Deletion]) -> None:
    """Add deletions to a directory's list (kept across a restore)."""

    if not deletions:
        return

    with closing(_connect(directory_path)) as connection, connection:
        connection.execute(DELETIONS_TABLE)

        for deletion in deletions:
            _record_deletion(connection, deletion)


def _record_deletion(connection: sqlite3.Connection, deletion: Deletion) -> None:
    connection.execute(
        "INSERT INTO student_deletions "
        "(account_id, institution_id, membership_id, deleted_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT (account_id, institution_id, membership_id) "
        "DO UPDATE SET deleted_at = MAX(deleted_at, excluded.deleted_at)",
        (
            deletion.account_id,
            deletion.institution_id,
            deletion.membership_id,
            deletion.deleted_at,
        ),
    )


# --------------------------------------------------------------------------
# Steps


def _lock_out(
    directory: Directory,
    deletion: Deletion,
    memberships: list[Membership],
    actor_id: str,
    actor_role: str,
) -> None:
    """Record the deletion and stop the student adding more, in one step."""

    with closing(directory.connect()) as connection, connection:
        _record_deletion(connection, deletion)
        connection.executemany(
            "UPDATE memberships SET status = ?, suspended_by = ?, "
            "suspended_by_role = ?, suspended_at = ? WHERE membership_id = ?",
            [
                (
                    SUSPENDED,
                    actor_id,
                    actor_role,
                    deletion.deleted_at,
                    membership.membership_id,
                )
                for membership in memberships
            ],
        )


def _delete_records(
    directory: Directory,
    membership: Membership,
    result: DeletionResult,
    actor_id: str,
    actor_role: str,
) -> None:
    """Delete the learning records and log it, saved together or not at all."""

    database = directory.institution_database(membership.institution_id)
    # An older database may not have every table yet.
    database.initialize()

    with closing(_connect(database.database_path)) as connection:
        with connection:
            result.deleted.update(
                _delete_learner_rows(connection, membership.account_id)
            )
            AuditLog(database).record(
                DELETED_STUDENT,
                actor_id=actor_id,
                actor_role=actor_role,
                student_membership_id=membership.membership_id,
                connection=connection,
            )
        _flush(connection)


def _delete_learner_rows(
    connection: sqlite3.Connection, learner_id: str, until: int | None = None
) -> Counter:
    """Delete a learner's rows, up to and including the time ``until``."""

    deleted: Counter = Counter()
    present = _tables(connection)

    for table, time_column in LEARNER_TABLES.items():
        if table not in present:
            continue

        query = f"DELETE FROM {table} WHERE learner_id = ?"
        parameters: tuple = (learner_id,)

        if until is not None:
            query += f" AND {time_column} <= ?"
            parameters += (until,)

        deleted[table] += connection.execute(query, parameters).rowcount

    return deleted


def _delete_directory_rows(connection: sqlite3.Connection, deletion: Deletion) -> int:
    """Delete the membership, or for a whole account everything it had."""

    present = _tables(connection)
    deleted = 0

    if deletion.institution_id:
        if "memberships" in present:
            deleted += connection.execute(
                "DELETE FROM memberships WHERE membership_id = ? AND account_id = ?",
                (deletion.membership_id, deletion.account_id),
            ).rowcount
        return deleted

    for table in ("memberships", "accounts"):
        if table in present:
            deleted += connection.execute(
                f"DELETE FROM {table} WHERE account_id = ? AND created_at <= ?",
                (deletion.account_id, deletion.deleted_at),
            ).rowcount

    return deleted


# --------------------------------------------------------------------------
# Files


def _clean_institution_file(path: Path, deletion: Deletion) -> int:
    with closing(_connect(path)) as connection:
        with connection:
            deleted = _delete_learner_rows(
                connection, deletion.account_id, deletion.deleted_at
            )
        _flush(connection)

    return deleted.total()


def _clean_directory_file(path: Path, deletion: Deletion) -> int:
    with closing(_connect(path)) as connection:
        with connection:
            deleted = _delete_directory_rows(connection, deletion)
        _flush(connection)

    return deleted


def _clean_copies(
    directory: Directory, deletion: Deletion, result: DeletionResult
) -> None:
    """Delete the student from the server's own copies of the databases.

    A copy that cannot be opened does not undo the deletion; it is reported,
    so that somebody can look at it.
    """

    for path, is_directory in _copies(directory, deletion.institution_id):
        try:
            before = path.stat()

            if is_directory:
                _clean_directory_file(path, deletion)
            else:
                _clean_institution_file(path, deletion)

            # Old copies are pruned by age, so keep the copy's own date.
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        except (OSError, sqlite3.Error):
            LOGGER.exception("Could not delete a student from the copy %s", path)
            result.copies_not_cleaned.append(path.name)


def _copies(directory: Directory, institution_id: str) -> Iterator[tuple[Path, bool]]:
    """(path, is it the directory?) of each copy that may hold the student."""

    live = [(directory.path, True)]
    live += [
        (path, False)
        for path in (
            [_institution_path(directory, institution_id)]
            if institution_id
            else _institution_files(directory)
        )
    ]
    aside = directory.path.parent / RESTORE_ASIDE_DIRECTORY

    for path, is_directory in live:
        for copy in snapshots_of(path):
            yield copy, is_directory

        for copy in sorted(aside.glob(f"*/{path.name}")):
            yield copy, is_directory


def _institution_path(directory: Directory, institution_id: str) -> Path:
    return directory.institution_database(institution_id).database_path


def _institution_files(directory: Directory) -> list[Path]:
    return sorted(directory.institutions_directory.glob("*.db"))


def _connect(path: Path) -> sqlite3.Connection:
    """A connection that overwrites what it deletes."""

    connection = sqlite3.connect(path)
    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA secure_delete = ON")
    return connection


def _flush(connection: sqlite3.Connection) -> None:
    """Empty the write-ahead log, where deleted rows would otherwise linger.

    If someone is reading right now SQLite leaves it for the next checkpoint.
    """

    connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()


def _tables(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }


# --------------------------------------------------------------------------
# Command line


def _find_account(directory: Directory, args: argparse.Namespace) -> Account:
    if args.account_id:
        return directory.get_account(args.account_id)

    matches = directory.accounts_by_email(args.email)

    if len(matches) != 1:
        raise DirectoryError(
            f"{len(matches)} accounts have that email"
            + ("; use --account-id" if matches else "")
        )

    return matches[0]


def _account_command(directory: Directory, args: argparse.Namespace) -> int:
    account = _find_account(directory, args)
    check_account_deletable(directory, account.account_id)

    print(f"Account: {account.display_name or '(no name)'} <{account.email}>")
    print(f"Account ID: {account.account_id}")

    for membership in directory.memberships(account.account_id):
        institution = directory.get_institution(membership.institution_id)
        print(f"  {institution.name}: {membership.status}")

    if not args.yes_delete:
        print(
            "\nNothing deleted. First delete this person in Clerk (Dashboard > "
            "Users), or their next visit makes a new, empty account. Then run "
            "this again with --yes-delete. It cannot be undone."
        )
        return 0

    result = delete_account(directory, account.account_id)

    print("\nDeleted:")
    for table, count in result.deleted.items():
        print(f"  {table}: {count}")
    print("  the account and its memberships")

    if result.copies_not_cleaned:
        print(
            "These copies on the server could not be cleaned: "
            + ", ".join(result.copies_not_cleaned),
            file=sys.stderr,
        )
        return 1

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tinsel_edu.student_deletion")
    parser.add_argument("--directory", default="data/directory.db")
    parser.add_argument("--institutions", default="data/institutions")
    commands = parser.add_subparsers(dest="command", required=True)

    account = commands.add_parser(
        "account", help="delete a student's account and data everywhere"
    )
    who = account.add_mutually_exclusive_group(required=True)
    who.add_argument("--email")
    who.add_argument("--account-id")
    account.add_argument(
        "--yes-delete", action="store_true", help="delete (otherwise only show)"
    )
    commands.add_parser(
        "reapply", help="delete again anyone a restored database brought back"
    )

    args = parser.parse_args(argv)

    if not Path(args.directory).is_file():
        print(f"Error: no directory at {args.directory}", file=sys.stderr)
        return 1

    directory = Directory(args.directory, args.institutions)

    try:
        if args.command == "reapply":
            print(f"Deleted again: {reapply_deletions(directory)} rows")
            return 0

        directory.initialize()
        return _account_command(directory, args)
    except (DirectoryError, KeyError, ReapplyError, sqlite3.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
