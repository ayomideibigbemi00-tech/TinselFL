"""Tests for database repositories."""

import sqlite3

import pytest

from tinsel_edu.curriculum import AcademicField
from tinsel_edu.database import Database
from tinsel_edu.repositories import AcademicFieldRepository


@pytest.fixture
def repository(tmp_path):
    """Create an initialized database and academic field repository."""

    database = Database(
        institution_id="test_school",
        database_directory=tmp_path,
    )
    database.initialize()

    return AcademicFieldRepository(database)


def test_add_and_get_academic_field(repository):
    field = AcademicField(
        field_id="science",
        name="Science",
        description="Scientific subjects",
    )

    repository.add(field)

    assert repository.get("science") == field


def test_get_unknown_academic_field_raises_error(repository):
    with pytest.raises(KeyError, match="Unknown academic field"):
        repository.get("unknown")


def test_get_all_returns_all_academic_fields(repository):
    science = AcademicField(
        field_id="science",
        name="Science",
        description="Scientific subjects",
    )
    mathematics = AcademicField(
        field_id="mathematics",
        name="Mathematics",
        description="Mathematical subjects",
    )

    repository.add(science)
    repository.add(mathematics)

    assert repository.get_all() == [mathematics, science]


def test_get_all_returns_empty_list_when_no_fields_exist(repository):
    assert repository.get_all() == []


def test_add_duplicate_academic_field_raises_error(repository):
    field = AcademicField(
        field_id="science",
        name="Science",
    )

    repository.add(field)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(field)


def test_repositories_are_isolated_between_institutions(tmp_path):
    school_a_database = Database(
        institution_id="school_a",
        database_directory=tmp_path,
    )
    school_b_database = Database(
        institution_id="school_b",
        database_directory=tmp_path,
    )

    school_a_database.initialize()
    school_b_database.initialize()

    school_a_repository = AcademicFieldRepository(school_a_database)
    school_b_repository = AcademicFieldRepository(school_b_database)

    school_a_repository.add(
        AcademicField(
            field_id="science",
            name="Science",
        )
    )

    assert len(school_a_repository.get_all()) == 1
    assert school_b_repository.get_all() == []
