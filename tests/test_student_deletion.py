"""Deleting a student's data: live databases, server copies and restores."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu import student_deletion
from tinsel_edu.audit_log import DELETED_STUDENT, AuditLog
from tinsel_edu.backup import BackupError, create_backup, find_sources, restore_backup
from tinsel_edu.database import Database
from tinsel_edu.directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    SCHOOL_ADMIN,
    STUDENT,
    TEACHER,
    Directory,
    DirectoryError,
)
from tinsel_edu.student_deletion import (
    LEARNER_TABLES,
    check_account_deletable,
    delete_account,
    delete_from_school,
    reapply_deletions,
)
from tinsel_edu.upgrade_snapshots import snapshot_before_upgrade

HILL = "hill_school"
LAKE = "lake_school"
SECRET = "zebra-crossing-answer"


@pytest.fixture
def directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    directory = Directory()
    directory.initialize()

    for school in (HILL, LAKE):
        directory.create_school(school, school, status=ACTIVE)
        admin = f"head_{school}"
        directory.sign_in("test", admin, admin, account_id=admin)
        directory.add_member(admin, school, SCHOOL_ADMIN)

    for name in ("ada", "ben"):
        directory.sign_in(
            "test", name, f"{name} surname", f"{name}@x.test", account_id=name
        )
        directory.add_member(name, HILL, STUDENT)

        for institution in (HILL, INDEPENDENT_INSTITUTION_ID):
            learn(directory, institution, name)

    return directory


def learn(directory, institution, learner, when=1_000, key=""):
    """One row in every table that holds something about a learner."""

    database = directory.institution_database(institution)
    row = f"{learner}{key}"

    with closing(database.connect()) as connection, connection:
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute(
            "INSERT INTO responses (response_id, learner_id, question_id, "
            "submitted_answer, is_correct, timestamp) VALUES (?, ?, 'q', ?, 1, ?)",
            (row, learner, f"{SECRET}-{learner}", when),
        )
        connection.execute(
            "INSERT INTO interactions VALUES (?, ?, 'c', 'q', 0.5, 1, ?)",
            (row, learner, when),
        )
        connection.execute(
            "INSERT INTO content_completions VALUES (?, ?, 'l', ?)",
            (row, learner, when),
        )
        connection.execute(
            "INSERT INTO question_reports (report_id, question_id, concept_id, "
            "prompt, learner_id, reason, note, created_at) "
            "VALUES (?, 'q', 'c', 'p', ?, 'other', ?, ?)",
            (row, learner, f"{SECRET}-{learner}", when),
        )


def rows(path, learner):
    with closing(sqlite3.connect(path)) as connection:
        return sum(
            connection.execute(
                f"SELECT COUNT(*) FROM {table} WHERE learner_id = ?", (learner,)
            ).fetchone()[0]
            for table in LEARNER_TABLES
        )


def path_of(directory, institution):
    return directory.institution_database(institution).database_path


def membership_of(directory, account, institution=HILL):
    return next(
        item.membership_id
        for item in directory.memberships(account)
        if item.institution_id == institution
    )


def test_every_table_with_a_learner_is_covered(tmp_path):
    """A new table about learners must be added to LEARNER_TABLES."""

    database = Database("any_school", tmp_path)
    database.initialize()

    with closing(database.connect()) as connection:
        tables = [
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        ]
        columns = {
            table: {
                row["name"] for row in connection.execute(f"PRAGMA table_info({table})")
            }
            for table in tables
        }

    with_learner = {name for name, cols in columns.items() if "learner_id" in cols}
    assert with_learner == set(LEARNER_TABLES)
    assert all(time in columns[table] for table, time in LEARNER_TABLES.items())


def test_a_school_admin_deletes_one_student_from_the_school(directory):
    membership_id = membership_of(directory, "ada")

    result = delete_from_school(directory, membership_id, f"head_{HILL}")

    assert result.deleted.total() == 4
    assert result.copies_not_cleaned == []
    assert rows(path_of(directory, HILL), "ada") == 0
    # Another student, and Ada's own independent learning, are untouched.
    assert rows(path_of(directory, HILL), "ben") == 4
    assert rows(path_of(directory, INDEPENDENT_INSTITUTION_ID), "ada") == 4
    assert directory.active_membership("ada", INDEPENDENT_INSTITUTION_ID)
    assert directory.get_account("ada").display_name == "ada surname"

    with pytest.raises(KeyError):
        directory.get_membership(membership_id)
    assert {item.display_name for item in directory.students(HILL)} == {"ben surname"}


def test_deleted_answers_are_not_left_readable_in_the_file(directory):
    path = path_of(directory, HILL)

    delete_from_school(directory, membership_of(directory, "ada"), f"head_{HILL}")

    on_disk = b"".join(
        file.read_bytes()
        for file in path.parent.glob(f"{path.name}*")
        if file.is_file()
    )
    assert f"{SECRET}-ada".encode() not in on_disk
    assert f"{SECRET}-ben".encode() in on_disk


def test_the_deletion_is_logged_without_naming_the_student(directory):
    membership_id = membership_of(directory, "ada")

    delete_from_school(directory, membership_id, f"head_{HILL}")

    (entry,) = AuditLog(directory.institution_database(HILL)).entries()
    assert entry.action == DELETED_STUDENT
    assert entry.actor_id == f"head_{HILL}"
    assert entry.student_membership_id == membership_id
    assert directory.membership_names([membership_id]) == {}


def test_only_that_schools_admin_may_delete(directory):
    directory.sign_in("test", "tutor", account_id="tutor")
    teacher = directory.add_member("tutor", HILL, TEACHER)
    directory.sign_in("test", "boss", account_id="boss")
    directory.make_platform_admin("boss")
    membership_id = membership_of(directory, "ada")

    for account in ("tutor", "boss", "ben", "ada", f"head_{LAKE}"):
        with pytest.raises(PermissionError):
            delete_from_school(directory, membership_id, account)

    with pytest.raises(DirectoryError, match="Only a student"):
        delete_from_school(directory, teacher.membership_id, f"head_{HILL}")

    assert rows(path_of(directory, HILL), "ada") == 4
    assert directory.active_membership("ada", HILL)


def test_an_interrupted_deletion_can_be_run_again(directory, monkeypatch):
    membership_id = membership_of(directory, "ada")

    def fail(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    with monkeypatch.context() as patch:
        patch.setattr(student_deletion.AuditLog, "record", fail)

        with pytest.raises(sqlite3.OperationalError):
            delete_from_school(directory, membership_id, f"head_{HILL}")

    # Log and records are saved together: neither happened. The student is
    # locked out and still listed, so the admin can try again.
    assert rows(path_of(directory, HILL), "ada") == 4
    assert directory.active_membership("ada", HILL) is None
    assert directory.get_membership(membership_id)

    delete_from_school(directory, membership_id, f"head_{HILL}")
    assert rows(path_of(directory, HILL), "ada") == 0


def test_copies_on_the_server_are_cleaned_too(directory, tmp_path):
    hill = path_of(directory, HILL)
    school_copy = snapshot_before_upgrade(hill)
    directory_copy = snapshot_before_upgrade(directory.path)
    aside = tmp_path / "data/restore-aside/20261223-100000-abc123/hill_school.db"
    aside.parent.mkdir(parents=True)
    aside.write_bytes(school_copy.read_bytes())
    modified = school_copy.stat().st_mtime_ns
    membership_id = membership_of(directory, "ada")

    delete_from_school(directory, membership_id, f"head_{HILL}")

    for copy in (school_copy, aside):
        assert rows(copy, "ada") == 0
        assert rows(copy, "ben") == 4
        assert f"{SECRET}-ada".encode() not in copy.read_bytes()
    assert school_copy.stat().st_mtime_ns == modified

    with closing(sqlite3.connect(directory_copy)) as connection:
        assert not connection.execute(
            "SELECT 1 FROM memberships WHERE membership_id = ?", (membership_id,)
        ).fetchall()


def test_a_damaged_copy_is_reported_and_does_not_stop_the_deletion(directory):
    copy = snapshot_before_upgrade(path_of(directory, HILL))
    copy.write_bytes(b"not a database" * 100)

    result = delete_from_school(
        directory, membership_of(directory, "ada"), f"head_{HILL}"
    )

    assert result.copies_not_cleaned == [copy.name]
    assert rows(path_of(directory, HILL), "ada") == 0


def test_deleting_the_account_removes_the_student_everywhere(directory):
    directory.add_member("ada", LAKE, STUDENT)
    learn(directory, LAKE, "ada")

    result = delete_account(directory, "ada")

    assert result.deleted.total() == 12
    for institution in (HILL, LAKE, INDEPENDENT_INSTITUTION_ID):
        assert rows(path_of(directory, institution), "ada") == 0
    with pytest.raises(KeyError):
        directory.get_account("ada")
    assert directory.memberships("ada") == []
    assert b"ada@x.test" not in directory.path.read_bytes()
    # Each school's log shows it.
    (entry,) = AuditLog(directory.institution_database(LAKE)).entries()
    assert (entry.action, entry.actor_role) == (DELETED_STUDENT, "command_line")
    assert directory.get_account("ben")


def test_staff_accounts_are_not_deleted(directory):
    directory.sign_in("test", "boss", account_id="boss")
    directory.make_platform_admin("boss")

    for account in ("boss", f"head_{HILL}"):
        with pytest.raises(DirectoryError, match="staff"):
            check_account_deletable(directory, account)
        with pytest.raises(DirectoryError, match="staff"):
            delete_account(directory, account)


# --------------------------------------------------------------------------
# Restoring a backup from before the deletion


@pytest.fixture(scope="module")
def key():
    from cryptography.hazmat.primitives.asymmetric import rsa

    return rsa.generate_private_key(public_exponent=65537, key_size=3072)


def take_backup(key):
    return create_backup(find_sources(), key.public_key())[0]


@pytest.mark.parametrize("only", [None, [HILL], ["directory"]])
def test_restoring_an_older_backup_does_not_bring_the_student_back(
    directory, key, only
):
    data = take_backup(key)
    membership_id = membership_of(directory, "ada")
    delete_from_school(directory, membership_id, f"head_{HILL}")

    restore_backup(data, key, only=only)

    assert rows(path_of(directory, HILL), "ada") == 0
    assert rows(path_of(directory, HILL), "ben") == 4
    assert rows(path_of(directory, INDEPENDENT_INSTITUTION_ID), "ada") == 4
    with pytest.raises(KeyError):
        directory.get_membership(membership_id)
    # The list itself survived, for the next restore.
    assert len(student_deletion.read_deletions(directory.path)) == 1


def test_restoring_does_not_bring_a_deleted_account_back(directory, key):
    data = take_backup(key)
    delete_account(directory, "ada")

    restore_backup(data, key)

    assert rows(path_of(directory, HILL), "ada") == 0
    assert rows(path_of(directory, INDEPENDENT_INSTITUTION_ID), "ada") == 0
    with pytest.raises(KeyError):
        directory.get_account("ada")
    assert directory.get_account("ben")


def test_a_damaged_directory_can_still_be_restored(directory, key, caplog):
    data = take_backup(key)
    directory.path.write_bytes(b"not a database" * 100)
    for extra in ("-wal", "-shm"):
        directory.path.with_name(directory.path.name + extra).unlink(missing_ok=True)

    restore_backup(data, key)

    assert directory.get_account("ada")
    assert "list of deleted students" in caplog.text


def test_a_damaged_school_does_not_stop_the_others_being_cleaned(directory, key):
    data = take_backup(key)
    delete_account(directory, "ada")
    lake = path_of(directory, LAKE)
    for file in lake.parent.glob(f"{lake.name}-*"):
        file.unlink()
    lake.write_bytes(b"not a database" * 100)

    with pytest.raises(BackupError, match="lake_school.db"):
        restore_backup(data, key, only=["directory", HILL])

    assert rows(path_of(directory, HILL), "ada") == 0
    with pytest.raises(KeyError):
        directory.get_account("ada")


def test_a_student_who_joins_again_keeps_their_new_work(directory):
    delete_from_school(directory, membership_of(directory, "ada"), f"head_{HILL}")
    (deletion,) = student_deletion.read_deletions(directory.path)
    directory.add_member("ada", HILL, STUDENT)
    learn(directory, HILL, "ada", when=deletion.deleted_at + 60, key="new")
    learn(directory, HILL, "ada", when=deletion.deleted_at - 60, key="old")

    assert reapply_deletions(directory) == 4

    assert rows(path_of(directory, HILL), "ada") == 4
    assert directory.active_membership("ada", HILL)


# --------------------------------------------------------------------------
# Command line


def test_the_command_shows_first_and_deletes_only_when_told(directory, capsys):
    assert student_deletion.main(["account", "--email", "ADA@x.test"]) == 0
    shown = capsys.readouterr().out
    assert "ada surname" in shown and "Nothing deleted" in shown
    assert directory.get_account("ada")

    assert (
        student_deletion.main(["account", "--email", "ada@x.test", "--yes-delete"]) == 0
    )
    assert "responses: 2" in capsys.readouterr().out
    with pytest.raises(KeyError):
        directory.get_account("ada")

    assert student_deletion.main(["reapply"]) == 0
    assert "0 rows" in capsys.readouterr().out


def test_the_command_refuses_unknown_and_staff_accounts(directory, capsys):
    assert student_deletion.main(["account", "--email", "nobody@x.test"]) == 1
    assert student_deletion.main(["account", "--account-id", "nobody"]) == 1
    assert student_deletion.main(["account", "--account-id", f"head_{HILL}"]) == 1
    assert "staff" in capsys.readouterr().err


def test_the_command_does_not_create_a_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    assert student_deletion.main(["reapply"]) == 1
    assert not (tmp_path / "data").exists()
