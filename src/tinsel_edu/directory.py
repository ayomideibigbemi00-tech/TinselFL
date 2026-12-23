"""The platform directory: institutions, accounts and memberships.

The directory answers "who is this person and which institutions may they act
for, in which role". It is one SQLite file shared by the whole platform and
holds no learning records: responses, interactions, mastery and content stay
in each institution's own database.

Identity (proving who someone is) comes from a sign-in provider. The directory
maps a provider's user to a Tinsel account and decides membership.
"""

import secrets
import sqlite3
import time
import uuid
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .class_levels import CLASS_LEVELS, validate_class_level
from .database import Database
from .upgrade_snapshots import snapshot_before_upgrade

INDEPENDENT_INSTITUTION_ID = "tinsel_independent"
INDEPENDENT_INSTITUTION_NAME = "Tinsel Independent"

SCHOOL = "school"
INDEPENDENT = "independent"

PENDING = "pending"
ACTIVE = "active"
SUSPENDED = "suspended"
REJECTED = "rejected"

STUDENT = "student"
TEACHER = "teacher"
SCHOOL_ADMIN = "school_admin"
ROLES = (STUDENT, TEACHER, SCHOOL_ADMIN)

MAX_NAME_LENGTH = 80

# Codes avoid characters that are easy to misread (0/O, 1/I/L).
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class DirectoryError(ValueError):
    """Raised when a directory action is not allowed."""


@dataclass(frozen=True, slots=True)
class Institution:
    institution_id: str
    name: str
    kind: str
    status: str


@dataclass(frozen=True, slots=True)
class Account:
    account_id: str
    provider: str
    subject: str
    display_name: str
    email: str
    is_platform_admin: bool


@dataclass(frozen=True, slots=True)
class Membership:
    membership_id: str
    account_id: str
    institution_id: str
    role: str
    status: str
    # The student's class (CLASS_LEVELS) and a change waiting for a teacher.
    # Both are "" when unset. Independent learners never have a request: their
    # choice applies at once.
    class_level: str = ""
    requested_class_level: str = ""

    @property
    def effective_class_level(self) -> str:
        """The class to teach at: a confirmed class, else the one requested.

        A school student who is waiting for their teacher to confirm a class is
        taught at the class they asked for, so they are never held back.
        """

        return self.class_level or self.requested_class_level


@dataclass(frozen=True, slots=True)
class StudentRecord:
    """A school's view of one student: who, membership state, class."""

    membership_id: str
    display_name: str
    status: str
    class_level: str
    requested_class_level: str
    # Set while the school has suspended the student (status "suspended").
    suspended_at: int = 0
    suspended_by_name: str = ""
    suspended_by_role: str = ""


@dataclass(frozen=True, slots=True)
class RosterEntry:
    """A current student as their teachers see them (learner ID included).

    ``class_level`` is the class they are taught at: the confirmed class, else
    the one they asked for (``awaiting_confirmation`` is then True).
    """

    membership_id: str
    account_id: str
    display_name: str
    class_level: str
    awaiting_confirmation: bool


@dataclass(frozen=True, slots=True)
class StaffRecord:
    """A teacher or school admin of one school, with the classes they teach."""

    membership_id: str
    display_name: str
    email: str
    role: str
    classes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InstitutionSummary:
    """Counts for Tinsel admins. Directory data only: no learning records."""

    institution_id: str
    name: str
    kind: str
    status: str
    students: int
    teachers: int
    school_admins: int
    pending_requests: int


@dataclass(frozen=True, slots=True)
class InviteCode:
    code: str
    institution_id: str
    role: str
    expires_at: int
    max_uses: int | None
    uses: int


# The memberships table body, shared by SCHEMA and the upgrade that rebuilds
# the table for directories created before students could be suspended.
_MEMBERSHIPS_TABLE = """
    membership_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    institution_id TEXT NOT NULL REFERENCES institutions(institution_id),
    role TEXT NOT NULL CHECK (role IN ('student', 'teacher', 'school_admin')),
    status TEXT NOT NULL
        CHECK (status IN ('pending', 'active', 'rejected', 'suspended')),
    created_at INTEGER NOT NULL,
    decided_by TEXT REFERENCES accounts(account_id),
    class_level TEXT NOT NULL DEFAULT '',
    requested_class_level TEXT NOT NULL DEFAULT '',
    -- Who suspended a student, in which role, and when ('' / 0 otherwise).
    suspended_by TEXT NOT NULL DEFAULT '',
    suspended_by_role TEXT NOT NULL DEFAULT '',
    suspended_at INTEGER NOT NULL DEFAULT 0,

    UNIQUE (account_id, institution_id, role)
""".strip("\n")

# Present in the memberships definition once the table allows suspension.
_SUSPENDED_CHECK = "'rejected', 'suspended'"
assert _SUSPENDED_CHECK in _MEMBERSHIPS_TABLE

_MEMBERSHIP_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_memberships_account ON memberships(account_id);
CREATE INDEX IF NOT EXISTS idx_memberships_institution
    ON memberships(institution_id);
"""

# Students whose data was deleted (student_deletion.py). Only opaque IDs, kept so
# that restoring an older backup can delete them again. An empty institution_id
# means the whole account, in every institution.
DELETIONS_TABLE = """
CREATE TABLE IF NOT EXISTS student_deletions (
    account_id TEXT NOT NULL,
    institution_id TEXT NOT NULL DEFAULT '',
    membership_id TEXT NOT NULL DEFAULT '',
    deleted_at INTEGER NOT NULL,

    PRIMARY KEY (account_id, institution_id, membership_id)
);
"""

SCHEMA = (
    """
