"""The backup endpoint the nightly job calls."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.backup import read_backup, verify_backup

TOKEN = "b" * 40
URL = "/api/v1/backups"


@pytest.fixture(scope="module")
def keys():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    pem = private.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private, pem.decode()


@pytest.fixture
def client(api_environment, monkeypatch, keys, sign_in):
    monkeypatch.setenv("TINSEL_BACKUP_TOKEN", TOKEN)
    monkeypatch.setenv("TINSEL_BACKUP_PUBLIC_KEY", keys[1])
    monkeypatch.setenv("TINSEL_WORKER_TOKEN", "w" * 40)
    sign_in("school_a", "learner-1")

    with TestClient(create_app()) as client:
        yield client


def test_the_backup_job_gets_an_encrypted_backup(client, keys):
    response = client.post(URL, headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/zip"
    assert response.headers["cache-control"] == "no-store"

    manifest, _ = read_backup(response.content)
    names = {entry["name"] for entry in manifest["files"]}
    assert {"directory", "school_a"} <= names

    headers = verify_backup(response.content, keys[0])
    assert len(headers) == len(names)


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong"},
        {"Authorization": f"Basic {TOKEN}"},
        # The content worker's token is not enough.
        {"Authorization": "Bearer " + "w" * 40},
        # Nor is a signed-in learner.
        {"X-Tinsel-Dev-User": "learner-1", "X-Tinsel-Institution": "school_a"},
    ],
)
def test_anyone_else_is_refused(client, headers):
    assert client.post(URL, headers=headers).status_code == 401


def test_not_set_up_means_unavailable(client, monkeypatch):
    auth = {"Authorization": f"Bearer {TOKEN}"}
    monkeypatch.delenv("TINSEL_BACKUP_PUBLIC_KEY")
    assert client.post(URL, headers=auth).status_code == 503

    monkeypatch.setenv("TINSEL_BACKUP_TOKEN", "short")
    assert client.post(URL, headers=auth).status_code == 503


def test_a_bad_public_key_fails_without_sending_anything(client, monkeypatch):
    monkeypatch.setenv("TINSEL_BACKUP_PUBLIC_KEY", "not a key")
    response = client.post(URL, headers={"Authorization": f"Bearer {TOKEN}"})

    assert response.status_code == 500
    assert response.json() == {"detail": "The backup failed"}
