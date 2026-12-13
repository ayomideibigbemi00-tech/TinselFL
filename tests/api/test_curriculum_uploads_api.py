"""School admins upload a scheme of work, correct the split and confirm it."""

import base64
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.demo_school import DEMO_SCHOOL_ID, grant, seed_demo_school
from tinsel_edu.directory import ACTIVE, SCHOOL_ADMIN, STUDENT, TEACHER

ROOT = Path(__file__).resolve().parents[2]
JSS2 = ROOT / "curricula/nerdc/jss2-mathematics"
FIXTURES = ROOT / "tests/scheme_import/fixtures"
UPLOADS = "/api/v1/school/curriculum/uploads"

UNLABELLED_SCIENCE = "BASIC SCIENCE\nFIRST TERM\n- Living things\n- Non-living things\n"


def as_user(name, institution=DEMO_SCHOOL_ID):
    return {"X-Tinsel-Dev-User": name, "X-Tinsel-Institution": institution}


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


def staff(directory, name, role, school=DEMO_SCHOOL_ID):
    directory.sign_in("development", name, name, f"{name}@x.test", name)
    grant(directory, f"{name}@x.test", role, school, ())


@pytest.fixture
def head(directory):
    staff(directory, "head", SCHOOL_ADMIN)
    return as_user("head")


def upload_file(client, headers, path: Path, **extra):
    return client.post(
        UPLOADS,
        headers=headers,
        json={
            "filename": path.name,
            "content_base64": base64.b64encode(path.read_bytes()).decode(),
            **extra,
        },
    )


def test_upload_a_pdf_and_see_the_split(client, head):
    response = upload_file(client, head, FIXTURES / "jss2-mathematics-table.pdf")

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "draft"
    assert body["file_kind"] == "pdf"
    assert body["classes"] == ["jss2"]
    assert body["can_confirm"] is True
    assert body["training_allowed"] is False
    first = body["section_list"][0]
    assert first["label"] == "JSS2 Mathematics, term 1"
    assert first["topics"][1]["title"] == "Standard form"
    # Tinsel already teaches this topic, so it can be reused.
    assert first["topics"][1]["reuse_topic_id"] == "jss2_number"
    assert [item["text"] for item in first["breaks"]] == [
        "Midterm Break",
        "Revision & Exams",
    ]


def test_pasted_text_and_training_opt_in(client, head):
    text = (FIXTURES / "unified-web-page.txt").read_text()
    body = client.post(
        UPLOADS, headers=head, json={"text": text, "training_allowed": True}
    ).json()

    assert body["filename"] == "Pasted text"
    assert body["file_kind"] == "text"
    assert body["training_allowed"] is True
    assert body["sections"] == 4
    assert {item["line"] for item in body["skipped"]} >= {2, 3}


def test_unreadable_files_are_explained(client, head):
    old_word = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64
    response = client.post(
        UPLOADS,
        headers=head,
        json={
            "filename": "a.doc",
            "content_base64": base64.b64encode(old_word).decode(),
        },
    )

    assert response.status_code == 422
    assert ".docx" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": "x", "content_base64": "eA=="},
        {"content_base64": "not base64!"},
    ],
)
def test_bad_requests(client, head, payload):
    assert client.post(UPLOADS, headers=head, json=payload).status_code == 422


def test_fix_a_missing_class_then_confirm(client, head):
    body = client.post(UPLOADS, headers=head, json={"text": UNLABELLED_SCIENCE}).json()

    assert body["can_confirm"] is False
    assert [issue["code"] for issue in body["issues"]] == ["no_class"]
    upload_id = body["upload_id"]

    blocked = client.post(f"{UPLOADS}/{upload_id}/confirm", headers=head)
    assert blocked.status_code == 409

    fixed = client.post(
        f"{UPLOADS}/{upload_id}/edits",
        headers=head,
        json={"edits": [{"section": 0, "class_level": "jss1"}]},
    ).json()

    assert fixed["section_list"][0]["class_source"] == "chosen"
    assert fixed["issues"] == []
    assert fixed["can_confirm"] is True

    confirmed = client.post(f"{UPLOADS}/{upload_id}/confirm", headers=head).json()
    assert confirmed["status"] == "confirmed"
    assert confirmed["can_confirm"] is False

    again = client.post(
        f"{UPLOADS}/{upload_id}/edits",
        headers=head,
        json={"edits": [{"section": 0, "term": 2}]},
    )
    assert again.status_code == 409


