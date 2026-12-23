"""Tests for the learner mastery map and browser access (CORS)."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.seed import seed_institution


@pytest.fixture
def signed_in(sign_in):
    signed_in = sign_in("map_school", "ada")
    seed_institution(signed_in.repositories["database"])
    return signed_in


def test_mastery_map_lists_every_concept_as_not_started(signed_in):
    client = TestClient(create_app(), headers=signed_in.headers)

    response = client.get("/api/v1/learners/ada/mastery-map")

    assert response.status_code == 200
    items = {item["concept_id"]: item for item in response.json()}
    assert set(items) == {
        "place_value",
        "multiplication_facts",
        "short_division",
        "long_division",
    }
    assert {item["band"] for item in items.values()} == {"not_started"}
    assert "short_division" in items["long_division"]["prerequisites"]
    assert "mastery" not in items["long_division"]


def test_mastery_map_shows_band_after_answers(signed_in):
    client = TestClient(create_app(), headers=signed_in.headers)
    questions = signed_in.repositories["questions"].get_by_concept("place_value")

    for question in questions:
        client.post(
            "/api/v1/learners/ada/answers",
            json={
                "question_id": question.question_id,
                "submitted_answer": question.correct_answer,
            },
        )

    items = {
        item["concept_id"]: item
        for item in client.get("/api/v1/learners/ada/mastery-map").json()
    }

    assert items["place_value"]["attempts"] == len(questions)
    assert items["place_value"]["band"] in {"developing", "mastered"}


def test_mastery_map_is_private_to_the_learner(signed_in):
    client = TestClient(create_app(), headers=signed_in.headers)

    assert client.get("/api/v1/learners/bola/mastery-map").status_code == 403


def test_mastery_history_ends_with_the_mastery_map(signed_in):
    client = TestClient(create_app(), headers=signed_in.headers)
    assert client.get("/api/v1/learners/ada/mastery-history").json() == {
        "learner_id": "ada",
        "points": [],
    }

    questions = signed_in.repositories["questions"].get_by_concept("place_value")
    for question in questions:
        client.post(
            "/api/v1/learners/ada/answers",
            json={
                "question_id": question.question_id,
                "submitted_answer": question.correct_answer,
            },
        )

    points = client.get("/api/v1/learners/ada/mastery-history").json()["points"]
    started = {
        item["concept_id"]: item["band"]
        for item in client.get("/api/v1/learners/ada/mastery-map").json()
        if item["band"] != "not_started"
    }

    assert len(points) == 1
    assert set(points[0]) == {"at", "bands"}
    assert points[0]["bands"] == started


def test_mastery_history_is_private_to_the_learner(signed_in):
    client = TestClient(create_app(), headers=signed_in.headers)

    assert client.get("/api/v1/learners/bola/mastery-history").status_code == 403


def test_no_cross_origin_access_by_default(api_environment, monkeypatch):
    monkeypatch.delenv("TINSEL_CORS_ORIGINS", raising=False)
    client = TestClient(create_app())

    response = client.options(
        "/api/v1/me",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert "access-control-allow-origin" not in response.headers


def test_configured_origin_may_call_the_api(api_environment, monkeypatch):
    monkeypatch.setenv("TINSEL_CORS_ORIGINS", "https://app.tinsel.example")
    client = TestClient(create_app())

    allowed = client.options(
        "/api/v1/me",
        headers={
            "Origin": "https://app.tinsel.example",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,x-tinsel-institution",
        },
    )
    refused = client.options(
        "/api/v1/me",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == (
        "https://app.tinsel.example"
    )
    assert "access-control-allow-origin" not in refused.headers
