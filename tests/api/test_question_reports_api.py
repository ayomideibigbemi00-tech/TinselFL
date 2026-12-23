"""Learners report questions; staff of the same school read and close reports."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.demo_school import DEMO_SCHOOL_ID, grant, seed_demo_school
from tinsel_edu.directory import (
    ACTIVE,
    INDEPENDENT_INSTITUTION_ID,
    SCHOOL_ADMIN,
    STUDENT,
    TEACHER,
)

JSS2 = Path(__file__).resolve().parents[2] / "curricula/nerdc/jss2-mathematics"


def as_user(name, institution=DEMO_SCHOOL_ID):
    headers = {"X-Tinsel-Dev-User": name}

    if institution is not None:
        headers["X-Tinsel-Institution"] = institution

    return headers


@pytest.fixture
def directory(api_environment):
    from tinsel_api import dependencies

    directory = dependencies.get_directory()
    seed_demo_school(directory, JSS2)
    return directory


@pytest.fixture
def client(directory):
    with TestClient(create_app()) as client:
        yield client


def staff(directory, name, role, classes=()):
    directory.sign_in("development", name, name, f"{name}@x.test", name)
    grant(directory, f"{name}@x.test", role, DEMO_SCHOOL_ID, classes)


def student(directory, name, class_level, institution=DEMO_SCHOOL_ID):
    directory.sign_in("development", name, account_id=name)
    membership = directory.add_member(name, institution, STUDENT, ACTIVE)
    # Waiting for confirmation, so taught (and counted) at the class asked for.
    directory.choose_class(name, membership.membership_id, class_level)


def current_question(client, name, institution=DEMO_SCHOOL_ID):
    activity = client.get(
        f"/api/v1/learners/{name}/next-activity",
        params={"path": "evaluation_first"},
        headers=as_user(name, institution),
    )
    assert activity.status_code == 200, activity.text
    return activity.json()["question"]


def report(client, name, question_id, institution=DEMO_SCHOOL_ID, **body):
    return client.post(
        f"/api/v1/learners/{name}/question-reports",
        json={"question_id": question_id, "reason": "answer", **body},
        headers=as_user(name, institution),
    )


def test_a_learner_reports_a_question_and_the_teacher_sees_it(client, directory):
    student(directory, "ada", "jss2")
    staff(directory, "mrs-obi", TEACHER, ("jss2",))
    question = current_question(client, "ada")

    answer = client.post(
        "/api/v1/learners/ada/answers?context=evaluation",
        json={"question_id": question["question_id"], "submitted_answer": "42"},
        headers=as_user("ada"),
    )
    assert answer.status_code == 200
    sent = report(client, "ada", question["question_id"], note="I think 42 is right")

    assert sent.status_code == 201
    assert sent.json()["already_reported"] is False

    listed = client.get("/api/v1/school/question-reports", headers=as_user("mrs-obi"))

    assert listed.status_code == 200
    (item,) = listed.json()
    assert item["prompt"] == question["prompt"]
    assert item["submitted_answer"] == "42"
    assert item["correct_answer"]
    assert item["class_level"] == "jss2"
    assert item["note"] == "I think 42 is right"
    assert item["concept_name"]
    # Staff see the class, never who reported it. The report's own ID is random
    # hex, which can spell "ada" by chance, so it is left out of the check.
    assert "ada" not in listed.text.replace(item["report_id"], "")


def test_reporting_twice_does_not_add_a_second_report(client, directory):
    student(directory, "ada", "jss2")
    staff(directory, "head", SCHOOL_ADMIN)
    question = current_question(client, "ada")

    first = report(client, "ada", question["question_id"])
    second = report(client, "ada", question["question_id"], reason="unclear")

    assert second.json() == {**first.json(), "already_reported": True}
    assert (
        len(
            client.get(
                "/api/v1/school/question-reports", headers=as_user("head")
            ).json()
        )
        == 1
    )


def test_a_template_question_can_be_reported_before_it_is_answered(client, directory):
    from tinsel_api import dependencies

    student(directory, "ada", "jss2")
    staff(directory, "head", SCHOOL_ADMIN)
    templates = dependencies.get_repositories(DEMO_SCHOOL_ID)["templates"].get_all()
    assessment = dependencies.create_assessment_service(
        dependencies.get_repositories(DEMO_SCHOOL_ID)
    )
    shown = next(
        question
        for template in templates
        for question in assessment._template_questions(
            "ada", template.concept_id, set(), []
        )
    )

    sent = report(client, "ada", shown.question_id, reason="unclear")

    assert sent.status_code == 201
    (item,) = client.get(
        "/api/v1/school/question-reports", headers=as_user("head")
    ).json()
    assert item["from_template"] is True
    assert item["prompt"] == shown.prompt
    assert item["submitted_answer"] == ""


def test_unknown_questions_and_bad_bodies_are_refused(client, directory):
    student(directory, "ada", "jss2")

    assert report(client, "ada", "no-such-question").status_code == 404
    assert report(client, "ada", "x", reason="boring").status_code == 422
    assert report(client, "ada", "x", note="n" * 501).status_code == 422
    assert report(client, "ada", "   ").status_code == 422


def test_a_learner_cannot_report_as_someone_else(client, directory):
    student(directory, "ada", "jss2")
    student(directory, "bo", "jss2")
    question = current_question(client, "ada")

    response = client.post(
        "/api/v1/learners/ada/question-reports",
        json={"question_id": question["question_id"], "reason": "answer"},
        headers=as_user("bo"),
    )

    assert response.status_code == 403


def test_teachers_see_and_close_only_their_classes(client, directory):
    student(directory, "ada", "jss2")
    student(directory, "bo", "jss3")
    staff(directory, "mrs-obi", TEACHER, ("jss2",))
    staff(directory, "head", SCHOOL_ADMIN)
    report(client, "ada", current_question(client, "ada")["question_id"])
    report(client, "bo", current_question(client, "bo")["question_id"])

    teacher_view = client.get(
        "/api/v1/school/question-reports", headers=as_user("mrs-obi")
    ).json()
    admin_view = client.get(
        "/api/v1/school/question-reports", headers=as_user("head")
    ).json()

    assert [item["class_level"] for item in teacher_view] == ["jss2"]
    assert {item["class_level"] for item in admin_view} == {"jss2", "jss3"}

    other_class = next(item for item in admin_view if item["class_level"] == "jss3")
    refused = client.post(
        f"/api/v1/school/question-reports/{other_class['report_id']}/close",
        json={"outcome": "fixed"},
        headers=as_user("mrs-obi"),
    )
    assert refused.status_code == 404

    closed = client.post(
        f"/api/v1/school/question-reports/{teacher_view[0]['report_id']}/close",
        json={"outcome": "dismissed"},
        headers=as_user("mrs-obi"),
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "dismissed"
    assert closed.json()["closed_at"] > 0

    again = client.post(
        f"/api/v1/school/question-reports/{teacher_view[0]['report_id']}/close",
        json={"outcome": "fixed"},
        headers=as_user("mrs-obi"),
    )
    assert again.status_code == 409

    open_now = client.get(
        "/api/v1/school/question-reports", headers=as_user("head")
    ).json()
    closed_now = client.get(
        "/api/v1/school/question-reports?status=closed", headers=as_user("head")
    ).json()
    assert [item["class_level"] for item in open_now] == ["jss3"]
    assert [item["status"] for item in closed_now] == ["dismissed"]


def test_students_cannot_read_reports(client, directory):
    student(directory, "ada", "jss2")

    response = client.get("/api/v1/school/question-reports", headers=as_user("ada"))

    assert response.status_code == 403


def test_tinsel_admins_see_independent_reports_but_not_schools(client, directory):
    from tinsel_api import dependencies

    from tinsel_edu.curriculum_files import load_curricula
    from tinsel_edu.seed import seed_institution

    seed_institution(
        dependencies.get_database(INDEPENDENT_INSTITUTION_ID),
        load_curricula([JSS2]).curriculum,
    )
    student(directory, "ada", "jss2")
    directory.sign_in("development", "solo", account_id="solo")
    solo = next(
        item
        for item in directory.memberships("solo")
        if item.institution_id == INDEPENDENT_INSTITUTION_ID
    )
    directory.choose_class("solo", solo.membership_id, "jss2")
    directory.sign_in("development", "boss", account_id="boss")
    directory.make_platform_admin("boss")

    report(client, "ada", current_question(client, "ada")["question_id"])
    independent_question = current_question(client, "solo", INDEPENDENT_INSTITUTION_ID)
    sent = report(
        client, "solo", independent_question["question_id"], INDEPENDENT_INSTITUTION_ID
    )
    assert sent.status_code == 201

    listed = client.get(
        "/api/v1/platform/question-reports", headers=as_user("boss", None)
    )
    assert listed.status_code == 200
    (item,) = listed.json()
    assert item["prompt"] == independent_question["prompt"]

    assert (
        client.get(
            "/api/v1/school/question-reports", headers=as_user("boss")
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/platform/question-reports", headers=as_user("ada", None)
        ).status_code
        == 403
    )

    closed = client.post(
        f"/api/v1/platform/question-reports/{item['report_id']}/close",
        json={"outcome": "fixed"},
        headers=as_user("boss", None),
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "fixed"
