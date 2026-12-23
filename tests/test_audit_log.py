"""The audit log of one school."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.audit_log import (
    CHANGES,
    SET_CLASS,
    SUSPENDED_STUDENT,
    VIEWED_CLASS,
    VIEWED_STUDENT,
    VIEWS,
    AuditLog,
)
from tinsel_edu.database import Database


@pytest.fixture
def log(tmp_path):
    database = Database("hill_school", tmp_path)
    database.initialize()
    return AuditLog(database)


def add(log, action, student="", class_level=""):
    log.record(
        action,
        actor_id="tutor",
        actor_role="teacher",
        student_membership_id=student,
        class_level=class_level,
    )


def test_entries_come_newest_first_and_can_be_filtered(log):
    add(log, VIEWED_CLASS, class_level="jss1")
    add(log, VIEWED_STUDENT, "m1")
    add(log, SET_CLASS, "m1", "jss2")
    add(log, SUSPENDED_STUDENT, "m2")

    def actions(**filters):
        return [entry.action for entry in log.entries(**filters)]

    assert actions() == [SUSPENDED_STUDENT, SET_CLASS, VIEWED_STUDENT, VIEWED_CLASS]
    assert actions(actions=VIEWS) == [VIEWED_STUDENT, VIEWED_CLASS]
    assert actions(actions=CHANGES) == [SUSPENDED_STUDENT, SET_CLASS]
    assert actions(student_membership_id="m1") == [SET_CLASS, VIEWED_STUDENT]


def test_pages_follow_on_without_gaps_or_repeats(log):
    for number in range(5):
        add(log, VIEWED_STUDENT, f"m{number}")

    first = log.entries(limit=2)
    second = log.entries(limit=2, before=first[-1].entry_id)

    assert [entry.student_membership_id for entry in first + second] == [
        "m4",
        "m3",
        "m2",
        "m1",
    ]


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit_log SET actor_id = 'someone else'", "DELETE FROM audit_log"],
)
def test_entries_cannot_be_changed_or_removed(log, statement):
    add(log, VIEWED_STUDENT, "m1")

    with (
        closing(log.database.connect()) as connection,
        pytest.raises(sqlite3.IntegrityError, match="cannot be changed"),
    ):
        connection.execute(statement)

    assert [entry.actor_id for entry in log.entries()] == ["tutor"]


def test_an_unknown_action_is_refused(log):
    with pytest.raises(ValueError, match="Unknown audit action"):
        add(log, "peeked")


def test_an_existing_school_gets_the_log_on_start(tmp_path):
    database = Database("old_school", tmp_path)
    database.initialize()
    with closing(database.connect()) as connection, connection:
        connection.execute("DROP TABLE audit_log")

    database.initialize()

    add(AuditLog(database), VIEWED_STUDENT, "m1")
    assert len(AuditLog(database).entries()) == 1
