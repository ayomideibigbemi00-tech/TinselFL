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


def _clerk_env(monkeypatch, public_key):
    from cryptography.hazmat.primitives import serialization

    pem = public_key.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    monkeypatch.setenv("TINSEL_AUTH_MODE", "clerk")
    monkeypatch.setenv("TINSEL_CLERK_ISSUER", "https://example.clerk.accounts.dev")
    monkeypatch.setenv("TINSEL_CLERK_JWT_KEY", pem)
    monkeypatch.setenv("TINSEL_CLERK_AUTHORIZED_PARTIES", "http://localhost:5173")


def _token(private_key, subject, issued_at):
    import jwt

    claims = {
        "iss": "https://example.clerk.accounts.dev",
        "sub": subject,
        "iat": issued_at,
        "nbf": issued_at,
        "exp": issued_at + 120,
        "azp": "http://localhost:5173",
    }
    return jwt.encode(claims, private_key, algorithm="RS256")


def test_signed_in_user_cannot_escape_the_limit_by_changing_headers(
    monkeypatch, tmp_path
):
    import time

    from cryptography.hazmat.primitives.asymmetric import rsa

    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _clerk_env(monkeypatch, private.public_key())
    monkeypatch.setenv("TINSEL_RATE_LIMIT_PER_MINUTE", "3")
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        client = TestClient(create_app())
        now = int(time.time())

        def post(subject, attempt):
            # A fresh token and a different dev-user header on every request,
            # as an attacker rotating headers would send.
            return client.post(
                "/api/v1/me/profile",
                json={"display_name": "Ada"},
                headers={
                    "Authorization": f"Bearer {_token(private, subject, now - attempt)}",
                    "X-Tinsel-Dev-User": f"someone-{attempt}",
                },
            )

        assert [post("user_ada", i).status_code for i in range(3)] == [200] * 3
        assert post("user_ada", 3).status_code == 429
        # Another account has its own allowance.
        assert post("user_bob", 0).status_code == 200
    finally:
        dependencies.clear_caches()


def test_caller_key_prefers_the_verified_account(monkeypatch):
    from tinsel_api.rate_limit import caller_key

    monkeypatch.setenv("TINSEL_AUTH_MODE", "development")
    assert caller_key(None, "ada", "1.2.3.4") == "user:development:ada"

    monkeypatch.setenv("TINSEL_AUTH_MODE", "clerk")
    monkeypatch.delenv("TINSEL_CLERK_ISSUER", raising=False)
    # Not signed in: a worker or backup token, or failing that the address.
    worker = caller_key("Bearer worker-token", "ada", "1.2.3.4")
    assert worker.startswith("token:")
    assert worker == caller_key("Bearer worker-token", "bob", "5.6.7.8")
    assert caller_key(None, "ada", "1.2.3.4") == "ip:1.2.3.4"


def test_idle_buckets_are_swept(monkeypatch):
    from tinsel_api import rate_limit

    monkeypatch.setattr(rate_limit, "SWEEP_EVERY", 5)
    limiter = rate_limit.SlidingWindowRateLimiter(max_requests=10, window_seconds=60)

    for index in range(4):
        limiter.check(f"caller-{index}", "/x", now=0.0)
    assert len(limiter._buckets) == 4

    # Long after the window, the fifth check sweeps the idle buckets away.
    limiter.check("late", "/x", now=1000.0)
    assert set(limiter._buckets) == {"g:late"}
