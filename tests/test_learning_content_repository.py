"""Tests for the learning-content repository."""

import sqlite3

import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.content import LESSON, WORKED_EXAMPLE, LearningContent
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    LearningContentRepository,
    SubjectRepository,
    TopicRepository,
)


@pytest.fixture
def database(tmp_path):
    database = Database(institution_id="test_school", database_directory=tmp_path)
    database.initialize()

    AcademicFieldRepository(database).add(AcademicField("maths", "Maths"))
    SubjectRepository(database).add(Subject("arithmetic", "Arithmetic", "maths"))
    TopicRepository(database).add(Topic("division", "Division", "arithmetic"))
    ConceptRepository(database).add(
        Concept("long_division", "Long division", "arithmetic", "division")
    )
    ConceptRepository(database).add(
        Concept("short_division", "Short division", "arithmetic", "division")
    )

    return database


@pytest.fixture
def repository(database):
    return LearningContentRepository(database)


def content(content_id, kind=LESSON, position=0, concept_id="long_division"):
    return LearningContent(
        content_id=content_id,
        concept_id=concept_id,
        kind=kind,
        title=f"Title {content_id}",
        body=f"Body {content_id}",
        position=position,
    )


def test_add_and_get_round_trip(repository):
    item = content("ld_lesson")

    repository.add(item)

    assert repository.get("ld_lesson") == item


def test_get_unknown_content_raises_key_error(repository):
    with pytest.raises(KeyError, match="missing"):
        repository.get("missing")


def test_get_by_concept_returns_lessons_then_examples_in_position_order(repository):
    repository.add(content("ex_2", WORKED_EXAMPLE, 1))
    repository.add(content("lesson_2", LESSON, 1))
    repository.add(content("ex_1", WORKED_EXAMPLE, 0))
    repository.add(content("lesson_1", LESSON, 0))

    ordered = [item.content_id for item in repository.get_by_concept("long_division")]

    assert ordered == ["lesson_1", "lesson_2", "ex_1", "ex_2"]


def test_get_by_concept_only_returns_that_concept(repository):
    repository.add(content("ld_lesson"))
    repository.add(content("sd_lesson", concept_id="short_division"))

    items = repository.get_by_concept("short_division")

    assert [item.content_id for item in items] == ["sd_lesson"]


def test_get_by_concept_with_no_content_is_empty(repository):
    assert repository.get_by_concept("long_division") == []


def test_content_requires_an_existing_concept(repository):
    with pytest.raises(sqlite3.IntegrityError):
        repository.add(content("orphan", concept_id="no_such_concept"))


def test_duplicate_position_for_same_concept_and_kind_is_rejected(repository):
    repository.add(content("a", WORKED_EXAMPLE, 0))

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(content("b", WORKED_EXAMPLE, 0))


def test_same_position_is_allowed_for_lesson_and_example(repository):
    repository.add(content("a", LESSON, 0))
    repository.add(content("b", WORKED_EXAMPLE, 0))

    assert len(repository.get_by_concept("long_division")) == 2


def test_add_with_connection_joins_the_callers_transaction(database, repository):
    connection = database.connect()

    try:
        with pytest.raises(RuntimeError), connection:
            repository.add(content("rolled_back"), connection=connection)
            raise RuntimeError("abort")
    finally:
        connection.close()

    assert repository.get_by_concept("long_division") == []


def test_database_rejects_invalid_kind(database):
    connection = database.connect()

    try:
        with pytest.raises(sqlite3.IntegrityError), connection:
            connection.execute(
                """
                INSERT INTO learning_content
                    (content_id, concept_id, kind, title, body, position)
                VALUES ('x', 'long_division', 'video', 't', 'b', 0)
                """
            )
    finally:
        connection.close()


def test_regular_body_is_stored_and_read_back(tmp_path):
    import dataclasses

    from tinsel_edu.content import LESSON, LearningContent
    from tinsel_edu.database import Database
    from tinsel_edu.repositories import LearningContentRepository
    from tinsel_edu.seed import build_demo_curriculum, seed_institution

    database = Database("regular_school", database_directory=tmp_path)
    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    concept_id = curriculum.concepts[0].concept_id
    item = LearningContent(
        content_id="extra_lesson",
        concept_id=concept_id,
        kind=LESSON,
        title="Extra",
        body="Long and careful.",
        position=9,
        regular_body="Short.",
    )
    repository = LearningContentRepository(database)
    repository.add(item)

    assert repository.get("extra_lesson") == item
    assert dataclasses.replace(item, regular_body="") != item
