"""Tests for the subject repository."""

import sqlite3

import pytest

from tinsel_edu.curriculum import AcademicField, Subject
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    SubjectRepository,
)


@pytest.fixture
def repositories(tmp_path):
    """Create an initialized database and its repositories."""

    database = Database(
        institution_id="test_school",
        database_directory=tmp_path,
    )
    database.initialize()

    field_repository = AcademicFieldRepository(database)
    subject_repository = SubjectRepository(database)

    field = AcademicField(
        field_id="science",
        name="Science",
    )
    field_repository.add(field)

    return field_repository, subject_repository


def test_add_and_get_subject(repositories):
    _, repository = repositories

    subject = Subject(
        subject_id="biology",
        name="Biology",
        field_id="science",
        description="Study of living organisms",
    )

    repository.add(subject)

    assert repository.get("biology") == subject


def test_get_unknown_subject_raises_error(repositories):
    _, repository = repositories

    with pytest.raises(KeyError, match="Unknown subject"):
        repository.get("unknown")


def test_get_all_returns_subjects_alphabetically(repositories):
    _, repository = repositories

    physics = Subject(
        subject_id="physics",
        name="Physics",
        field_id="science",
    )
    biology = Subject(
        subject_id="biology",
        name="Biology",
        field_id="science",
    )

    repository.add(physics)
    repository.add(biology)

    assert repository.get_all() == [biology, physics]


def test_get_all_returns_empty_list(repositories):
    _, repository = repositories

    assert repository.get_all() == []


def test_get_by_field_returns_matching_subjects(repositories):
    _, repository = repositories

    biology = Subject(
        subject_id="biology",
        name="Biology",
        field_id="science",
    )
    physics = Subject(
        subject_id="physics",
        name="Physics",
        field_id="science",
    )

    repository.add(biology)
    repository.add(physics)

    assert repository.get_by_field("science") == [biology, physics]


def test_get_by_field_returns_empty_list_for_unknown_field(repositories):
    _, repository = repositories

    assert repository.get_by_field("unknown") == []


def test_add_subject_with_unknown_field_raises_error(repositories):
    _, repository = repositories

    subject = Subject(
        subject_id="economics",
        name="Economics",
        field_id="unknown",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(subject)


def test_add_duplicate_subject_raises_error(repositories):
    _, repository = repositories

    subject = Subject(
        subject_id="biology",
        name="Biology",
        field_id="science",
    )

    repository.add(subject)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(subject)
