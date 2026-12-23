"""The audit log and data deletion through the API."""

import sqlite3

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.audit_log import AuditLog
from tinsel_edu.directory import ACTIVE, SCHOOL_ADMIN, STUDENT, TEACHER

SCHOOL = "hill_school"
OTHER = "lake_school"


def as_user(name, institution=SCHOOL):
    return {"X-Tinsel-Dev-User": name, "X-Tinsel-Institution": institution}


@pytest.fixture
def directory(api_environment):
    from tinsel_api import dependencies

    directory = dependencies.get_directory()

    for school in (SCHOOL, OTHER):
        directory.create_school(school, school, ACTIVE)

    for name, school, role in (
        ("head", SCHOOL, SCHOOL_ADMIN),
        ("tutor", SCHOOL, TEACHER),
        ("ada", SCHOOL, STUDENT),
        ("rival", OTHER, SCHOOL_ADMIN),
    ):
        directory.sign_in("development", name, name.title(), account_id=name)
        directory.add_member(name, school, role)

    directory.assign_class(member(directory, "ada"), "jss1", "head")
    directory.set_teacher_classes(member(directory, "tutor"), ["jss1"], "head")
    return directory


@pytest.fixture
def client(directory):
    with TestClient(create_app()) as client:
        yield client


def member(directory, account, school=SCHOOL):
    return next(
        item.membership_id
        for item in directory.memberships(account)
        if item.institution_id == school
    )


def activity(client, query="", user="head"):
    response = client.get(f"/api/v1/school/activity{query}", headers=as_user(user))
    assert response.status_code == 200, response.text
    return response.json()


def test_views_are_recorded_with_who_and_what(client, directory):
    ada = member(directory, "ada")
    tutor = as_user("tutor")

    client.get("/api/v1/teaching/classes/jss1", headers=tutor)
    client.get(f"/api/v1/teaching/students/{ada}", headers=tutor)
    client.get(f"/api/v1/schools/{SCHOOL}/students", headers=tutor)

    entries = activity(client)
    assert [
        (e["actor_name"], e["actor_role"], e["action"], e["student_name"])
        for e in entries
    ] == [
        ("Tutor", "teacher", "viewed_student_list", ""),
        ("Tutor", "teacher", "viewed_student", "Ada"),
        ("Tutor", "teacher", "viewed_class", ""),
    ]
    assert entries[2]["class_level"] == "jss1"
    assert entries[1]["student_membership_id"] == ada
    assert "account_id" not in str(entries)


def test_refused_views_and_empty_classes_are_not_recorded(client, directory):
    ada = member(directory, "ada")

    refused = [
        client.get(f"/api/v1/teaching/students/{ada}", headers=as_user("ada")),
        client.get("/api/v1/teaching/classes/jss2", headers=as_user("tutor")),
        client.get(f"/api/v1/teaching/students/{ada}", headers=as_user("rival", OTHER)),
    ]
    empty = client.get("/api/v1/teaching/classes/jss3", headers=as_user("head"))

    assert [response.status_code for response in refused] == [403, 403, 404]
    assert empty.status_code == 200
    assert activity(client) == []


