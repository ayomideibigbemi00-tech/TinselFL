"""Tests for signed-in access: accounts, schools, memberships and isolation."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.directory import TEACHER
from tinsel_edu.seed import seed_institution


def as_user(name, institution=None):
    headers = {"X-Tinsel-Dev-User": name}

    if institution is not None:
        headers["X-Tinsel-Institution"] = institution

    return headers


@pytest.fixture
def client(api_environment):
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def directory(api_environment):
    from tinsel_api import dependencies

    return dependencies.get_directory()


def test_requests_without_sign_in_are_refused(client):
    for path in ("/api/v1/me", "/api/v1/fields", "/api/v1/learners/ada/progress"):
        response = client.get(path)

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


def test_first_request_creates_an_independent_learner(client):
    response = client.get("/api/v1/me", headers=as_user("ada"))

    assert response.status_code == 200
    body = response.json()
    assert body["account"]["account_id"] == "ada"
    assert body["account"]["is_platform_admin"] is False
    assert [
        (m["institution_id"], m["role"], m["status"]) for m in body["memberships"]
    ] == [("tinsel_independent", "student", "active")]


def test_independent_learner_learns_without_choosing_an_institution(
    client,
    directory,
):
    seed_institution(directory.institution_database("tinsel_independent"))

    response = client.get(
        "/api/v1/learners/ada/next-activity",
        headers=as_user("ada"),
    )

    assert response.status_code == 200
    assert response.json()["activity_type"] == "lesson"


def test_learner_cannot_read_another_learners_record(client):
    client.get("/api/v1/me", headers=as_user("bola"))

    for path in ("progress", "performance-trend", "next-activity"):
        response = client.get(f"/api/v1/learners/bola/{path}", headers=as_user("ada"))

        assert response.status_code == 403

    response = client.post(
        "/api/v1/learners/bola/answers",
        json={"question_id": "q", "submitted_answer": "a"},
        headers=as_user("ada"),
    )

    assert response.status_code == 403


def test_naming_an_institution_without_membership_is_refused(client, sign_in):
    sign_in("greenfield", "teacher_1", TEACHER)

    for institution in ("greenfield", "no_such_school", "../escape"):
        response = client.get(
            "/api/v1/fields",
            headers=as_user("ada", institution),
        )

        assert response.status_code == 403


def test_pending_member_keeps_learning_independently(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)

    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ada"),
    )

    assert request.status_code == 201
    assert request.json()["status"] == "pending"
    assert (
        client.get("/api/v1/fields", headers=as_user("ada", "greenfield")).status_code
        == 403
    )
    assert client.get("/api/v1/fields", headers=as_user("ada")).status_code == 200


def test_teacher_approves_a_join_request(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ada"),
    ).json()

    assert (
        client.get(
            "/api/v1/schools/greenfield/join-requests",
            headers=as_user("ada"),
        ).status_code
        == 403
    )

    pending = client.get(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ms_bello", "greenfield"),
    )
    assert [item["membership_id"] for item in pending.json()] == [
        request["membership_id"]
    ]

    decision = client.post(
        f"/api/v1/schools/greenfield/join-requests/{request['membership_id']}",
        json={"approve": True},
        headers=as_user("ms_bello"),
    )

    assert decision.status_code == 200
    assert decision.json()["status"] == "active"
    assert (
        client.get("/api/v1/fields", headers=as_user("ada", "greenfield")).status_code
        == 200
    )


def test_learner_cannot_approve_their_own_request(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ada"),
    ).json()

    response = client.post(
        f"/api/v1/schools/greenfield/join-requests/{request['membership_id']}",
        json={"approve": True},
        headers=as_user("ada"),
    )

    assert response.status_code == 403


def test_decision_must_name_the_requests_own_school(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    sign_in("riverside", "mr_eze", TEACHER)
    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ada"),
    ).json()

    response = client.post(
        f"/api/v1/schools/riverside/join-requests/{request['membership_id']}",
        json={"approve": True},
        headers=as_user("mr_eze"),
    )

    assert response.status_code == 404


def test_invite_code_flow(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)

    created = client.post(
        "/api/v1/invite-codes",
        json={"role": "student", "max_uses": 30},
        headers=as_user("ms_bello", "greenfield"),
    )

    assert created.status_code == 201
    code = created.json()["code"]

    redeemed = client.post(
        "/api/v1/me/invite-codes/redeem",
        json={"code": code},
        headers=as_user("ada"),
    )

    assert redeemed.status_code == 201
    assert redeemed.json()["institution_id"] == "greenfield"
    assert (
        client.get("/api/v1/fields", headers=as_user("ada", "greenfield")).status_code
        == 200
    )


def test_teacher_cannot_issue_teacher_codes_and_students_cannot_issue_any(
    client,
    sign_in,
):
    sign_in("greenfield", "ms_bello", TEACHER)
    sign_in("greenfield", "ada")

    teacher = client.post(
        "/api/v1/invite-codes",
        json={"role": "teacher"},
        headers=as_user("ms_bello", "greenfield"),
    )
    student = client.post(
        "/api/v1/invite-codes",
        json={"role": "student"},
        headers=as_user("ada", "greenfield"),
    )

    assert teacher.status_code == 403
    assert student.status_code == 403


def test_unknown_invite_code_is_a_conflict(client):
    response = client.post(
        "/api/v1/me/invite-codes/redeem",
        json={"code": "NOPE-NOPE"},
        headers=as_user("ada"),
    )

    assert response.status_code == 409


def test_school_application_and_approval(client, directory):
    applied = client.post(
        "/api/v1/schools/apply",
        json={"institution_id": "greenfield", "name": "Greenfield College"},
        headers=as_user("principal"),
    )

    assert applied.status_code == 201
    assert applied.json()["status"] == "pending"
    assert client.get("/api/v1/schools", headers=as_user("ada")).json() == []

    refused = client.post(
        "/api/v1/schools/greenfield/approve",
        headers=as_user("principal"),
    )
    assert refused.status_code == 403

    client.get("/api/v1/me", headers=as_user("tinsel_staff"))
    directory.make_platform_admin("tinsel_staff")
    approved = client.post(
        "/api/v1/schools/greenfield/approve",
        headers=as_user("tinsel_staff"),
    )

    assert approved.status_code == 200
    assert approved.json()["status"] == "active"
    assert [
        school["institution_id"]
        for school in client.get("/api/v1/schools", headers=as_user("ada")).json()
    ] == ["greenfield"]

    me = client.get("/api/v1/me", headers=as_user("principal")).json()
    assert ("greenfield", "school_admin", "active") in [
        (m["institution_id"], m["role"], m["status"]) for m in me["memberships"]
    ]


def test_duplicate_or_invalid_school_application_is_refused(client):
    client.post(
        "/api/v1/schools/apply",
        json={"institution_id": "greenfield", "name": "Greenfield"},
        headers=as_user("principal"),
    )

    duplicate = client.post(
        "/api/v1/schools/apply",
        json={"institution_id": "greenfield", "name": "Greenfield"},
        headers=as_user("someone"),
    )
    invalid = client.post(
        "/api/v1/schools/apply",
        json={"institution_id": "../escape", "name": "Bad"},
        headers=as_user("someone"),
    )

    assert duplicate.status_code == 409
    assert invalid.status_code == 422


def test_same_learner_progress_is_separate_per_institution(client, sign_in):
    school = sign_in("greenfield", "ada")
    seed_institution(school.repositories["database"])

    from tinsel_api import dependencies

    seed_institution(
        dependencies.get_directory().institution_database("tinsel_independent")
    )

    lesson = client.get(
        "/api/v1/learners/ada/next-activity",
        headers=as_user("ada", "greenfield"),
    ).json()["content"]
    client.post(
        f"/api/v1/learners/ada/content/{lesson['content_id']}/complete",
        headers=as_user("ada", "greenfield"),
    )

    at_school = client.get(
        "/api/v1/learners/ada/next-activity",
        headers=as_user("ada", "greenfield"),
    ).json()
    independent = client.get(
        "/api/v1/learners/ada/next-activity",
        headers=as_user("ada"),
    ).json()

    assert at_school["activity_type"] == "worked_example"
    assert independent["activity_type"] == "lesson"


def test_learner_sets_their_name(client):
    response = client.post(
        "/api/v1/me/profile",
        json={"display_name": "Ada Obi"},
        headers=as_user("ada"),
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Ada Obi"
    me = client.get("/api/v1/me", headers=as_user("ada")).json()
    assert me["account"]["display_name"] == "Ada Obi"


def test_blank_name_is_refused(client):
    response = client.post(
        "/api/v1/me/profile",
        json={"display_name": "   "},
        headers=as_user("ada"),
    )

    assert response.status_code == 422