CREATE TABLE IF NOT EXISTS institutions (
    institution_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('school', 'independent')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'active', 'suspended')),
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    subject TEXT NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    is_platform_admin INTEGER NOT NULL DEFAULT 0
        CHECK (is_platform_admin IN (0, 1)),
    created_at INTEGER NOT NULL,

    UNIQUE (provider, subject)
);

CREATE TABLE IF NOT EXISTS memberships (
{memberships}
);

CREATE TABLE IF NOT EXISTS invite_codes (
    code TEXT PRIMARY KEY,
    institution_id TEXT NOT NULL REFERENCES institutions(institution_id),
    role TEXT NOT NULL CHECK (role IN ('student', 'teacher')),
    created_by TEXT NOT NULL REFERENCES accounts(account_id),
    expires_at INTEGER NOT NULL,
    max_uses INTEGER CHECK (max_uses IS NULL OR max_uses > 0),
    uses INTEGER NOT NULL DEFAULT 0 CHECK (uses >= 0),
    CHECK (max_uses IS NULL OR uses <= max_uses)
);

-- Which classes (CLASS_LEVELS) a teacher teaches. Set by a school admin.
CREATE TABLE IF NOT EXISTS teacher_classes (
    membership_id TEXT NOT NULL REFERENCES memberships(membership_id),
    class_level TEXT NOT NULL,

    PRIMARY KEY (membership_id, class_level)
);
""".replace("{memberships}", _MEMBERSHIPS_TABLE)
    + DELETIONS_TABLE
    + _MEMBERSHIP_INDEXES
)


class Directory:
    """Platform directory stored in one SQLite file."""

    def __init__(
        self,
        path: str | Path = "data/directory.db",
        institutions_directory: str | Path = "data/institutions",
    ) -> None:
        self.path = Path(path)
        self.institutions_directory = Path(institutions_directory)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def initialize(self) -> None:
        """Create the schema and the built-in Tinsel Independent institution."""

        with closing(self.connect()) as connection, connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.executescript(SCHEMA)
            _add_missing_columns(connection, self.path)
            connection.execute(
                """
                INSERT OR IGNORE INTO institutions
                    (institution_id, name, kind, status, created_at)
                VALUES (?, ?, 'independent', 'active', ?)
                """,
                (INDEPENDENT_INSTITUTION_ID, INDEPENDENT_INSTITUTION_NAME, _now()),
            )

        _allow_suspended_memberships(self.path)
        self.institution_database(INDEPENDENT_INSTITUTION_ID).initialize()

    def institution_database(self, institution_id: str) -> Database:
        """Return the learning database for an institution."""

        return Database(institution_id, self.institutions_directory)

    # Institutions

    def create_school(
        self,
        institution_id: str,
        name: str,
        status: str = PENDING,
    ) -> Institution:
        """Register a school. Schools start pending until a Tinsel admin approves."""

        if not name.strip():
            raise DirectoryError("School name cannot be empty")

        # Validates the identifier the same way institution databases do.
        Database(institution_id, self.institutions_directory)

        if status not in (PENDING, ACTIVE):
            raise DirectoryError("A new school is pending or active")

        try:
            with closing(self.connect()) as connection, connection:
                connection.execute(
                    """
                    INSERT INTO institutions
                        (institution_id, name, kind, status, created_at)
                    VALUES (?, ?, 'school', ?, ?)
                    """,
                    (institution_id, name.strip(), status, _now()),
                )
        except sqlite3.IntegrityError as exc:
            raise DirectoryError(
                f"Institution {institution_id} already exists"
            ) from exc

        if status == ACTIVE:
            self.institution_database(institution_id).initialize()

        return self.get_institution(institution_id)

    def set_institution_status(self, institution_id: str, status: str) -> Institution:
        """Approve, suspend or reinstate a school."""

        institution = self.get_institution(institution_id)

        if institution.kind != SCHOOL:
            raise DirectoryError("Only schools change status")

        if status not in (PENDING, ACTIVE, SUSPENDED):
            raise DirectoryError(f"Unknown status: {status}")

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE institutions SET status = ? WHERE institution_id = ?",
                (status, institution_id),
            )

        if status == ACTIVE:
            self.institution_database(institution_id).initialize()

        return self.get_institution(institution_id)

    def apply_for_school(
        self,
        account_id: str,
        institution_id: str,
        name: str,
    ) -> Institution:
        """Register a pending school; the applicant becomes its admin on approval."""

        self.get_account(account_id)
        institution = self.create_school(institution_id, name, PENDING)
        self.add_member(account_id, institution_id, SCHOOL_ADMIN, PENDING)
        return institution

    def approve_school(self, institution_id: str, approved_by: str) -> Institution:
        """Activate a pending school and its applicant. Tinsel admins only."""

        if not self.get_account(approved_by).is_platform_admin:
            raise PermissionError("Only Tinsel admins approve schools")

        institution = self.set_institution_status(institution_id, ACTIVE)

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET status = 'active', decided_by = ? "
                "WHERE institution_id = ? AND role = 'school_admin' "
                "AND status = 'pending'",
                (approved_by, institution_id),
            )

        return institution

    def get_institution(self, institution_id: str) -> Institution:
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT institution_id, name, kind, status FROM institutions "
                "WHERE institution_id = ?",
                (institution_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown institution: {institution_id}")

        return Institution(**dict(row))

    def list_institutions(self, status: str | None = None) -> list[Institution]:
        query = "SELECT institution_id, name, kind, status FROM institutions"
        parameters: tuple = ()

        if status is not None:
            query += " WHERE status = ?"
            parameters = (status,)

        with closing(self.connect()) as connection:
            rows = connection.execute(query + " ORDER BY name", parameters).fetchall()

        return [Institution(**dict(row)) for row in rows]

    # Accounts

    def sign_in(
        self,
        provider: str,
        subject: str,
        display_name: str = "",
        email: str = "",
        account_id: str | None = None,
    ) -> Account:
        """Return the account for a provider user, creating it on first sign-in.

        A new account automatically gets an active student membership in
        Tinsel Independent, so everyone can start learning straight away.
        """

        if not provider.strip() or not subject.strip():
            raise DirectoryError("provider and subject cannot be empty")

        # Names from the login provider are tidied and capped, never rejected,
        # so an unusual name can't stop someone signing in.
        display_name = " ".join(display_name.split())[:MAX_NAME_LENGTH]
        email = email.strip()
        existing = self._account_by_subject(provider, subject)

        if existing is not None:
            # Accounts made before the provider sent emails get one now, so
            # admin scripts can find people by email.
            if not existing.email and email:
                with closing(self.connect()) as connection, connection:
                    connection.execute(
                        "UPDATE accounts SET email = ? WHERE account_id = ?",
                        (email, existing.account_id),
                    )
                existing = self.get_account(existing.account_id)

            # Fill a missing name from the login provider, but never overwrite
            # a name the learner chose in Tinsel.
            if not existing.display_name and display_name:
                return self.set_display_name(existing.account_id, display_name)

            return existing

        new_id = account_id if account_id is not None else uuid.uuid4().hex

        try:
            with closing(self.connect()) as connection, connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT account_id, provider, subject, display_name, email, "
                    "is_platform_admin FROM accounts "
                    "WHERE provider = ? AND subject = ?",
                    (provider, subject),
                ).fetchone()

                if row is not None:
                    existing = Account(
                        account_id=row["account_id"],
                        provider=row["provider"],
                        subject=row["subject"],
                        display_name=row["display_name"],
                        email=row["email"],
                        is_platform_admin=bool(row["is_platform_admin"]),
                    )
                    updated_name = existing.display_name
                    updated_email = existing.email
                    if not updated_email and email:
                        connection.execute(
                            "UPDATE accounts SET email = ? WHERE account_id = ?",
                            (email, existing.account_id),
                        )
                        updated_email = email
                    if not updated_name and display_name:
                        connection.execute(
                            "UPDATE accounts SET display_name = ? WHERE account_id = ?",
                            (display_name, existing.account_id),
                        )
                        updated_name = display_name
                    return Account(
                        account_id=existing.account_id,
                        provider=existing.provider,
                        subject=existing.subject,
                        display_name=updated_name,
                        email=updated_email,
                        is_platform_admin=existing.is_platform_admin,
                    )

                connection.execute(
                    """
                    INSERT INTO accounts
                        (account_id, provider, subject, display_name, email, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (new_id, provider, subject, display_name, email, _now()),
                )
                self._insert_membership(
                    connection,
                    new_id,
                    INDEPENDENT_INSTITUTION_ID,
                    STUDENT,
                    ACTIVE,
                )
        except sqlite3.IntegrityError:
            existing = self._account_by_subject(provider, subject)
            if existing is not None:
                return existing
            raise

        return self.get_account(new_id)

    def get_account(self, account_id: str) -> Account:
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT account_id, provider, subject, display_name, email, "
                "is_platform_admin FROM accounts WHERE account_id = ?",
                (account_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown account: {account_id}")

        return _account(row)

    def set_display_name(self, account_id: str, display_name: str) -> Account:
        """Set the name Tinsel shows for an account."""

        name = " ".join(display_name.split())

        if not name:
            raise DirectoryError("Name cannot be empty")

        if len(name) > MAX_NAME_LENGTH:
            raise DirectoryError("Name is too long")

        self.get_account(account_id)

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE accounts SET display_name = ? WHERE account_id = ?",
                (name, account_id),
            )

        return self.get_account(account_id)

    def make_platform_admin(self, account_id: str) -> Account:
        """Grant Tinsel admin rights. Only done from the command line."""

        self.get_account(account_id)

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE accounts SET is_platform_admin = 1 WHERE account_id = ?",
                (account_id,),
            )

        return self.get_account(account_id)

    def recent_accounts(self, limit: int = 20) -> list[Account]:
        """Newest signed-in accounts, simulated demo people left out."""

        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT account_id, provider, subject, display_name, email, "
                "is_platform_admin FROM accounts WHERE provider != 'demo' "
                "ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()

        return [_account(row) for row in rows]

    def accounts_by_email(self, email: str) -> list[Account]:
        """Accounts whose email matches, ignoring case (admin scripts)."""

        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT account_id, provider, subject, display_name, email, "
                "is_platform_admin FROM accounts "
                "WHERE lower(email) = lower(?) AND email != ''",
                (email.strip(),),
            ).fetchall()

        return [_account(row) for row in rows]

    def _account_by_subject(self, provider: str, subject: str) -> Account | None:
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT account_id, provider, subject, display_name, email, "
                "is_platform_admin FROM accounts WHERE provider = ? AND subject = ?",
                (provider, subject),
            ).fetchone()

        return _account(row) if row is not None else None

    # Memberships

    def memberships(self, account_id: str) -> list[Membership]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {_MEMBERSHIP_COLUMNS} "
                "FROM memberships WHERE account_id = ? ORDER BY created_at, role",
                (account_id,),
            ).fetchall()

        return [Membership(**dict(row)) for row in rows]

    def active_membership(
        self,
        account_id: str,
        institution_id: str,
    ) -> Membership | None:
        """Return the account's active membership in an active institution.

        When the account holds several active roles there, the most privileged
        one is returned.
        """

        try:
            institution = self.get_institution(institution_id)
        except KeyError:
            return None

        if institution.status != ACTIVE:
            return None

        active = [
            membership
            for membership in self.memberships(account_id)
            if membership.institution_id == institution_id
            and membership.status == ACTIVE
        ]

        if not active:
            return None

        return max(active, key=lambda membership: ROLES.index(membership.role))

    def add_member(
        self,
        account_id: str,
        institution_id: str,
        role: str,
        status: str = ACTIVE,
        decided_by: str | None = None,
    ) -> Membership:
        """Add a membership directly (onboarding, tests, admin tools)."""

        if role not in ROLES:
            raise DirectoryError(f"Unknown role: {role}")

        self.get_account(account_id)
        self.get_institution(institution_id)

        try:
            with closing(self.connect()) as connection, connection:
                membership_id = self._insert_membership(
                    connection,
                    account_id,
                    institution_id,
                    role,
                    status,
                    decided_by,
                )
        except sqlite3.IntegrityError as exc:
            raise DirectoryError("That membership already exists") from exc

        return self.get_membership(membership_id)

    def request_to_join(
        self,
        account_id: str,
        institution_id: str,
        class_level: str = "",
    ) -> Membership:
        """Ask to join an active school as a student; a teacher or admin decides.

        ``class_level`` is the class the student says they are in. It waits
        for the same teacher decision as the request itself.
        """

        validate_class_level(class_level, allow_empty=True)
        institution = self.get_institution(institution_id)

        if institution.kind != SCHOOL or institution.status != ACTIVE:
            raise DirectoryError("You can only join an active school")

        membership = self.add_member(account_id, institution_id, STUDENT, PENDING)

        if not class_level:
            return membership

        self._set_classes(membership.membership_id, "", class_level)
        return self.get_membership(membership.membership_id)

    def pending_requests(self, institution_id: str) -> list[Membership]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {_MEMBERSHIP_COLUMNS} "
                "FROM memberships WHERE institution_id = ? AND status = 'pending' "
                "ORDER BY created_at",
                (institution_id,),
            ).fetchall()

        return [Membership(**dict(row)) for row in rows]

    def decide_request(
        self,
        membership_id: str,
        approve: bool,
        decided_by: str,
    ) -> Membership:
        """Approve or reject a pending join request.

        Only a teacher or school admin of that school, or a Tinsel admin, may
        decide.
        """

        membership = self.get_membership(membership_id)

        if membership.status != PENDING:
            raise DirectoryError("This request has already been decided")

        if not self.can_manage(decided_by, membership.institution_id):
            raise PermissionError("Not allowed to decide requests for this school")

        if membership.role != STUDENT:
            decider_account = self.get_account(decided_by)
            decider_membership = self.active_membership(
                decided_by, membership.institution_id
            )
            if not decider_account.is_platform_admin and (
                decider_membership is None or decider_membership.role != SCHOOL_ADMIN
            ):
                raise PermissionError(
                    "Only a school admin may decide staff membership requests"
                )

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET status = ?, decided_by = ? "
                "WHERE membership_id = ?",
                (ACTIVE if approve else REJECTED, decided_by, membership_id),
            )

            # Approving a student also confirms the class they asked for, since
            # the teacher saw it on the same request.
            if approve and membership.requested_class_level:
                connection.execute(
                    "UPDATE memberships SET class_level = requested_class_level, "
                    "requested_class_level = '' WHERE membership_id = ?",
                    (membership_id,),
                )

        return self.get_membership(membership_id)

    # Classes

    def choose_class(
        self,
        account_id: str,
        membership_id: str,
        class_level: str,
    ) -> Membership:
        """A student chooses their own class.

        In Tinsel Independent the class applies at once. In a school it becomes
        a request that a teacher or school admin confirms; choosing the class
        already confirmed withdraws any request.
        """

        validate_class_level(class_level)
        membership = self.get_membership(membership_id)

        if membership.account_id != account_id:
            # Do not reveal whether another account's membership exists.
            raise KeyError(f"Unknown membership: {membership_id}")

        if membership.role != STUDENT:
            raise DirectoryError("Only students choose a class")

        if membership.status == REJECTED:
            raise DirectoryError("This membership was declined")

        if membership.status == SUSPENDED:
            raise DirectoryError("Your school has suspended this membership")

        kind = self.get_institution(membership.institution_id).kind

        if kind == INDEPENDENT or class_level == membership.class_level:
            self._set_classes(membership_id, class_level, "")
        else:
            self._set_classes(membership_id, membership.class_level, class_level)

        return self.get_membership(membership_id)

    def decide_class_request(
        self,
        membership_id: str,
        approve: bool,
        decided_by: str,
    ) -> Membership:
        """Confirm or decline a student's requested class."""

        membership = self.get_membership(membership_id)

        if not self.can_manage(decided_by, membership.institution_id):
            raise PermissionError("Not allowed to decide classes for this school")

        if membership.role != STUDENT:
            raise DirectoryError("Only students have a class")

        if membership.status == REJECTED:
            raise DirectoryError("This membership was declined")

        if membership.status == SUSPENDED or not membership.requested_class_level:
            raise DirectoryError("There is no class change waiting for a decision")

        if approve:
            self._set_classes(membership_id, membership.requested_class_level, "")
        else:
            self._set_classes(membership_id, membership.class_level, "")

        return self.get_membership(membership_id)

    def assign_class(
        self,
        membership_id: str,
        class_level: str,
        assigned_by: str,
    ) -> Membership:
        """A teacher or school admin sets a student's class directly.

        This also settles any class change the student had requested.
        """

        validate_class_level(class_level)
        membership = self.get_membership(membership_id)

        if not self.can_manage(assigned_by, membership.institution_id):
            raise PermissionError("Not allowed to set classes for this school")

        if membership.role != STUDENT or membership.status in (REJECTED, SUSPENDED):
            raise DirectoryError("Only current students have a class")

        self._set_classes(membership_id, class_level, "")
        return self.get_membership(membership_id)

    def students(self, institution_id: str) -> list[StudentRecord]:
        """Current, waiting and suspended students of an institution, by name."""

        self.get_institution(institution_id)

        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT m.membership_id, a.display_name, m.status,
                       m.class_level, m.requested_class_level,
                       m.suspended_at, m.suspended_by_role,
                       COALESCE(s.display_name, '') AS suspended_by_name
                FROM memberships m
                JOIN accounts a ON a.account_id = m.account_id
                LEFT JOIN accounts s ON s.account_id = m.suspended_by
                WHERE m.institution_id = ? AND m.role = 'student'
                  AND m.status IN ('pending', 'active', 'suspended')
                ORDER BY a.display_name COLLATE NOCASE, m.membership_id
                """,
                (institution_id,),
            ).fetchall()

        return [StudentRecord(**dict(row)) for row in rows]

    def roster(self, institution_id: str) -> list[RosterEntry]:
        """Active students with the class they are taught at, by name."""

        self.get_institution(institution_id)

        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT m.membership_id, m.account_id, a.display_name,
                       m.class_level, m.requested_class_level
                FROM memberships m
                JOIN accounts a ON a.account_id = m.account_id
                WHERE m.institution_id = ? AND m.role = 'student'
                  AND m.status = 'active'
                ORDER BY a.display_name COLLATE NOCASE, m.membership_id
                """,
                (institution_id,),
            ).fetchall()

        return [
            RosterEntry(
                membership_id=row["membership_id"],
                account_id=row["account_id"],
                display_name=row["display_name"],
                class_level=row["class_level"] or row["requested_class_level"],
                awaiting_confirmation=not row["class_level"]
                and bool(row["requested_class_level"]),
            )
            for row in rows
        ]

    # Suspending students

    def suspend_student(self, membership_id: str, suspended_by: str) -> Membership:
        """Pause a student's membership of their school.

        A suspended student loses access to the school (its lessons, class and
        teachers' view) but keeps learning in Tinsel Independent. Nothing is
        deleted: their school learning records stay in the school's database
        and come back when they are reinstated.

        School admins may suspend any student of their school; teachers only
        students in the classes they teach.
        """

        membership = self.get_membership(membership_id)
        role = self._discipline_role(suspended_by, membership, "suspend")

        if membership.status == PENDING:
            raise DirectoryError(
                "This student is still asking to join. Decline the request instead."
            )

        if membership.status != ACTIVE:
            raise DirectoryError("Only current students can be suspended")

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET status = 'suspended', suspended_by = ?, "
                "suspended_by_role = ?, suspended_at = ? WHERE membership_id = ?",
                (suspended_by, role, _now(), membership_id),
            )

        return self.get_membership(membership_id)

    def reinstate_student(
        self,
        membership_id: str,
        reinstated_by: str,
    ) -> Membership:
        """Lift a suspension. The student's records and class are as they were.

        Same people as ``suspend_student``, except that only a school admin
        can lift a suspension a school admin made.
        """

        membership = self.get_membership(membership_id)
        role = self._discipline_role(reinstated_by, membership, "reinstate")

        if membership.status != SUSPENDED:
            raise DirectoryError("This student is not suspended")

        with closing(self.connect()) as connection:
            suspended_by_role = connection.execute(
                "SELECT suspended_by_role FROM memberships WHERE membership_id = ?",
                (membership_id,),
            ).fetchone()["suspended_by_role"]

        if suspended_by_role == SCHOOL_ADMIN and role != SCHOOL_ADMIN:
            raise PermissionError(
                "A school admin suspended this student, so only a school admin "
                "can reinstate them"
            )

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET status = 'active', suspended_by = '', "
                "suspended_by_role = '', suspended_at = 0 WHERE membership_id = ?",
                (membership_id,),
            )

        return self.get_membership(membership_id)

    def _discipline_role(
        self,
        account_id: str,
        membership: Membership,
        action: str,
    ) -> str:
        """The staff role that lets an account suspend or reinstate a student.

        Raises PermissionError when the account may not. Tinsel admins have no
        say over who is in a school unless they also hold a staff role there.
        """

        if membership.role != STUDENT:
            raise DirectoryError("Only students can be suspended")

        staff = self.active_membership(account_id, membership.institution_id)

        if staff is not None and staff.role == SCHOOL_ADMIN:
            return SCHOOL_ADMIN

        if staff is not None and staff.role == TEACHER:
            if membership.effective_class_level in self.teacher_classes(
                staff.membership_id
            ):
                return TEACHER

            raise PermissionError(
                f"You can only {action} students in the classes you teach"
            )

        raise PermissionError(f"Not allowed to {action} students of this school")

    # Names for the audit log

    def account_names(self, account_ids: Iterable[str]) -> dict[str, str]:
        """Display name (else email) per account ID; unknown IDs left out."""

        return self._names(
            "SELECT account_id, COALESCE(NULLIF(display_name, ''), email) "
            "FROM accounts WHERE account_id IN ({ids})",
            account_ids,
        )

    def membership_names(self, membership_ids: Iterable[str]) -> dict[str, str]:
        """Display name per membership ID; deleted memberships left out."""

        return self._names(
            "SELECT m.membership_id, a.display_name FROM memberships m "
            "JOIN accounts a ON a.account_id = m.account_id "
            "WHERE m.membership_id IN ({ids})",
            membership_ids,
        )

    def _names(self, query: str, ids: Iterable[str]) -> dict[str, str]:
        wanted = sorted({item for item in ids if item})

        if not wanted:
            return {}

        with closing(self.connect()) as connection:
            rows = connection.execute(
                query.format(ids=", ".join("?" for _ in wanted)), wanted
            ).fetchall()

        return {row[0]: row[1] for row in rows}

    # Staff

    def is_school_admin(self, account_id: str, institution_id: str) -> bool:
        membership = self.active_membership(account_id, institution_id)
        return membership is not None and membership.role == SCHOOL_ADMIN

    def teacher_classes(self, membership_id: str) -> tuple[str, ...]:
        """The classes a teacher membership teaches, in school order."""

        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT class_level FROM teacher_classes WHERE membership_id = ?",
                (membership_id,),
            ).fetchall()

        levels = {row["class_level"] for row in rows}
        return tuple(level for level in CLASS_LEVELS if level in levels)

    def set_teacher_classes(
        self,
        membership_id: str,
        class_levels: list[str] | tuple[str, ...],
        set_by: str,
    ) -> tuple[str, ...]:
        """A school admin links a teacher to the classes they teach."""

        for level in class_levels:
            validate_class_level(level)

        membership = self.get_membership(membership_id)

        if not self.is_school_admin(set_by, membership.institution_id):
            raise PermissionError("Only a school admin links teachers to classes")

        if membership.role != TEACHER or membership.status != ACTIVE:
            raise DirectoryError("Only current teachers teach classes")

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "DELETE FROM teacher_classes WHERE membership_id = ?",
                (membership_id,),
            )
            connection.executemany(
                "INSERT INTO teacher_classes (membership_id, class_level) "
                "VALUES (?, ?)",
                [(membership_id, level) for level in set(class_levels)],
            )

        return self.teacher_classes(membership_id)

    def visible_classes(self, account_id: str, institution_id: str) -> tuple[str, ...]:
        """Classes whose learning records the account may see in a school.

        School admins see every class; teachers see the classes they are
        linked to; anyone else (students, Tinsel admins without a staff role)
        sees none. Tinsel admins do not read schools' learner data.
        """

        membership = self.active_membership(account_id, institution_id)

        if membership is None:
            return ()

        if membership.role == SCHOOL_ADMIN:
            return CLASS_LEVELS

        if membership.role == TEACHER:
            return self.teacher_classes(membership.membership_id)

        return ()

    def staff(self, institution_id: str) -> list[StaffRecord]:
        """Active teachers and school admins, admins first, then by name."""

        self.get_institution(institution_id)

        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT m.membership_id, a.display_name, a.email, m.role
                FROM memberships m
                JOIN accounts a ON a.account_id = m.account_id
                WHERE m.institution_id = ? AND m.status = 'active'
                  AND m.role IN ('teacher', 'school_admin')
                ORDER BY m.role != 'school_admin', a.display_name COLLATE NOCASE
                """,
                (institution_id,),
            ).fetchall()

        return [
            StaffRecord(
                membership_id=row["membership_id"],
                display_name=row["display_name"],
                email=row["email"],
                role=row["role"],
                classes=(
                    self.teacher_classes(row["membership_id"])
                    if row["role"] == TEACHER
                    else ()
                ),
            )
            for row in rows
        ]

    def institution_summaries(self) -> list[InstitutionSummary]:
        """Every institution with member counts (Tinsel admin overview)."""

        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT i.institution_id, i.name, i.kind, i.status,
                  COALESCE(SUM(m.role = 'student' AND m.status = 'active'), 0)
                    AS students,
                  COALESCE(SUM(m.role = 'teacher' AND m.status = 'active'), 0)
                    AS teachers,
                  COALESCE(SUM(m.role = 'school_admin' AND m.status = 'active'), 0)
                    AS school_admins,
                  COALESCE(SUM(m.role = 'student' AND m.status = 'pending'), 0)
                    AS pending_requests
                FROM institutions i
                LEFT JOIN memberships m ON m.institution_id = i.institution_id
                GROUP BY i.institution_id
                ORDER BY i.kind DESC, i.name COLLATE NOCASE
                """
            ).fetchall()

        return [InstitutionSummary(**dict(row)) for row in rows]

    def _set_classes(
        self,
        membership_id: str,
        class_level: str,
        requested_class_level: str,
    ) -> None:
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE memberships SET class_level = ?, requested_class_level = ? "
                "WHERE membership_id = ?",
                (class_level, requested_class_level, membership_id),
            )

    # Invite codes

    def create_invite_code(
        self,
        institution_id: str,
        role: str,
        created_by: str,
        valid_days: int = 30,
        max_uses: int | None = None,
    ) -> InviteCode:
        """Issue a code that makes whoever redeems it an active member.

        Teachers can issue student codes; school admins can issue student and
        teacher codes.
        """

        if role not in (STUDENT, TEACHER):
            raise DirectoryError("Invite codes are for students or teachers")

        if valid_days <= 0:
            raise DirectoryError("valid_days must be positive")

        if self.get_institution(institution_id).kind != SCHOOL:
            raise DirectoryError("Invite codes are only issued for schools")

        issuer = self.active_membership(created_by, institution_id)
        account = self.get_account(created_by)
        allowed = account.is_platform_admin or (
            issuer is not None
            and (
                issuer.role == SCHOOL_ADMIN
                or (issuer.role == TEACHER and role == STUDENT)
            )
        )

        if not allowed:
            raise PermissionError("Not allowed to issue this invite code")

        code = "-".join(
            "".join(secrets.choice(_CODE_ALPHABET) for _ in range(4)) for _ in range(2)
        )

        with closing(self.connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO invite_codes
                    (code, institution_id, role, created_by, expires_at, max_uses)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    institution_id,
                    role,
                    created_by,
                    _now() + valid_days * 86_400,
                    max_uses,
                ),
            )

        return self._invite(code)

    def invite_codes(self, institution_id: str) -> list[InviteCode]:
        """Codes for a school that can still be used, newest expiry first."""

        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT code, institution_id, role, expires_at, max_uses, uses "
                "FROM invite_codes WHERE institution_id = ? AND expires_at >= ? "
                "AND (max_uses IS NULL OR uses < max_uses) "
                "ORDER BY expires_at DESC",
                (institution_id, _now()),
            ).fetchall()

        return [InviteCode(**dict(row)) for row in rows]

    def get_invite_code(self, code: str) -> InviteCode:
        """Look up a code as a person would type it (KeyError if unknown)."""

        return self._invite(code.strip().upper())

    def revoke_invite_code(self, code: str, revoked_by: str) -> InviteCode:
        """Stop a code working at once. School admins of its school only."""

        invite = self._invite(code.strip().upper())

        if not self.is_school_admin(revoked_by, invite.institution_id):
            raise PermissionError("Only a school admin revokes invite codes")

        with closing(self.connect()) as connection, connection:
            connection.execute(
                "UPDATE invite_codes SET expires_at = ? WHERE code = ?",
                (_now() - 1, invite.code),
            )

        return self._invite(invite.code)

    def redeem_invite_code(self, account_id: str, code: str) -> Membership:
        """Join a school with an invite code."""

        normalized = code.strip().upper()
        now = _now()

        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            invite_row = connection.execute(
                "SELECT code, institution_id, role, expires_at, "
                "max_uses, uses FROM invite_codes WHERE code = ?",
                (normalized,),
            ).fetchone()

            if invite_row is None:
                raise DirectoryError("Invite code not recognised")

            invite = InviteCode(**dict(invite_row))

            if invite.expires_at < now:
                raise DirectoryError("Invite code has expired")

            if invite.max_uses is not None and invite.uses >= invite.max_uses:
                raise DirectoryError("Invite code has no uses left")

            inst_row = connection.execute(
                "SELECT status FROM institutions WHERE institution_id = ?",
                (invite.institution_id,),
            ).fetchone()

            if inst_row is None:
                raise KeyError(f"Unknown institution: {invite.institution_id}")

            if inst_row["status"] != ACTIVE:
                raise DirectoryError("This school is not active")

            existing_row = connection.execute(
                f"SELECT {_MEMBERSHIP_COLUMNS} FROM memberships "
                "WHERE account_id = ? AND institution_id = ? AND role = ?",
                (account_id, invite.institution_id, invite.role),
            ).fetchone()

            if existing_row is not None:
                existing_status = existing_row["status"]
                if existing_status == ACTIVE:
                    raise DirectoryError("You are already a member of this school")
                if existing_status == SUSPENDED:
                    raise DirectoryError(
                        "Your school has suspended your membership. "
                        "Ask your school to reinstate you."
                    )
                if existing_status == REJECTED:
                    raise DirectoryError("Your membership for this school was declined")

                cursor = connection.execute(
                    "UPDATE invite_codes SET uses = uses + 1 "
                    "WHERE code = ? AND expires_at >= ? "
                    "AND (max_uses IS NULL OR uses < max_uses)",
                    (normalized, now),
                )
                if cursor.rowcount != 1:
                    raise DirectoryError("Invite code has no uses left")

                membership_id = existing_row["membership_id"]
                connection.execute(
                    "UPDATE memberships SET status = 'active', decided_by = NULL "
                    "WHERE membership_id = ?",
                    (membership_id,),
                )
            else:
                cursor = connection.execute(
                    "UPDATE invite_codes SET uses = uses + 1 "
                    "WHERE code = ? AND expires_at >= ? "
                    "AND (max_uses IS NULL OR uses < max_uses)",
                    (normalized, now),
                )
                if cursor.rowcount != 1:
                    raise DirectoryError("Invite code has no uses left")

                membership_id = self._insert_membership(
                    connection,
                    account_id,
                    invite.institution_id,
                    invite.role,
                    ACTIVE,
                )

        return self.get_membership(membership_id)

    # Helpers

    def can_manage(self, account_id: str, institution_id: str) -> bool:
        if self.get_account(account_id).is_platform_admin:
            return True

        membership = self.active_membership(account_id, institution_id)
        return membership is not None and membership.role in (TEACHER, SCHOOL_ADMIN)

    def _insert_membership(
        self,
        connection: sqlite3.Connection,
        account_id: str,
        institution_id: str,
        role: str,
        status: str,
        decided_by: str | None = None,
    ) -> str:
        membership_id = uuid.uuid4().hex
        connection.execute(
            """
            INSERT INTO memberships (
                membership_id, account_id, institution_id, role, status,
                created_at, decided_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                membership_id,
                account_id,
                institution_id,
                role,
                status,
                _now(),
                decided_by,
            ),
        )
        return membership_id

    def get_membership(self, membership_id: str) -> Membership:
        with closing(self.connect()) as connection:
            row = connection.execute(
                f"SELECT {_MEMBERSHIP_COLUMNS} "
                "FROM memberships WHERE membership_id = ?",
                (membership_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown membership: {membership_id}")

        return Membership(**dict(row))

    def _invite(self, code: str) -> InviteCode:
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT code, institution_id, role, expires_at, max_uses, uses "
                "FROM invite_codes WHERE code = ?",
                (code,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Unknown invite code: {code}")

        return InviteCode(**dict(row))


_MEMBERSHIP_COLUMNS = (
    "membership_id, account_id, institution_id, role, status, "
    "class_level, requested_class_level"
)

# Columns added after the first release, for directories created earlier.
_LATER_COLUMNS = {
    "memberships": {
        "class_level": "TEXT NOT NULL DEFAULT ''",
        "requested_class_level": "TEXT NOT NULL DEFAULT ''",
        "suspended_by": "TEXT NOT NULL DEFAULT ''",
        "suspended_by_role": "TEXT NOT NULL DEFAULT ''",
        "suspended_at": "INTEGER NOT NULL DEFAULT 0",
    },
}


def _allow_suspended_memberships(path: Path) -> None:
    """Rebuild an older memberships table so its status may be 'suspended'.

    SQLite cannot change a CHECK constraint in place, so this follows SQLite's
    documented table-rebuild steps, in one transaction: create the new table,
    copy every row, drop the old table, rename the new one. Rows, IDs and the
    teacher_classes links are kept as they are. Directories created with the
    current schema are left untouched.
    """

    def current_definition(connection: sqlite3.Connection) -> str:
        row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' "
            "AND name = 'memberships'"
        ).fetchone()
        return row[0] if row is not None else ""

    with closing(sqlite3.connect(path, isolation_level=None)) as connection:
        if _SUSPENDED_CHECK in current_definition(connection):
            return

        snapshot_before_upgrade(path)

        # Must be set outside a transaction; the old table is dropped while
        # teacher_classes still refers to it by name.
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN IMMEDIATE")

        try:
            # Another process may have upgraded it while we waited.
            if _SUSPENDED_CHECK not in current_definition(connection):
                columns = ", ".join(
                    row[1]
                    for row in connection.execute("PRAGMA table_info(memberships)")
                )
                connection.execute(
                    f"CREATE TABLE memberships_upgrade ({_MEMBERSHIPS_TABLE})"
                )
                connection.execute(
                    f"INSERT INTO memberships_upgrade ({columns}) "
                    f"SELECT {columns} FROM memberships"
                )
                connection.execute("DROP TABLE memberships")
                connection.execute(
                    "ALTER TABLE memberships_upgrade RENAME TO memberships"
                )
                for statement in _MEMBERSHIP_INDEXES.split(";"):
                    if statement.strip():
                        connection.execute(statement)

                problems = connection.execute("PRAGMA foreign_key_check").fetchall()

                if problems:
                    raise sqlite3.IntegrityError(
                        f"Directory upgrade found broken links: {problems[:5]}"
                    )

            connection.execute("COMMIT")
        except BaseException:
            connection.execute("ROLLBACK")
            raise


def _add_missing_columns(connection: sqlite3.Connection, path: Path) -> None:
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

    if missing:
        snapshot_before_upgrade(path)

    for table, name, definition in missing:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def _account(row: sqlite3.Row) -> Account:
    return Account(
        account_id=row["account_id"],
        provider=row["provider"],
        subject=row["subject"],
        display_name=row["display_name"],
        email=row["email"],
        is_platform_admin=bool(row["is_platform_admin"]),
    )


def _now() -> int:
    return int(time.time())
