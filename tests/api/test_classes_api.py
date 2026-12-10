"""API tests for choosing a class and for teachers managing classes."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tests.test_class_levels import chain_curriculum
from tinsel_edu.directory import INDEPENDENT_INSTITUTION_ID, TEACHER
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


def membership(client, user, institution_id=INDEPENDENT_INSTITUTION_ID):
    me = client.get("/api/v1/me", headers=as_user(user)).json()

    return next(
        item for item in me["memberships"] if item["institution_id"] == institution_id
    )


def choose(client, user, membership_id, class_level):
    return client.post(
        f"/api/v1/me/memberships/{membership_id}/class",
        json={"class_level": class_level},
        headers=as_user(user),
    )


def test_memberships_report_their_class(client):
    item = membership(client, "ada")

    assert item["class_level"] == ""
    assert item["requested_class_level"] == ""


def test_an_independent_learner_chooses_a_class(client):
    item = membership(client, "ada")

    response = choose(client, "ada", item["membership_id"], "ss2")

    assert response.status_code == 200
    assert response.json()["class_level"] == "ss2"
    assert membership(client, "ada")["class_level"] == "ss2"


@pytest.mark.parametrize("value", ["sss2", "", "SS2", "year9"])
def test_unknown_classes_are_refused(client, value):
    item = membership(client, "ada")

    assert choose(client, "ada", item["membership_id"], value).status_code == 422


def test_nobody_chooses_another_learners_class(client):
    ada = membership(client, "ada")
    client.get("/api/v1/me", headers=as_user("bola"))

    assert choose(client, "bola", ada["membership_id"], "ss1").status_code == 404
    assert choose(client, "bola", "no-such-membership", "ss1").status_code == 404


def test_recommendations_start_at_the_learners_class(client, directory):
    seed_institution(
        directory.institution_database(INDEPENDENT_INSTITUTION_ID),
        chain_curriculum(),
    )
    item = membership(client, "ada")

    before = client.get(
        "/api/v1/learners/ada/recommendations", headers=as_user("ada")
    ).json()
    assert before["recommended_concept"] == "a1"

    choose(client, "ada", item["membership_id"], "ss1")

    after = client.get(
        "/api/v1/learners/ada/recommendations", headers=as_user("ada")
    ).json()
    assert after["recommended_concept"] == "c1"

    activity = client.get(
        "/api/v1/learners/ada/next-activity", headers=as_user("ada")
    ).json()
    assert activity["concept_id"] == "c1"

    question = client.get(
        "/api/v1/learners/ada/next-question", headers=as_user("ada")
    ).json()
    assert question["question"]["concept_id"] == "c1"


def test_the_mastery_map_shows_classes_and_presumed_concepts(client, directory):
    seed_institution(
        directory.institution_database(INDEPENDENT_INSTITUTION_ID),
        chain_curriculum(),
    )
    item = membership(client, "ada")
    choose(client, "ada", item["membership_id"], "jss2")

    concepts = client.get(
        "/api/v1/learners/ada/mastery-map", headers=as_user("ada")
    ).json()

    assert {c["concept_id"]: c["class_level"] for c in concepts} == {
        "a1": "jss1",
        "a2": "jss1",
        "b1": "jss2",
        "b2": "jss2",
        "c1": "ss1",
        "c2": "ss1",
    }
    assert {c["concept_id"] for c in concepts if c["presumed"]} == {"a1", "a2"}


def test_subjects_report_their_class(client, directory):
    seed_institution(
        directory.institution_database(INDEPENDENT_INSTITUTION_ID),
        chain_curriculum(),
    )

    subjects = client.get("/api/v1/subjects", headers=as_user("ada")).json()

    assert {s["subject_id"]: s["class_level"] for s in subjects} == {
        "jss1_maths": "jss1",
        "jss2_maths": "jss2",
        "ss1_maths": "ss1",
    }


def test_a_school_class_waits_for_a_teacher(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        json={"class_level": "jss2"},
        headers=as_user("ada"),
    )

    assert request.status_code == 201
    assert request.json()["requested_class_level"] == "jss2"

    students = client.get(
        "/api/v1/schools/greenfield/students",
        headers=as_user("ms_bello", "greenfield"),
    )
    assert students.status_code == 200
    assert [
        (s["status"], s["class_level"], s["requested_class_level"])
        for s in students.json()
    ] == [("pending", "", "jss2")]
    assert "account_id" not in students.json()[0]

    approved = client.post(
        f"/api/v1/schools/greenfield/join-requests/{request.json()['membership_id']}",
        json={"approve": True},
        headers=as_user("ms_bello"),
    ).json()
    assert (approved["status"], approved["class_level"]) == ("active", "jss2")

    # The student asks to move up; the teacher confirms.
    changed = choose(client, "ada", approved["membership_id"], "jss3").json()
    assert (changed["class_level"], changed["requested_class_level"]) == (
        "jss2",
        "jss3",
    )

    decided = client.post(
        f"/api/v1/schools/greenfield/students/{approved['membership_id']}/class-request",
        json={"approve": True},
        headers=as_user("ms_bello"),
    )
    assert decided.status_code == 200
    assert decided.json()["class_level"] == "jss3"


def test_joining_without_a_class_still_works(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)

    request = client.post(
        "/api/v1/schools/greenfield/join-requests",
        headers=as_user("ada"),
    )

    assert request.status_code == 201
    assert request.json()["requested_class_level"] == ""


def test_a_teacher_assigns_a_class(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    student = sign_in("greenfield", "ada")
    item = membership(client, student.learner_id, "greenfield")

    response = client.post(
        f"/api/v1/schools/greenfield/students/{item['membership_id']}/class",
        json={"class_level": "ss1"},
        headers=as_user("ms_bello"),
    )

    assert response.status_code == 200
    assert response.json()["class_level"] == "ss1"


def test_students_cannot_manage_classes(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    sign_in("greenfield", "ada")
    sign_in("greenfield", "bola")
    item = membership(client, "bola", "greenfield")
    choose(client, "bola", item["membership_id"], "ss1")

    assert (
        client.get(
            "/api/v1/schools/greenfield/students", headers=as_user("ada")
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/schools/greenfield/students/{item['membership_id']}/class",
            json={"class_level": "ss3"},
            headers=as_user("ada"),
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/schools/greenfield/students/{item['membership_id']}/class-request",
            json={"approve": True},
            headers=as_user("bola"),
        ).status_code
        == 403
    )


def test_class_actions_must_name_the_students_own_school(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    sign_in("riverside", "mr_okafor", TEACHER)
    sign_in("greenfield", "ada")
    item = membership(client, "ada", "greenfield")

    response = client.post(
        f"/api/v1/schools/riverside/students/{item['membership_id']}/class",
        json={"class_level": "ss1"},
        headers=as_user("mr_okafor"),
    )

    assert response.status_code == 404


def test_deciding_a_class_with_no_request_is_a_conflict(client, sign_in):
    sign_in("greenfield", "ms_bello", TEACHER)
    sign_in("greenfield", "ada")
    item = membership(client, "ada", "greenfield")

    response = client.post(
        f"/api/v1/schools/greenfield/students/{item['membership_id']}/class-request",
        json={"approve": True},
        headers=as_user("ms_bello"),
    )

    assert response.status_code == 409


def test_class_schema_matches_the_engine():
    from typing import get_args

    from tinsel_api.schemas import ClassLevel, ClassLevelOrNone

    from tinsel_edu.class_levels import CLASS_LEVELS

    assert get_args(ClassLevel) == CLASS_LEVELS
    assert get_args(ClassLevelOrNone) == ("", *CLASS_LEVELS)


def test_recommendations_follow_the_chosen_subject(client, directory):
    seed_institution(
        directory.institution_database(INDEPENDENT_INSTITUTION_ID),
        chain_curriculum(),
    )
    item = membership(client, "ada")
    choose(client, "ada", item["membership_id"], "jss2")

    for path in ("recommendations", "next-question"):
        response = client.get(
            f"/api/v1/learners/ada/{path}?field_id=mathematics",
            headers=as_user("ada"),
        )
        assert response.status_code == 200

    activity = client.get(
        "/api/v1/learners/ada/next-activity?field_id=mathematics",
        headers=as_user("ada"),
    )
    assert activity.json()["concept_id"] == "b1"

    unknown = client.get(
        "/api/v1/learners/ada/recommendations?field_id=history",
        headers=as_user("ada"),
    )
    assert unknown.status_code == 404
