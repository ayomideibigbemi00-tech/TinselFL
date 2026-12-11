"""Teacher, school admin and Tinsel admin portal endpoints."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.demo_school import DEMO_SCHOOL_ID, grant, seed_demo_school
from tinsel_edu.directory import ACTIVE, SCHOOL_ADMIN, STUDENT, TEACHER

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


def staff(directory, name, role, classes=(), school=DEMO_SCHOOL_ID):
    """A development account with a staff role (signed in once first)."""

    directory.sign_in("development", name, name, f"{name}@x.test", name)
    grant(directory, f"{name}@x.test", role, school, classes)


def student_in(directory, class_level):
    return next(
        e for e in directory.roster(DEMO_SCHOOL_ID) if e.class_level == class_level
    )


def test_school_admin_sees_every_class_with_bands(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)

    scope = client.get("/api/v1/teaching/scope", headers=as_user("head")).json()
    classes = client.get("/api/v1/teaching/classes", headers=as_user("head")).json()

    assert scope["role"] == "school_admin"
    assert len(scope["classes"]) == 6
    assert {item["class_level"] for item in classes} == {
        "jss1",
        "jss2",
        "jss3",
        "ss1",
        "ss2",
        "ss3",
    }
    assert sum(item["students"] for item in classes) == len(
        directory.roster(DEMO_SCHOOL_ID)
    )


def test_class_report_shows_bands_never_numbers(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)

    response = client.get("/api/v1/teaching/classes/jss1", headers=as_user("head"))

    assert response.status_code == 200
    report = response.json()
    assert report["concepts"]
    assert all(
        set(row["bands"].values())
        <= {"mastered", "developing", "needs_work", "not_started"}
        for row in report["students"]
    )
    assert "mastery" not in response.text
    assert "account_id" not in response.text
    assert report["weak_concepts"]


def test_student_detail_has_next_step_and_recent_answers(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    student = student_in(directory, "jss2")

    detail = client.get(
        f"/api/v1/teaching/students/{student.membership_id}",
        headers=as_user("head"),
    ).json()

    assert detail["display_name"] == student.display_name
    assert detail["class_level"] == "jss2"
    assert detail["concepts"]
    assert detail["recent_answers"]
    assert detail["next_step"]["concept_name"]
    assert 'mastery"' not in str(detail)


def test_teacher_sees_only_linked_classes(client, directory):
    staff(directory, "tolu", TEACHER, ("jss1",))

    classes = client.get("/api/v1/teaching/classes", headers=as_user("tolu")).json()
    other = client.get("/api/v1/teaching/classes/jss2", headers=as_user("tolu"))
    outside = student_in(directory, "jss2")
    inside = student_in(directory, "jss1")

    assert [item["class_level"] for item in classes] == ["jss1"]
    assert other.status_code == 403
    assert (
        client.get(
            f"/api/v1/teaching/students/{outside.membership_id}",
            headers=as_user("tolu"),
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/teaching/students/{inside.membership_id}",
            headers=as_user("tolu"),
        ).status_code
        == 200
    )


def test_teacher_without_classes_sees_none(client, directory):
    staff(directory, "new", TEACHER)

    assert client.get("/api/v1/teaching/classes", headers=as_user("new")).json() == []


def test_students_and_outsiders_cannot_use_the_teacher_portal(client, directory):
    student = student_in(directory, "jss1")
    directory.sign_in("development", "ada", account_id="ada")
    directory.add_member("ada", DEMO_SCHOOL_ID, STUDENT)
    directory.create_school("other", "Other School", ACTIVE)
    staff(directory, "rival", SCHOOL_ADMIN, school="other")

    assert (
        client.get("/api/v1/teaching/classes", headers=as_user("ada")).status_code
        == 403
    )
    # A staff member of another school cannot name this school.
    assert (
        client.get("/api/v1/teaching/classes", headers=as_user("rival")).status_code
        == 403
    )
    # Nor reach this school's students from their own school.
    assert (
        client.get(
            f"/api/v1/teaching/students/{student.membership_id}",
            headers=as_user("rival", "other"),
        ).status_code
        == 404
    )


def test_tinsel_admin_cannot_read_learner_data(client, directory):
    directory.sign_in("development", "boss", account_id="boss")
    directory.make_platform_admin("boss")

    assert (
        client.get("/api/v1/teaching/classes/jss1", headers=as_user("boss")).status_code
        == 403
    )


def test_school_admin_overview_staff_and_teacher_classes(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    staff(directory, "tolu", TEACHER)

    overview = client.get("/api/v1/school/overview", headers=as_user("head")).json()
    people = client.get("/api/v1/school/staff", headers=as_user("head")).json()
    tolu = next(item for item in people if item["display_name"] == "tolu")
    linked = client.post(
        f"/api/v1/school/staff/{tolu['membership_id']}/classes",
        json={"class_levels": ["ss1", "jss3"]},
        headers=as_user("head"),
    )

    assert overview["students"] == len(directory.roster(DEMO_SCHOOL_ID))
    assert overview["pending_requests"] == 2
    assert overview["class_changes"] == 2
    assert overview["school_admins"] == 2
    assert linked.status_code == 200
    assert linked.json()["classes"] == ["jss3", "ss1"]


def test_teachers_cannot_use_school_admin_endpoints(client, directory):
    staff(directory, "tolu", TEACHER, ("jss1",))
    membership_id = next(
        item.membership_id
        for item in directory.staff(DEMO_SCHOOL_ID)
        if item.display_name == "tolu"
    )

    for path in ("/api/v1/school/overview", "/api/v1/school/staff"):
        assert client.get(path, headers=as_user("tolu")).status_code == 403

    assert (
        client.post(
            f"/api/v1/school/staff/{membership_id}/classes",
            json={"class_levels": ["ss3"]},
            headers=as_user("tolu"),
        ).status_code
        == 403
    )


def test_school_admin_cannot_link_another_schools_teacher(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    directory.create_school("other", "Other School", ACTIVE)
    staff(directory, "rival", SCHOOL_ADMIN, school="other")
    staff(directory, "theirs", TEACHER, school="other")
    theirs = next(
        item.membership_id
        for item in directory.staff("other")
        if item.display_name == "theirs"
    )

    response = client.post(
        f"/api/v1/school/staff/{theirs}/classes",
        json={"class_levels": ["jss1"]},
        headers=as_user("head"),
    )

    assert response.status_code == 404


def test_invite_codes_list_create_and_revoke(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    created = client.post(
        "/api/v1/invite-codes",
        json={"role": "teacher", "valid_days": 7},
        headers=as_user("head"),
    ).json()
    listed = client.get("/api/v1/school/invite-codes", headers=as_user("head")).json()

    assert created["code"] in {item["code"] for item in listed}

    revoked = client.post(
        f"/api/v1/school/invite-codes/{created['code']}/revoke",
        headers=as_user("head"),
    )
    after = client.get("/api/v1/school/invite-codes", headers=as_user("head")).json()

    assert revoked.status_code == 200
    assert created["code"] not in {item["code"] for item in after}


def test_school_admin_cannot_revoke_another_schools_code(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    directory.create_school("other", "Other School", ACTIVE)
    staff(directory, "rival", SCHOOL_ADMIN, school="other")
    code = directory.create_invite_code("other", STUDENT, created_by="rival").code

    response = client.post(
        f"/api/v1/school/invite-codes/{code}/revoke", headers=as_user("head")
    )

    assert response.status_code == 404
    assert directory.invite_codes("other")


def test_tinsel_admin_lists_schools_with_counts_only(client, directory):
    directory.sign_in("development", "boss", account_id="boss")
    directory.make_platform_admin("boss")

    response = client.get(
        "/api/v1/platform/institutions", headers=as_user("boss", None)
    )
    demo = next(i for i in response.json() if i["institution_id"] == DEMO_SCHOOL_ID)

    assert response.status_code == 200
    assert demo["students"] == len(directory.roster(DEMO_SCHOOL_ID))
    assert "mastery" not in response.text


def test_only_tinsel_admins_list_schools(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)

    assert (
        client.get("/api/v1/platform/institutions", headers=as_user("head")).status_code
        == 403
    )


def test_tinsel_admin_approves_suspends_and_reinstates(client, directory):
    directory.sign_in("development", "boss", account_id="boss")
    directory.make_platform_admin("boss")
    directory.sign_in("development", "founder", account_id="founder")
    directory.apply_for_school("founder", "new_school", "New School")

    def change(status, school="new_school"):
        return client.post(
            f"/api/v1/platform/institutions/{school}/status",
            json={"status": status},
            headers=as_user("boss", None),
        )

    assert change("active").json()["status"] == "active"
    assert directory.is_school_admin("founder", "new_school")
    assert change("suspended").json()["status"] == "suspended"
    assert not directory.is_school_admin("founder", "new_school")
    assert change("active").json()["status"] == "active"
    assert change("suspended", "tinsel_independent").status_code == 409


def test_class_report_names_what_students_are_stuck_on(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)

    report = client.get("/api/v1/teaching/classes/jss1", headers=as_user("head")).json()
    stuck = [name for row in report["students"] for name in row["struggling_with"]]

    assert stuck
    assert not any(name.startswith("jss") for name in stuck)


def kid(directory, name, class_level):
    """A development-signed-in student of the demo school, in a class."""

    directory.sign_in("development", name, name.title(), f"{name}@x.test", name)
    membership = directory.add_member(name, DEMO_SCHOOL_ID, STUDENT)
    directory._set_classes(membership.membership_id, class_level, "")
    return membership.membership_id


def test_school_admin_suspends_and_reinstates_a_student(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    membership_id = kid(directory, "kemi", "jss2")
    url = f"/api/v1/school/students/{membership_id}"

    suspended = client.post(f"{url}/suspend", headers=as_user("head"))

    assert suspended.status_code == 200
    assert suspended.json()["status"] == "suspended"

    # The student is told, loses the school, and keeps independent learning.
    me = client.get("/api/v1/me", headers=as_user("kemi", None)).json()
    assert {m["institution_id"]: m["status"] for m in me["memberships"]} == {
        DEMO_SCHOOL_ID: "suspended",
        "tinsel_independent": "active",
    }
    assert client.get("/api/v1/subjects", headers=as_user("kemi")).status_code == 403
    assert (
        client.get(
            "/api/v1/subjects", headers=as_user("kemi", "tinsel_independent")
        ).status_code
        == 200
    )

    # Staff still see them, marked suspended, with who did it.
    students = client.get(
        f"/api/v1/schools/{DEMO_SCHOOL_ID}/students", headers=as_user("head")
    ).json()
    record = next(item for item in students if item["membership_id"] == membership_id)
    assert record["status"] == "suspended"
    assert record["suspended_by_name"] == "head"
    assert record["suspended_by_role"] == "school_admin"
    overview = client.get("/api/v1/school/overview", headers=as_user("head")).json()
    assert overview["suspended_students"] == 1

    reinstated = client.post(f"{url}/reinstate", headers=as_user("head"))

    assert reinstated.json()["status"] == "active"
    assert client.get("/api/v1/subjects", headers=as_user("kemi")).status_code == 200


def test_teacher_suspends_only_in_their_classes(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    staff(directory, "tutor", TEACHER, ("jss2",))
    mine = kid(directory, "kemi", "jss2")
    theirs = kid(directory, "tolu", "ss1")

    refused = client.post(
        f"/api/v1/school/students/{theirs}/suspend", headers=as_user("tutor")
    )
    allowed = client.post(
        f"/api/v1/school/students/{mine}/suspend", headers=as_user("tutor")
    )

    assert refused.status_code == 403
    assert "classes you teach" in refused.json()["detail"]
    assert allowed.status_code == 200

    # A school admin's suspension needs a school admin to lift it.
    client.post(f"/api/v1/school/students/{mine}/reinstate", headers=as_user("tutor"))
    client.post(f"/api/v1/school/students/{mine}/suspend", headers=as_user("head"))
    blocked = client.post(
        f"/api/v1/school/students/{mine}/reinstate", headers=as_user("tutor")
    )
    assert blocked.status_code == 403


def test_suspension_is_refused_outside_the_callers_school(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    membership_id = kid(directory, "kemi", "jss2")
    directory.create_school("other_school", "Other School", status=ACTIVE)
    staff(directory, "rival", SCHOOL_ADMIN, school="other_school")

    other = client.post(
        f"/api/v1/school/students/{membership_id}/suspend",
        headers=as_user("rival", "other_school"),
    )
    student = client.post(
        f"/api/v1/school/students/{membership_id}/suspend",
        headers=as_user("kemi"),
    )
    unknown = client.post(
        "/api/v1/school/students/nobody/suspend", headers=as_user("head")
    )
    twice = [
        client.post(
            f"/api/v1/school/students/{membership_id}/suspend",
            headers=as_user("head"),
        ).status_code
        for _ in range(2)
    ]

    assert other.status_code == 404
    assert student.status_code == 403
    assert unknown.status_code == 404
    assert twice == [200, 409]
