"""The generation worker's API and the Tinsel admin's controls."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tests.api.test_curriculum_uploads_api import JSS2, UPLOADS, as_user, staff
from tests.test_school_content import SCHEME, renamed_topic
from tinsel_edu.content_jobs import id_prefix
from tinsel_edu.demo_school import DEMO_SCHOOL_ID, seed_demo_school
from tinsel_edu.directory import SCHOOL_ADMIN, TEACHER

TOKEN = "t" * 40
WORKER = {"Authorization": f"Bearer {TOKEN}"}
CLAIM = "/api/v1/worker/jobs/claim"
OVERVIEW = "/api/v1/platform/content-jobs"


@pytest.fixture
def directory(api_environment, monkeypatch):
    from tinsel_api import dependencies

    monkeypatch.setenv("TINSEL_WORKER_TOKEN", TOKEN)
    monkeypatch.delenv("TINSEL_GITHUB_TOKEN", raising=False)
    directory = dependencies.get_directory()
    seed_demo_school(directory, JSS2)
    return directory


@pytest.fixture
def client(directory):
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def confirmed(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    head = as_user("head")
    upload = client.post(
        UPLOADS, headers=head, json={"text": SCHEME, "training_allowed": True}
    ).json()
    edits = [
        {"section": item["index"], "class_level": "jss1"}
        for item in upload["section_list"]
        if not item["class_level"]
    ]

    if edits:
        client.post(
            f"{UPLOADS}/{upload['upload_id']}/edits",
            headers=head,
            json={"edits": edits},
        )

    response = client.post(f"{UPLOADS}/{upload['upload_id']}/confirm", headers=head)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def tinsel_admin(directory):
    directory.sign_in("development", "boss", account_id="boss")
    directory.make_platform_admin("boss")
    return {"X-Tinsel-Dev-User": "boss"}


def test_confirming_shows_what_happens_to_each_topic(confirmed):
    statuses = [
        topic["content_status"]
        for section in confirmed["section_list"]
        for topic in section["topics"]
    ]

    assert statuses.count("reused") == 3
    assert statuses.count("queued") == 1
    assert statuses.count("unsupported") == 1


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Bearer wrong"}, as_user("head")]
)
def test_the_worker_needs_its_token(client, headers):
    assert client.post(CLAIM, headers=headers, json={}).status_code == 401


def test_no_token_on_the_server_means_no_worker(client, monkeypatch):
    monkeypatch.setenv("TINSEL_WORKER_TOKEN", "short")

    assert client.post(CLAIM, headers=WORKER, json={}).status_code == 503


def test_claim_complete_and_the_topic_reaches_the_school(client, confirmed):
    job = client.post(CLAIM, headers=WORKER, json={}).json()["job"]

    assert job["title"] == "Estimation and approximation in market prices"
    assert job["class_level"] == "jss1"
    assert job["training_allowed"] is True
    assert job["job_id"].startswith(f"{DEMO_SCHOOL_ID}.job_")
    assert client.post(CLAIM, headers=WORKER, json={}).json() == {"job": None}

    prefix = id_prefix("jss1", job["job_id"])
    response = client.post(
        f"/api/v1/worker/jobs/{job['job_id']}/complete",
        headers=WORKER,
        json={
            "topic_toml": renamed_topic(prefix),
            "records": [{"file": "drafts.jsonl"}],
        },
    )

    assert response.json() == {"status": "done", "error": ""}
    upload = client.get(
        f"{UPLOADS}/{confirmed['upload_id']}", headers=as_user("head")
    ).json()
    statuses = [
        t["content_status"] for s in upload["section_list"] for t in s["topics"]
    ]
    assert "done" in statuses and "queued" not in statuses

    from tinsel_api.dependencies import get_database

    with get_database(DEMO_SCHOOL_ID).connect() as connection:
        found = connection.execute(
            "SELECT COUNT(*) FROM concepts WHERE topic_id = ?", (prefix + "topic",)
        ).fetchone()[0]
        logs = connection.execute("SELECT COUNT(*) FROM content_job_logs").fetchone()[0]

    assert found > 0
    assert logs == 1


def test_a_refused_topic_counts_as_an_attempt(client, confirmed):
    job = client.post(CLAIM, headers=WORKER, json={}).json()["job"]

    response = client.post(
        f"/api/v1/worker/jobs/{job['job_id']}/complete",
        headers=WORKER,
        json={"topic_toml": renamed_topic("jss1_other_")},
    )

    assert response.json()["status"] == "queued"
    assert "this job" in response.json()["error"]
    assert client.post(CLAIM, headers=WORKER, json={}).json()["job"]["attempt"] == 2


def test_handing_back_when_the_models_are_offline(client, confirmed):
    job = client.post(CLAIM, headers=WORKER, json={}).json()["job"]
    fail = f"/api/v1/worker/jobs/{job['job_id']}/fail"

    response = client.post(
        fail, headers=WORKER, json={"reason": "offline", "retry": True, "records": []}
    )

    assert response.json()["status"] == "queued"
    assert client.post(fail, headers=WORKER, json={"retry": True}).status_code == 409
    assert client.post(CLAIM, headers=WORKER, json={}).json()["job"]["attempt"] == 1


def test_unknown_jobs(client, confirmed):
    for ref in ("nowhere.job_1", f"{DEMO_SCHOOL_ID}.job_missing", "nodot"):
        response = client.post(
            f"/api/v1/worker/jobs/{ref}/fail", headers=WORKER, json={}
        )
        assert response.status_code == 404


def test_tinsel_admins_see_counts_and_can_requeue(client, confirmed, tinsel_admin):
    overview = client.get(OVERVIEW, headers=tinsel_admin).json()

    assert overview["run_now_available"] is False
    [school] = overview["schools"]
    assert school["institution_id"] == DEMO_SCHOOL_ID
    assert school["counts"]["queued"] == 1
    assert client.post(f"{OVERVIEW}/requeue-failed", headers=tinsel_admin).json() == {
        "requeued": 0
    }

    response = client.post(f"{OVERVIEW}/run", headers=tinsel_admin)
    assert response.status_code == 503
    assert "TINSEL_GITHUB_TOKEN" in response.json()["detail"]


def test_run_now_starts_the_github_workflow(client, tinsel_admin, monkeypatch):
    calls = []

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(request, timeout):
        calls.append((request.full_url, request.headers, request.data))
        return Reply()

    from tinsel_api import content_worker

    monkeypatch.setenv("TINSEL_GITHUB_TOKEN", "ghp_test")
    monkeypatch.setattr(content_worker.urllib.request, "urlopen", fake_urlopen)

    response = client.post(f"{OVERVIEW}/run", headers=tinsel_admin)

    assert response.json()["started"] is True
    [(url, headers, data)] = calls
    assert url.endswith("/actions/workflows/content-worker.yml/dispatches")
    assert headers["Authorization"] == "Bearer ghp_test"
    assert data == b'{"ref": "main"}'


def test_school_staff_cannot_use_the_tinsel_admin_controls(client, directory):
    staff(directory, "head", SCHOOL_ADMIN)
    staff(directory, "teacher", TEACHER)

    for name in ("head", "teacher"):
        assert client.get(OVERVIEW, headers=as_user(name)).status_code == 403
        assert client.post(f"{OVERVIEW}/run", headers=as_user(name)).status_code == 403


def test_a_planning_failure_is_caught_up_by_the_worker(client, directory, monkeypatch):
    from tinsel_api import curriculum_uploads

    def broken(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(curriculum_uploads, "plan_upload", broken)
    staff(directory, "head", SCHOOL_ADMIN)
    head = as_user("head")
    upload = client.post(UPLOADS, headers=head, json={"text": SCHEME}).json()
    client.post(
        f"{UPLOADS}/{upload['upload_id']}/edits",
        headers=head,
        json={"edits": [{"section": 1, "class_level": "jss1"}]},
    )
    confirmed = client.post(f"{UPLOADS}/{upload['upload_id']}/confirm", headers=head)

    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"

    # The worker's claim plans it.
    job = client.post(CLAIM, headers=WORKER, json={}).json()["job"]
    assert job["title"] == "Estimation and approximation in market prices"


def test_the_worker_also_serves_tinsel_independent(
    client, directory, tinsel_admin, tmp_path
):
    from tinsel_api.dependencies import get_database

    from tinsel_edu.directory import INDEPENDENT_INSTITUTION_ID
    from tinsel_edu.scheme_library import import_library

    root = tmp_path / "schemes"
    (root / "jss1").mkdir(parents=True)
    (root / "jss1" / "mathematics.txt").write_text(SCHEME)
    summary = import_library(get_database(INDEPENDENT_INSTITUTION_ID), root=root)
    assert summary.count("imported") == 1

    overview = client.get(OVERVIEW, headers=tinsel_admin).json()
    [independent] = overview["schools"]
    assert independent["institution_id"] == INDEPENDENT_INSTITUTION_ID
    assert independent["counts"]["queued"] == 1

    job = client.post(CLAIM, headers=WORKER, json={}).json()["job"]
    assert job["job_id"].startswith(f"{INDEPENDENT_INSTITUTION_ID}.job_")
    response = client.post(
        f"/api/v1/worker/jobs/{job['job_id']}/fail",
        headers=WORKER,
        json={"reason": "offline", "retry": True},
    )
    assert response.status_code == 200
