"""Tests for Clerk token verification, using locally generated keys."""

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from tinsel_api import auth
from tinsel_api.auth import AuthenticationError, ClerkVerifier
from tinsel_api.main import create_app

ISSUER = "https://example.clerk.accounts.dev"


class FakeJWKSClient:
    """Stands in for Clerk's key endpoint, so tests never touch the network."""

    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        return jwt.PyJWK.from_dict(
            {
                **jwt.algorithms.RSAAlgorithm.to_jwk(self.public_key, as_dict=True),
                "alg": "RS256",
                "kid": "test",
            }
        )


@pytest.fixture(scope="module")
def keys():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private, private.public_key()


def make_token(private_key, **overrides):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "sub": "user_123",
        "iat": now,
        "nbf": now,
        "exp": now + 60,
        "azp": "http://localhost:5173",
    }
    claims.update(overrides)
    claims = {key: value for key, value in claims.items() if value is not None}
    return jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": "test"})


def verifier(public_key, parties=("http://localhost:5173",)):
    return ClerkVerifier(ISSUER, parties, FakeJWKSClient(public_key))


def test_valid_token_identifies_the_clerk_user(keys):
    private, public = keys

    identity = verifier(public).verify(f"Bearer {make_token(private)}")

    assert identity.provider == "clerk"
    assert identity.subject == "user_123"


@pytest.mark.parametrize(
    "header",
    [None, "", "Basic abc", "Bearer not-a-token"],
)
def test_missing_or_malformed_header_is_refused(keys, header):
    _, public = keys

    with pytest.raises(AuthenticationError):
        verifier(public).verify(header)


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": int(time.time()) - 60},
        {"nbf": int(time.time()) + 600},
        {"iss": "https://someone-else.example"},
        {"azp": "https://evil.example"},
        {"azp": None},
        {"sub": None},
    ],
)
def test_bad_claims_are_refused(keys, overrides):
    private, public = keys

    with pytest.raises(AuthenticationError):
        verifier(public).verify(f"Bearer {make_token(private, **overrides)}")


def test_token_signed_by_another_key_is_refused(keys):
    _, public = keys
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with pytest.raises(AuthenticationError):
        verifier(public).verify(f"Bearer {make_token(other)}")


def test_unconfigured_server_fails_closed(monkeypatch, tmp_path):
    from tinsel_api import dependencies

    monkeypatch.delenv("TINSEL_AUTH_MODE", raising=False)
    monkeypatch.delenv("TINSEL_CLERK_ISSUER", raising=False)
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        client = TestClient(create_app())
        response = client.get(
            "/api/v1/me",
            headers={"X-Tinsel-Dev-User": "student_1"},
        )

        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    finally:
        dependencies.clear_caches()


def test_clerk_mode_signs_in_through_the_api(keys, monkeypatch, tmp_path):
    from tinsel_api import dependencies

    private, public = keys
    monkeypatch.setenv("TINSEL_AUTH_MODE", "clerk")
    monkeypatch.setattr(dependencies, "clerk_verifier", lambda: verifier(public))
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        client = TestClient(create_app())
        token = make_token(private)
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        body = response.json()
        assert [m["institution_id"] for m in body["memberships"]] == [
            "tinsel_independent"
        ]

        again = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert again.json()["account"]["account_id"] == body["account"]["account_id"]
    finally:
        dependencies.clear_caches()


def test_unknown_auth_mode_is_refused(monkeypatch):
    monkeypatch.setenv("TINSEL_AUTH_MODE", "trust-me")

    with pytest.raises(AuthenticationError):
        auth.auth_mode()


def _pem(public_key):
    from cryptography.hazmat.primitives import serialization

    return public_key.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()


def test_a_configured_public_key_verifies_without_fetching_keys(keys, monkeypatch):
    private, public = keys
    one_line = _pem(public).strip().replace("\n", "\\n")
    monkeypatch.setenv("TINSEL_CLERK_ISSUER", ISSUER)
    monkeypatch.setenv("TINSEL_CLERK_JWT_KEY", one_line)
    monkeypatch.setenv("TINSEL_CLERK_AUTHORIZED_PARTIES", "http://localhost:5173")

    def no_network(url):
        raise AssertionError("must not fetch Clerk's keys")

    monkeypatch.setattr(auth, "_jwks_client", no_network)

    identity = auth.clerk_verifier().verify(f"Bearer {make_token(private)}")

    assert identity.subject == "user_123"


def test_a_configured_public_key_rejects_tokens_signed_by_another_key(
    keys, monkeypatch
):
    _, public = keys
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setenv("TINSEL_CLERK_ISSUER", ISSUER)
    monkeypatch.setenv("TINSEL_CLERK_JWT_KEY", _pem(public))

    with pytest.raises(AuthenticationError, match="Invalid or expired"):
        auth.clerk_verifier().verify(f"Bearer {make_token(other)}")


def test_a_malformed_public_key_fails_closed(monkeypatch):
    monkeypatch.setenv("TINSEL_CLERK_ISSUER", ISSUER)
    monkeypatch.setenv("TINSEL_CLERK_JWT_KEY", "not a key")

    with pytest.raises(AuthenticationError, match="not a PEM public key"):
        auth.clerk_verifier()
