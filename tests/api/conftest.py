"""Shared helpers for API tests: a signed-in learner in a test school."""

from dataclasses import dataclass

import pytest

from tinsel_edu.directory import ACTIVE, STUDENT


@dataclass
class SignedIn:
    """A development-mode account with an active membership in one school."""

    institution_id: str
    learner_id: str
    repositories: dict

    @property
    def headers(self) -> dict[str, str]:
        return {
            "X-Tinsel-Dev-User": self.learner_id,
            "X-Tinsel-Institution": self.institution_id,
        }


def _sign_in(institution_id: str, learner_id: str, role: str = STUDENT) -> SignedIn:
    """Create (if needed) an active school and an active member of it."""

    from tinsel_api import dependencies

    directory = dependencies.get_directory()

    try:
        directory.get_institution(institution_id)
    except KeyError:
        directory.create_school(institution_id, institution_id, ACTIVE)

    directory.sign_in("development", learner_id, account_id=learner_id)
    directory.add_member(learner_id, institution_id, role)

    return SignedIn(
        institution_id=institution_id,
        learner_id=learner_id,
        repositories=dependencies.get_repositories(institution_id),
    )


@pytest.fixture
def api_environment(monkeypatch, tmp_path):
    """Development sign-in, with all data under a temporary directory."""

    from tinsel_api import dependencies

    monkeypatch.setenv("TINSEL_AUTH_MODE", "development")
    monkeypatch.chdir(tmp_path)
    dependencies.clear_caches()

    try:
        yield
    finally:
        dependencies.clear_caches()


@pytest.fixture
def sign_in(api_environment):
    """Return a helper that signs a learner into a test school."""

    return _sign_in