def test_edits_rename_drop_and_change_subject(client, head):
    text = (
        "JSS 1 MATHEMATICS FIRST TERM\n- Fractions\n- Our school garden\n"
        "JSS 1 ROBOTICS FIRST TERM\n- Sensors\n"
    )
    body = client.post(UPLOADS, headers=head, json={"text": text}).json()
    upload_id = body["upload_id"]

    edited = client.post(
        f"{UPLOADS}/{upload_id}/edits",
        headers=head,
        json={
            "edits": [
                {
                    "section": 0,
                    "drop_topics": [1],
                    "rename_topics": {"0": "Fractions I"},
                },
                {"section": 1, "subject": "Computer Studies"},
            ]
        },
    ).json()

    maths, computing = edited["section_list"]
    assert [topic["title"] for topic in maths["topics"]] == ["Fractions I"]
    assert computing["subject"] == "Computer Studies"
    assert computing["subject_known"] is True

    dropped = client.post(
        f"{UPLOADS}/{upload_id}/edits",
        headers=head,
        json={"edits": [{"section": 1, "drop": True}]},
    ).json()
    assert [section["subject"] for section in dropped["section_list"]] == [
        "Mathematics"
    ]

    bad = client.post(
        f"{UPLOADS}/{upload_id}/edits",
        headers=head,
        json={"edits": [{"section": 5, "term": 1}]},
    )
    assert bad.status_code == 422


def test_list_uploads(client, head):
    upload_file(client, head, FIXTURES / "jss2-mathematics-table.pdf")
    client.post(UPLOADS, headers=head, json={"text": UNLABELLED_SCIENCE})

    listed = client.get(UPLOADS, headers=head).json()

    assert len(listed) == 2
    assert {item["must_fix"] for item in listed} == {0, 1}


def test_only_school_admins_change_uploads(client, directory, head):
    staff(directory, "teacher", TEACHER)
    directory.sign_in("development", "pupil", account_id="pupil")
    directory.add_member("pupil", DEMO_SCHOOL_ID, STUDENT)
    upload_id = client.post(
        UPLOADS, headers=head, json={"text": UNLABELLED_SCIENCE}
    ).json()["upload_id"]
    one = f"{UPLOADS}/{upload_id}"

    for name in ("teacher", "pupil"):
        user = as_user(name)
        assert client.post(UPLOADS, headers=user, json={"text": "x"}).status_code == 403
        assert (
            client.post(
                f"{one}/edits",
                headers=user,
                json={"edits": [{"section": 0, "class_level": "jss1"}]},
            ).status_code
            == 403
        )
        assert client.post(f"{one}/confirm", headers=user).status_code == 403

    pupil = as_user("pupil")
    assert client.get(UPLOADS, headers=pupil).status_code == 403
    assert client.get(one, headers=pupil).status_code == 403


def test_teachers_read_confirmed_uploads_only(client, directory, head):
    staff(directory, "teacher", TEACHER)
    teacher = as_user("teacher")
    upload_id = client.post(
        UPLOADS, headers=head, json={"text": UNLABELLED_SCIENCE}
    ).json()["upload_id"]
    one = f"{UPLOADS}/{upload_id}"

    # A draft is the admin's work in progress.
    assert client.get(UPLOADS, headers=teacher).json() == []
    assert client.get(one, headers=teacher).status_code == 404

    client.post(
        f"{one}/edits",
        headers=head,
        json={"edits": [{"section": 0, "class_level": "jss1"}]},
    )
    assert client.post(f"{one}/confirm", headers=head).status_code == 200

    assert [
        item["upload_id"] for item in client.get(UPLOADS, headers=teacher).json()
    ] == [upload_id]
    body = client.get(one, headers=teacher).json()
    assert body["status"] == "confirmed"
    assert body["section_list"][0]["class_level"] == "jss1"


def test_uploads_stay_in_their_own_school(client, directory, head):
    upload_id = client.post(
        UPLOADS, headers=head, json={"text": UNLABELLED_SCIENCE}
    ).json()["upload_id"]

    directory.create_school("other_school", "Other School", ACTIVE)
    staff(directory, "other_head", SCHOOL_ADMIN, school="other_school")
    other = as_user("other_head", "other_school")

    assert client.get(UPLOADS, headers=other).json() == []
    assert client.get(f"{UPLOADS}/{upload_id}", headers=other).status_code == 404
    assert (
        client.post(f"{UPLOADS}/{upload_id}/confirm", headers=other).status_code == 404
    )
    # Naming the other school without a membership there is refused.
    assert (
        client.get(UPLOADS, headers=as_user("head", "other_school")).status_code == 403
    )

    from tinsel_api import dependencies

    path = dependencies.get_database(DEMO_SCHOOL_ID).database_path
    other_path = dependencies.get_database("other_school").database_path

    with closing(sqlite3.connect(path)) as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM scheme_uploads").fetchone()[0] == 1
        )

    with closing(sqlite3.connect(other_path)) as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM scheme_uploads").fetchone()[0] == 0
        )
