"""Teachers upload lesson notes and use them as their topics' lessons."""

import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.content import LESSON
from tinsel_edu.content_jobs import ContentJobRepository
from tinsel_edu.demo_school import DEMO_SCHOOL_ID, grant, seed_demo_school
from tinsel_edu.directory import SCHOOL_ADMIN, TEACHER

ROOT = Path(__file__).resolve().parents[2]
JSS2 = ROOT / "curricula/nerdc/jss2-mathematics"
NOTES = "/api/v1/school/lesson-notes"
UPLOADS = "/api/v1/school/curriculum/uploads"

SCHEME = """JSS 2 MATHEMATICS
FIRST TERM
Week 1: Standard form
JSS 2 BASIC SCIENCE
FIRST TERM
Week 1: Living things and non-living things
JSS 1 BASIC SCIENCE
FIRST TERM
Week 1: Family health: personal hygiene
"""

STANDARD_FORM = """Subject: Mathematics
Class: JSS 2
Week: 1
Topic: Standard form

A number in standard form is written as A x 10^n, where A is at least 1 and
less than 10, and n is a whole number.

To write 45 000 in standard form, move the decimal point 4 places to the
left: 45 000 = 4.5 x 10^4.
"""

LIVING = """Subject: Basic Science
Class: JSS 2
Topic: Living things and non-living things

Living things feed, breathe, grow, move, reproduce, respond to changes and
get rid of waste. Non-living things such as stones and chairs do not.
"""


def as_user(name):
    return {"X-Tinsel-Dev-User": name, "X-Tinsel-Institution": DEMO_SCHOOL_ID}


def staff(directory, name, role, classes=()):
    directory.sign_in("development", name, name, f"{name}@x.test", name)
    grant(directory, f"{name}@x.test", role, DEMO_SCHOOL_ID, classes)
    return as_user(name)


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


@pytest.fixture
def head(directory, client):
    headers = staff(directory, "head", SCHOOL_ADMIN)
    upload = client.post(UPLOADS, headers=headers, json={"text": SCHEME}).json()
    confirmed = client.post(f"{UPLOADS}/{upload['upload_id']}/confirm", headers=headers)
    assert confirmed.status_code == 200, confirmed.text
    return headers


@pytest.fixture
def teacher(directory, head):
    return staff(directory, "okafor", TEACHER, ("jss2",))


def upload(client, headers, text):
    response = client.post(NOTES, headers=headers, json={"text": text})
    assert response.status_code == 201, response.text
    return response.json()


def lessons(concept_id):
    from tinsel_api import dependencies

    content = dependencies.get_repositories(DEMO_SCHOOL_ID)["content"]
    return [item for item in content.get_by_concept(concept_id) if item.kind == LESSON]


def test_a_teacher_s_note_becomes_the_lesson(client, teacher):
    note = upload(client, teacher, STANDARD_FORM)

    assert note["status"] == "draft"
    assert note["class_level"] == "jss2" and note["week"] == 1
    best = note["suggestions"][0]
    assert best["title"] == "Standard form" and best["content_status"] == "reused"
    # Only the teacher's own class is offered.
    assert {item["class_level"] for item in note["suggestions"]} == {"jss2"}

    used = client.post(
        f"{NOTES}/{note['note_id']}/use",
        headers=teacher,
        json={"job_id": best["job_id"]},
    )

    assert used.status_code == 200, used.text
    body = used.json()
    assert body["status"] == "in_use"
    assert body["topic"]["title"] == "Standard form"
    covered = [c for c in body["concepts"] if c["note_lessons"]]
    assert covered
    concept_id = covered[0]["concept_id"]
    assert lessons(concept_id)[0].title.startswith("Your teacher's notes")

    withdrawn = client.post(f"{NOTES}/{note['note_id']}/withdraw", headers=teacher)

    assert withdrawn.json()["status"] == "withdrawn"
    assert not lessons(concept_id)[0].title.startswith("Your teacher's notes")
    assert withdrawn.json()["suggestions"]  # ready to be used again


def test_a_note_for_an_unwritten_topic_waits_for_the_worker(client, teacher):
    note = upload(client, teacher, LIVING)
    best = note["suggestions"][0]
    assert best["title"] == "Living things and non-living things"
    assert best["content_status"] == "unsupported"

    used = client.post(
        f"{NOTES}/{note['note_id']}/use",
        headers=teacher,
        json={"job_id": best["job_id"]},
    ).json()

    assert used["status"] == "waiting"
    assert used["topic"]["content_status"] == "queued"
    from tinsel_api import dependencies

    job = ContentJobRepository(dependencies.get_database(DEMO_SCHOOL_ID)).get(
        best["job_id"]
    )
    assert job.brief["note"]["note_id"] == note["note_id"]


def test_teachers_keep_to_their_classes_and_their_own_notes(
    client, directory, teacher, head
):
    topics = client.get(f"{NOTES}/topics", headers=teacher).json()
    assert {item["class_level"] for item in topics} == {"jss2"}
    every = client.get(f"{NOTES}/topics", headers=head).json()
    jss1 = next(item for item in every if item["class_level"] == "jss1")

    note = upload(client, teacher, LIVING)
    refused = client.post(
        f"{NOTES}/{note['note_id']}/use",
        headers=teacher,
        json={"job_id": jss1["job_id"]},
    )
    assert refused.status_code == 404

    other = staff(directory, "bello", TEACHER, ("jss2",))
    assert client.get(f"{NOTES}/{note['note_id']}", headers=other).status_code == 404
    assert client.get(NOTES, headers=other).json() == []
    # The school admin sees every note.
    assert [item["note_id"] for item in client.get(NOTES, headers=head).json()] == [
        note["note_id"]
    ]


def test_photos_are_refused_with_advice(client, teacher):
    photo = base64.b64encode(b"\xff\xd8\xff\xe0 not really a photo").decode()

    response = client.post(
        NOTES,
        headers=teacher,
        json={"filename": "note.jpg", "content_base64": photo},
    )

    assert response.status_code == 422
    assert "copy text" in response.json()["detail"]


def test_a_file_or_text_but_not_both(client, teacher):
    response = client.post(
        NOTES, headers=teacher, json={"text": STANDARD_FORM, "content_base64": "eA=="}
    )

    assert response.status_code == 422


def test_students_cannot_upload_notes(client, directory, head):
    directory.sign_in("development", "pupil", "pupil", "pupil@x.test", "pupil")
    directory.add_member("pupil", DEMO_SCHOOL_ID, "student")

    response = client.post(NOTES, headers=as_user("pupil"), json={"text": LIVING})

    assert response.status_code == 403
