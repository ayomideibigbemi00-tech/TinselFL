"""Schools suspending and reinstating students (directory rules)."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    PENDING,
    SCHOOL_ADMIN,
    STUDENT,
    SUSPENDED,
    TEACHER,
    Directory,
    DirectoryError,
)

SCHOOL_ID = "hill_school"


@pytest.fixture
def directory(tmp_path):
    directory = Directory(tmp_path / "directory.db", tmp_path / "institutions")
    directory.initialize()
    directory.create_school(SCHOOL_ID, "Hill School", status=ACTIVE)
    return directory


def person(directory, name, role=None, class_level="", classes=()):
    """An account; with a role, also a membership of the school."""

    directory.sign_in("test", name, display_name=name.title(), account_id=name)

    if role is None:
        return None

    membership = directory.add_member(name, SCHOOL_ID, role)

    if role == STUDENT and class_level:
        directory.assign_class(membership.membership_id, class_level, "head")

    if role == TEACHER:
        directory.set_teacher_classes(membership.membership_id, classes, "head")

    return directory.get_membership(membership.membership_id)


@pytest.fixture
def school(directory):
    person(directory, "head", SCHOOL_ADMIN)
    person(directory, "tutor", TEACHER, classes=("jss1",))
    return {
        "ada": person(directory, "ada", STUDENT, "jss1"),
        "ben": person(directory, "ben", STUDENT, "ss2"),
    }


def test_school_admin_suspends_any_student_and_records_are_kept(directory, school):
    ben = school["ben"]

    suspended = directory.suspend_student(ben.membership_id, "head")

    assert suspended.status == SUSPENDED
    # Class kept, school access gone, independent learning untouched.
    assert suspended.class_level == "ss2"
    assert directory.active_membership("ben", SCHOOL_ID) is None
    assert directory.active_membership("ben", INDEPENDENT_INSTITUTION_ID) is not None
    assert "ben" not in {entry.account_id for entry in directory.roster(SCHOOL_ID)}

    record = next(
        item
        for item in directory.students(SCHOOL_ID)
        if item.membership_id == ben.membership_id
    )
    assert record.status == SUSPENDED
    assert record.suspended_by_name == "Head"
    assert record.suspended_by_role == SCHOOL_ADMIN
    assert record.suspended_at > 0


def test_reinstating_restores_the_same_membership(directory, school):
    ada = school["ada"]
    directory.suspend_student(ada.membership_id, "head")

    reinstated = directory.reinstate_student(ada.membership_id, "head")

    assert reinstated.membership_id == ada.membership_id
    assert reinstated.status == ACTIVE
    assert reinstated.class_level == "jss1"
    assert directory.active_membership("ada", SCHOOL_ID) is not None
    record = next(
        item
        for item in directory.students(SCHOOL_ID)
        if item.membership_id == ada.membership_id
    )
    assert (record.suspended_at, record.suspended_by_name) == (0, "")


def test_teacher_suspends_only_students_in_classes_they_teach(directory, school):
    with pytest.raises(PermissionError, match="classes you teach"):
        directory.suspend_student(school["ben"].membership_id, "tutor")

    suspended = directory.suspend_student(school["ada"].membership_id, "tutor")

    assert suspended.status == SUSPENDED


def test_teacher_scope_uses_the_class_a_student_asked_for(directory, school):
    cara = person(directory, "cara", STUDENT)
    directory.choose_class("cara", cara.membership_id, "jss1")

    assert directory.suspend_student(cara.membership_id, "tutor").status == SUSPENDED


def test_teacher_cannot_lift_a_school_admins_suspension(directory, school):
    ada = school["ada"]
    directory.suspend_student(ada.membership_id, "head")

    with pytest.raises(PermissionError, match="only a school admin"):
        directory.reinstate_student(ada.membership_id, "tutor")

    assert directory.reinstate_student(ada.membership_id, "head").status == ACTIVE


def test_teacher_and_admin_can_lift_a_teachers_suspension(directory, school):
    ada = school["ada"]

    directory.suspend_student(ada.membership_id, "tutor")
    assert directory.reinstate_student(ada.membership_id, "tutor").status == ACTIVE

    directory.suspend_student(ada.membership_id, "tutor")
    assert directory.reinstate_student(ada.membership_id, "head").status == ACTIVE


def test_students_outsiders_and_tinsel_admins_cannot_suspend(directory, school):
    person(directory, "outsider")
    person(directory, "tinsel")
    directory.make_platform_admin("tinsel")
    other = Directory(directory.path, directory.institutions_directory)
    other.create_school("other_school", "Other School", status=ACTIVE)
    directory.sign_in("test", "rival", account_id="rival")
    directory.add_member("rival", "other_school", SCHOOL_ADMIN)

    for actor in ("ben", "outsider", "tinsel", "rival"):
        with pytest.raises(PermissionError):
            directory.suspend_student(school["ada"].membership_id, actor)


def test_only_current_students_can_be_suspended(directory, school):
    asking = person(directory, "dan")
    asking = directory.request_to_join("dan", SCHOOL_ID, "jss1")
    teacher = directory.active_membership("tutor", SCHOOL_ID)

    with pytest.raises(DirectoryError, match="Decline the request"):
        directory.suspend_student(asking.membership_id, "head")

    with pytest.raises(DirectoryError, match="Only students"):
        directory.suspend_student(teacher.membership_id, "head")

    directory.suspend_student(school["ada"].membership_id, "head")

    with pytest.raises(DirectoryError, match="Only current students"):
        directory.suspend_student(school["ada"].membership_id, "head")

    with pytest.raises(DirectoryError, match="not suspended"):
        directory.reinstate_student(school["ben"].membership_id, "head")


def test_suspended_student_cannot_rejoin_or_change_class_themselves(directory, school):
    ada = school["ada"]
    code = directory.create_invite_code(SCHOOL_ID, STUDENT, "head")
    directory.suspend_student(ada.membership_id, "head")

    with pytest.raises(DirectoryError, match="suspended"):
        directory.redeem_invite_code("ada", code.code)

    with pytest.raises(DirectoryError):
        directory.request_to_join("ada", SCHOOL_ID, "jss1")

    with pytest.raises(DirectoryError, match="suspended"):
        directory.choose_class("ada", ada.membership_id, "jss2")

    with pytest.raises(DirectoryError):
        directory.assign_class(ada.membership_id, "jss2", "head")

    assert directory.get_membership(ada.membership_id).status == SUSPENDED
    assert directory.get_invite_code(code.code).uses == 0


def test_suspended_students_are_not_counted_as_members(directory, school):
    directory.suspend_student(school["ada"].membership_id, "head")

    summary = next(
        item
        for item in directory.institution_summaries()
        if item.institution_id == SCHOOL_ID
    )

    assert summary.students == 1
    assert {item.status for item in directory.students(SCHOOL_ID)} == {
        ACTIVE,
        SUSPENDED,
    }
    assert PENDING not in {item.status for item in directory.students(SCHOOL_ID)}


# Directories created before students could be suspended.

_OLD_MEMBERSHIPS = """
CREATE TABLE memberships (
    membership_id TEXT PRIMARY KEY,
    account_id TEXT NOT NULL REFERENCES accounts(account_id),
    institution_id TEXT NOT NULL REFERENCES institutions(institution_id),
    role TEXT NOT NULL CHECK (role IN ('student', 'teacher', 'school_admin')),
    status TEXT NOT NULL CHECK (status IN ('pending', 'active', 'rejected')),
    created_at INTEGER NOT NULL,
    decided_by TEXT REFERENCES accounts(account_id),
    class_level TEXT NOT NULL DEFAULT '',
    requested_class_level TEXT NOT NULL DEFAULT '',

    UNIQUE (account_id, institution_id, role)
);
CREATE INDEX idx_memberships_account ON memberships(account_id);
CREATE INDEX idx_memberships_institution ON memberships(institution_id);
"""


def test_older_directory_is_upgraded_in_place(tmp_path):
    path = tmp_path / "directory.db"

    # Build the old memberships table first; initialize() then creates the
    # rest around it, as it would on a directory from before this change.
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(_OLD_MEMBERSHIPS)

    directory = Directory(path, tmp_path / "institutions")
    with closing(sqlite3.connect(path)) as connection:
        assert (
            "'suspended'"
            not in connection.execute(
                "SELECT sql FROM sqlite_master WHERE name = 'memberships'"
            ).fetchone()[0]
        )

    directory.initialize()
    directory.create_school(SCHOOL_ID, "Hill School", status=ACTIVE)
    person(directory, "head", SCHOOL_ADMIN)
    tutor = person(directory, "tutor", TEACHER, classes=("jss1",))
    ada = person(directory, "ada", STUDENT, "jss1")

    # A second start finds nothing more to do and keeps everything.
    before = directory.memberships("ada")
    Directory(path, tmp_path / "institutions").initialize()

    assert directory.memberships("ada") == before
    assert directory.teacher_classes(tutor.membership_id) == ("jss1",)
    assert directory.suspend_student(ada.membership_id, "tutor").status == SUSPENDED

    with closing(directory.connect()) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
        assert {"idx_memberships_account", "idx_memberships_institution"} <= names


def test_upgrade_keeps_existing_rows_and_links(tmp_path):
    path = tmp_path / "directory.db"
    directory = Directory(path, tmp_path / "institutions")
    directory.initialize()
    directory.create_school(SCHOOL_ID, "Hill School", status=ACTIVE)
    person(directory, "head", SCHOOL_ADMIN)
    tutor = person(directory, "tutor", TEACHER, classes=("jss1", "ss2"))
    ada = person(directory, "ada", STUDENT, "jss1")

    # Put the table back to its old shape, rows and all.
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        # Keep teacher_classes pointing at "memberships" through the rename.
        connection.execute("PRAGMA legacy_alter_table = ON")
        with connection:
            connection.execute("ALTER TABLE memberships RENAME TO kept")
            connection.executescript(
                _OLD_MEMBERSHIPS.replace("CREATE INDEX ", "CREATE INDEX old_")
            )
            connection.execute(
                "INSERT INTO memberships SELECT membership_id, account_id, "
                "institution_id, role, status, created_at, decided_by, "
                "class_level, requested_class_level FROM kept"
            )
            connection.execute("DROP TABLE kept")

    count = len(directory.memberships("ada")) + len(directory.memberships("tutor"))
    Directory(path, tmp_path / "institutions").initialize()

    assert (
        len(directory.memberships("ada")) + len(directory.memberships("tutor")) == count
    )
    assert directory.get_membership(ada.membership_id).class_level == "jss1"
    assert directory.teacher_classes(tutor.membership_id) == ("jss1", "ss2")
    assert directory.suspend_student(ada.membership_id, "head").status == SUSPENDED

    with closing(directory.connect()) as connection:
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        # Foreign keys are still enforced on the rebuilt table.
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO memberships (membership_id, account_id, "
                "institution_id, role, status, created_at) "
                "VALUES ('x', 'nobody', 'hill_school', 'student', 'active', 0)"
            )