def test_changes_are_recorded(client, directory):
    ada = member(directory, "ada")
    head = as_user("head")
    directory.sign_in("development", "ben", "Ben", account_id="ben")
    directory.sign_in("development", "cy", "Cy", account_id="cy")
    ben = directory.request_to_join("ben", SCHOOL, "ss1").membership_id
    cy = directory.request_to_join("cy", SCHOOL).membership_id
    school = f"/api/v1/schools/{SCHOOL}"

    def post(path, body=None):
        response = client.post(path, json=body, headers=head)
        assert response.status_code == 200, response.text

    post(f"{school}/join-requests/{ben}", {"approve": True})
    post(f"{school}/join-requests/{cy}", {"approve": False})
    directory.choose_class("ada", ada, "jss2")
    post(f"{school}/students/{ada}/class-request", {"approve": False})
    directory.choose_class("ada", ada, "jss2")
    post(f"{school}/students/{ada}/class-request", {"approve": True})
    post(f"{school}/students/{ada}/class", {"class_level": "jss1"})
    post(f"/api/v1/school/students/{ada}/suspend")
    post(f"/api/v1/school/students/{ada}/reinstate")

    entries = activity(client, "?kind=changes")
    assert [
        (e["action"], e["student_name"], e["class_level"]) for e in reversed(entries)
    ] == [
        ("approved_join", "Ben", "ss1"),
        ("declined_join", "Cy", ""),
        ("declined_class", "Ada", "jss2"),
        ("confirmed_class", "Ada", "jss2"),
        ("set_class", "Ada", "jss1"),
        ("suspended_student", "Ada", ""),
        ("reinstated_student", "Ada", ""),
    ]
    assert {e["actor_role"] for e in entries} == {"school_admin"}
    assert activity(client, "?kind=views") == []
    assert len(activity(client, f"?student={ada}")) == 5
    assert len(activity(client, f"?limit=3&before={entries[2]['entry_id']}")) == 3


def test_a_failed_change_is_not_recorded(client, directory):
    ada = member(directory, "ada")

    response = client.post(
        f"/api/v1/school/students/{ada}/reinstate", headers=as_user("head")
    )

    assert response.status_code == 409
    assert activity(client) == []


def test_a_tinsel_admin_acting_for_a_school_is_named_as_one(client, directory):
    directory.sign_in("development", "boss", "Boss", account_id="boss")
    directory.make_platform_admin("boss")

    client.get(
        f"/api/v1/schools/{SCHOOL}/students", headers={"X-Tinsel-Dev-User": "boss"}
    )

    (entry,) = activity(client)
    assert (entry["actor_name"], entry["actor_role"]) == ("Boss", "platform_admin")


def test_only_the_schools_own_admins_read_the_log(client, directory):
    client.get(f"/api/v1/schools/{SCHOOL}/students", headers=as_user("tutor"))

    for user in ("tutor", "ada", "rival"):
        response = client.get("/api/v1/school/activity", headers=as_user(user))
        assert response.status_code == 403
    # Another school's admin sees their own, empty, log.
    own = client.get("/api/v1/school/activity", headers=as_user("rival", OTHER))
    assert own.json() == []


def test_a_view_that_cannot_be_recorded_is_not_shown(client, directory, monkeypatch):
    def fail(*args, **kwargs):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(AuditLog, "record", fail)

    response = client.get(
        f"/api/v1/teaching/students/{member(directory, 'ada')}",
        headers=as_user("tutor"),
    )

    assert response.status_code == 500
    assert "Ada" not in response.text


def test_deleting_a_students_data(client, directory):
    ada = member(directory, "ada")
    client.get(f"/api/v1/teaching/students/{ada}", headers=as_user("tutor"))
    url = f"/api/v1/school/students/{ada}/delete-data"

    for user, school, status in (
        ("tutor", SCHOOL, 403),
        ("ada", SCHOOL, 403),
        ("rival", OTHER, 404),
    ):
        assert client.post(url, headers=as_user(user, school)).status_code == status

    response = client.post(url, headers=as_user("head"))

    assert response.status_code == 200
    assert response.json() == {"membership_id": ada, "copies_cleaned": True}
    assert client.post(url, headers=as_user("head")).status_code == 404
    # Out of the school, still a learner of their own.
    me = client.get("/api/v1/me", headers={"X-Tinsel-Dev-User": "ada"}).json()
    assert [m["institution_id"] for m in me["memberships"]] == ["tinsel_independent"]
    # The log keeps what happened, but no longer says to whom.
    entries = activity(client)
    assert [e["action"] for e in entries] == ["deleted_student", "viewed_student"]
    assert {e["student_name"] for e in entries} == {""}


def test_staff_memberships_are_not_deleted_as_students(client, directory):
    tutor = member(directory, "tutor")

    response = client.post(
        f"/api/v1/school/students/{tutor}/delete-data", headers=as_user("head")
    )

    assert response.status_code == 409
    assert directory.active_membership("tutor", SCHOOL)
