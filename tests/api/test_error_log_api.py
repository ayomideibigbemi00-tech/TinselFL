"""Unexpected API errors: a reference for the learner, a summary for admins."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinsel_api.error_log import ErrorLog
from tinsel_api.main import create_app


def _admin(directory, name="boss"):
    directory.sign_in("development", name, account_id=name)
    directory.make_platform_admin(name)
    return {"X-Tinsel-Dev-User": name}


@pytest.fixture
def app(api_environment, monkeypatch):
    monkeypatch.setenv("TINSEL_CORS_ORIGINS", "https://web.test")
    application = create_app()

    @application.get("/api/v1/learners/{learner_id}/boom")
    def boom(learner_id: str):
        raise RuntimeError(f"secret detail about {learner_id}")

    return application


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def directory(client):
    from tinsel_api import dependencies

    return dependencies.get_directory()


def test_an_unexpected_error_gives_a_reference_and_a_summary(client, directory):
    response = client.get(
        "/api/v1/learners/ada-123/boom", headers={"Origin": "https://web.test"}
    )

    assert response.status_code == 500
    error_id = response.json()["error_id"]
    assert error_id in response.json()["detail"]
    assert "secret" not in response.text
    # The browser may read it: CORS headers are on the error answer too.
    assert response.headers["access-control-allow-origin"] == "https://web.test"

    listed = client.get("/api/v1/platform/errors", headers=_admin(directory))

    assert listed.status_code == 200
    (summary,) = listed.json()
    assert summary["error_id"] == error_id
    assert summary["method"] == "GET"
    assert summary["route"] == "/api/v1/learners/{learner_id}/boom"
    assert summary["error_type"] == "RuntimeError"
    assert summary["location"].startswith("test_error_log_api.py:")
    # Never the learner's ID or the error message.
    assert "ada-123" not in listed.text
    assert "secret" not in listed.text


def test_the_full_error_goes_to_the_log(client, caplog):
    with caplog.at_level("ERROR", logger="tinsel_api.errors"):
        error_id = client.get("/api/v1/learners/ada/boom").json()["error_id"]

    (record,) = [r for r in caplog.records if r.name == "tinsel_api.errors"]
    assert error_id in record.getMessage()
    assert record.exc_info[0] is RuntimeError


def test_the_summaries_live_beside_the_directory_not_with_schools(client, directory):
    client.get("/api/v1/learners/ada/boom")

    data = directory.path.parent
    assert (data / "api-errors.db").exists()
    assert not list((data / "institutions").glob("api-errors*"))


def test_planned_errors_are_not_recorded(client, directory):
    assert client.get("/api/v1/subjects").status_code in (401, 403)

    listed = client.get("/api/v1/platform/errors", headers=_admin(directory))
    assert listed.json() == []


def test_only_tinsel_admins_see_errors(client, directory):
    directory.sign_in("development", "someone", account_id="someone")

    response = client.get(
        "/api/v1/platform/errors", headers={"X-Tinsel-Dev-User": "someone"}
    )

    assert response.status_code == 403


def _raise():
    raise ValueError("x")


def _error():
    try:
        _raise()
    except ValueError as error:
        return error


def test_only_the_newest_summaries_are_kept(tmp_path: Path):
    log = ErrorLog(tmp_path / "api-errors.db")

    ids = [log.record(_error(), method="GET", route="/r", keep=3) for _ in range(5)]

    assert [item.error_id for item in log.recent()] == ids[:1:-1]


def test_a_broken_store_never_hides_the_error(tmp_path: Path, caplog):
    # A folder where the file should be: storing fails, the reference does not.
    (tmp_path / "api-errors.db").mkdir()
    log = ErrorLog(tmp_path / "api-errors.db")

    with caplog.at_level("ERROR", logger="tinsel_api.errors"):
        error_id = log.record(_error(), method="POST", route="/r")

    assert len(error_id) == 8
    assert any(error_id in r.getMessage() for r in caplog.records)


def test_no_file_means_no_errors(tmp_path: Path):
    log = ErrorLog(tmp_path / "absent.db")

    assert log.recent() == []
    assert not (tmp_path / "absent.db").exists()


def test_summary_columns_hold_no_message(tmp_path: Path):
    log = ErrorLog(tmp_path / "api-errors.db")
    log.record(_error(), method="GET", route="/r")

    with closing(sqlite3.connect(tmp_path / "api-errors.db")) as connection:
        columns = [
            row[1] for row in connection.execute("PRAGMA table_info(api_errors)")
        ]

    assert columns == [
        "error_id",
        "occurred_at",
        "method",
        "route",
        "error_type",
        "location",
    ]
