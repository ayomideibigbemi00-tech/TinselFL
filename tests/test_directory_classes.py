"""Tests for students' classes in the platform directory."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    PENDING,
    STUDENT,
    TEACHER,
    Directory,
    DirectoryError,
)


@pytest.fixture
def directory(tmp_path):
    directory = Directory(tmp_path / "directory.db", tmp_path / "institutions")
    directory.initialize()
    directory.create_school("greenfield", "Greenfield Secondary", ACTIVE)
    return directory


def account(directory, name, display_name=""):
    return directory.sign_in("test", name, display_name, account_id=name)


def independent(directory, name):
    return next(
        item
        for item in directory.memberships(name)
        if item.institution_id == INDEPENDENT_INSTITUTION_ID
    )


@pytest.fixture
def teacher(directory):
    account(directory, "ms_bello")
    directory.add_member("ms_bello", "greenfield", TEACHER)
    return "ms_bello"


def test_new_learners_have_no_class(directory):
    account(directory, "ada")

    membership = independent(directory, "ada")

    assert membership.class_level == ""
    assert membership.requested_class_level == ""
    assert membership.effective_class_level == ""


def test_independent_learners_choose_and_change_class_at_once(directory):
    account(directory, "ada")
    membership_id = independent(directory, "ada").membership_id

    chosen = directory.choose_class("ada", membership_id, "ss2")
    assert (chosen.class_level, chosen.requested_class_level) == ("ss2", "")

    changed = directory.choose_class("ada", membership_id, "jss3")
    assert changed.class_level == "jss3"
    assert changed.effective_class_level == "jss3"


def test_unknown_classes_are_refused(directory):
    account(directory, "ada")
    membership_id = independent(directory, "ada").membership_id

    with pytest.raises(ValueError):
        directory.choose_class("ada", membership_id, "primary6")


def test_nobody_chooses_a_class_for_someone_elses_membership(directory):
    account(directory, "ada")
    account(directory, "bola")

    with pytest.raises(KeyError):
        directory.choose_class(
            "bola", independent(directory, "ada").membership_id, "ss1"
        )


def test_school_class_choices_wait_for_a_teacher(directory, teacher):
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)

    requested = directory.choose_class("ada", membership.membership_id, "jss2")

    assert (requested.class_level, requested.requested_class_level) == ("", "jss2")
    # Taught at the requested class while waiting.
    assert requested.effective_class_level == "jss2"

    confirmed = directory.decide_class_request(
        membership.membership_id, approve=True, decided_by=teacher
    )
    assert (confirmed.class_level, confirmed.requested_class_level) == ("jss2", "")


def test_a_declined_class_change_keeps_the_confirmed_class(directory, teacher):
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)
    directory.assign_class(membership.membership_id, "jss2", assigned_by=teacher)
    directory.choose_class("ada", membership.membership_id, "ss3")

    declined = directory.decide_class_request(
        membership.membership_id, approve=False, decided_by=teacher
    )

    assert (declined.class_level, declined.requested_class_level) == ("jss2", "")


def test_choosing_the_confirmed_class_withdraws_a_request(directory, teacher):
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)
    directory.assign_class(membership.membership_id, "jss2", assigned_by=teacher)
    directory.choose_class("ada", membership.membership_id, "jss3")

    withdrawn = directory.choose_class("ada", membership.membership_id, "jss2")

    assert (withdrawn.class_level, withdrawn.requested_class_level) == ("jss2", "")


def test_only_school_staff_decide_or_assign_classes(directory, teacher):
    account(directory, "ada")
    account(directory, "bola")
    directory.add_member("bola", "greenfield", STUDENT)
    membership = directory.add_member("ada", "greenfield", STUDENT)
    directory.choose_class("ada", membership.membership_id, "jss2")

    for actor in ("ada", "bola"):
        with pytest.raises(PermissionError):
            directory.decide_class_request(
                membership.membership_id, approve=True, decided_by=actor
            )

        with pytest.raises(PermissionError):
            directory.assign_class(membership.membership_id, "ss1", assigned_by=actor)


def test_a_teacher_of_another_school_cannot_decide(directory, teacher):
    directory.create_school("riverside", "Riverside College", ACTIVE)
    account(directory, "mr_okafor")
    directory.add_member("mr_okafor", "riverside", TEACHER)
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)
    directory.choose_class("ada", membership.membership_id, "jss2")

    with pytest.raises(PermissionError):
        directory.decide_class_request(
            membership.membership_id, approve=True, decided_by="mr_okafor"
        )


def test_deciding_without_a_request_is_a_conflict(directory, teacher):
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)

    with pytest.raises(DirectoryError):
        directory.decide_class_request(
            membership.membership_id, approve=True, decided_by=teacher
        )


def test_a_teacher_assigns_a_class_and_settles_any_request(directory, teacher):
    account(directory, "ada")
    membership = directory.add_member("ada", "greenfield", STUDENT)
    directory.choose_class("ada", membership.membership_id, "ss3")

    assigned = directory.assign_class(
        membership.membership_id, "ss1", assigned_by=teacher
    )

    assert (assigned.class_level, assigned.requested_class_level) == ("ss1", "")


def test_teachers_and_admins_have_no_class(directory, teacher):
    membership = next(
        item
        for item in directory.memberships(teacher)
        if item.institution_id == "greenfield"
    )

    with pytest.raises(DirectoryError):
        directory.choose_class(teacher, membership.membership_id, "ss1")

    with pytest.raises(DirectoryError):
        directory.assign_class(membership.membership_id, "ss1", assigned_by=teacher)


def test_a_join_request_carries_a_class_confirmed_on_approval(directory, teacher):
    account(directory, "ada")

    request = directory.request_to_join("ada", "greenfield", "ss2")

    assert request.status == PENDING
    assert (request.class_level, request.requested_class_level) == ("", "ss2")

    approved = directory.decide_request(
        request.membership_id, approve=True, decided_by=teacher
    )

    assert approved.status == ACTIVE
    assert (approved.class_level, approved.requested_class_level) == ("ss2", "")


def test_a_join_request_with_an_unknown_class_is_refused(directory):
    account(directory, "ada")

    with pytest.raises(ValueError):
        directory.request_to_join("ada", "greenfield", "year9")

    assert len(directory.memberships("ada")) == 1


def test_students_lists_current_and_waiting_students_by_name(directory, teacher):
    account(directory, "ada", "Ada Obi")
    account(directory, "bola", "Bola Ade")
    account(directory, "chidi", "Chidi Eze")
    directory.add_member("ada", "greenfield", STUDENT)
    ada = next(
        item
        for item in directory.memberships("ada")
        if item.institution_id == "greenfield"
    )
    directory.assign_class(ada.membership_id, "jss1", assigned_by=teacher)
    directory.request_to_join("bola", "greenfield", "jss1")
    rejected = directory.request_to_join("chidi", "greenfield")
    directory.decide_request(rejected.membership_id, approve=False, decided_by=teacher)

    students = directory.students("greenfield")

    assert [
        (item.display_name, item.status, item.class_level, item.requested_class_level)
        for item in students
    ] == [
        ("Ada Obi", ACTIVE, "jss1", ""),
        ("Bola Ade", PENDING, "", "jss1"),
    ]


def test_older_directories_gain_class_columns(tmp_path):
    path = tmp_path / "directory.db"

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE memberships (
                membership_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                institution_id TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                decided_by TEXT
            );
            """
        )

    directory = Directory(path, tmp_path / "institutions")
    directory.initialize()
    account(directory, "ada")

    assert independent(directory, "ada").class_level == ""
