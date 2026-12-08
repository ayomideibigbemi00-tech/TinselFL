"""Tests for the concept content endpoint."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.seed import seed_institution


@pytest.fixture
def client(monkeypatch, tmp_path):
    from tinsel_api import dependencies

    monkeypatch.setenv("TINSEL_INSTITUTION_ID", "content_api_test")
    monkeypatch.chdir(tmp_path)
    dependencies.get_database.cache_clear()

    try:
        seed_institution(dependencies.get_repositories()["database"])
        yield TestClient(create_app())
    finally:
        dependencies.get_database.cache_clear()


def test_concept_content_returns_lesson_then_examples(client):
    response = client.get("/api/v1/concepts/long_division/content")

    assert response.status_code == 200
    items = response.json()
    assert [item["kind"] for item in items] == [
        "lesson",
        "worked_example",
        "worked_example",
    ]
    assert all(item["concept_id"] == "long_division" for item in items)
    assert set(items[0]) == {
        "content_id",
        "concept_id",
        "kind",
        "title",
        "body",
        "position",
    }


def test_unknown_concept_returns_404(client):
    response = client.get("/api/v1/concepts/no_such_concept/content")

    assert response.status_code == 404
    assert response.json()["detail"] == "Concept not found"


def test_whitespace_concept_id_returns_422(client):
    response = client.get("/api/v1/concepts/%20/content")

    assert response.status_code == 422


def test_seeded_curriculum_is_discoverable_through_the_api(client):
    subjects = client.get("/api/v1/subjects").json()
    topics = client.get("/api/v1/subjects/arithmetic/topics").json()
    concepts = client.get("/api/v1/topics/arith_division/concepts").json()

    assert [subject["subject_id"] for subject in subjects] == ["arithmetic"]
    assert len(topics) == 3
    assert {concept["concept_id"] for concept in concepts} == {
        "short_division",
        "long_division",
    }
