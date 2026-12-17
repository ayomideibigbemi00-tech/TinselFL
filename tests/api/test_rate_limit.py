"""Tests for in-memory POST rate limiting."""

from fastapi.testclient import TestClient
from tinsel_api import dependencies
from tinsel_api.main import create_app


def test_post_rate_limit_returns_429_with_retry_after(monkeypatch, tmp_path):
    monkeypatch.setenv("TINSEL_AUTH_MODE", "development")
    monkeypatch.setenv("TINSEL_RATE_LIMIT_PER_MINUTE", "3")
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        client = TestClient(create_app())
        headers = {"X-Tinsel-Dev-User": "ada"}

        # GET requests are not rate-limited by the POST limiter.
        for _ in range(5):
            assert client.get("/api/v1/me", headers=headers).status_code == 200

        # First 3 POSTs pass; the 4th is rejected with 429 + Retry-After.
        for _ in range(3):
            resp = client.post(
                "/api/v1/me/profile",
                json={"display_name": "Ada"},
                headers=headers,
            )
            assert resp.status_code == 200

        blocked = client.post(
            "/api/v1/me/profile",
            json={"display_name": "Ada"},
            headers=headers,
        )
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) >= 1
    finally:
        dependencies.clear_caches()


def test_rate_limit_zero_disables_limiting(monkeypatch, tmp_path):
    monkeypatch.setenv("TINSEL_AUTH_MODE", "development")
    monkeypatch.setenv("TINSEL_RATE_LIMIT_PER_MINUTE", "0")
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        client = TestClient(create_app())
        headers = {"X-Tinsel-Dev-User": "ada"}
        for _ in range(5):
            resp = client.post(
                "/api/v1/me/profile",
                json={"display_name": "Ada"},
                headers=headers,
            )
            assert resp.status_code == 200
    finally:
        dependencies.clear_caches()
