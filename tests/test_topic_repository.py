"""Tests for the topic repository."""

import sqlite3

import pytest

from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    SubjectRepository,
    TopicRepository,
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
    topic_repository = TopicRepository(database)

    field_repository.add(
        AcademicField(
            field_id="science",
            name="Science",
        )
    )

    subject_repository.add(
        Subject(
            subject_id="biology",
            name="Biology",
            field_id="science",
        )
    )

    return subject_repository, topic_repository


def test_add_and_get_topic(repositories):
    _, repository = repositories

    topic = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
        description="Study of cells",
    )

    repository.add(topic)

    assert repository.get("cells") == topic


def test_get_unknown_topic_raises_error(repositories):
    _, repository = repositories

    with pytest.raises(KeyError, match="Unknown topic"):
        repository.get("unknown")


def test_get_all_returns_topics_alphabetically(repositories):
    _, repository = repositories

    genetics = Topic(
        topic_id="genetics",
        name="Genetics",
        subject_id="biology",
    )
    cells = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )

    repository.add(genetics)
    repository.add(cells)

    assert repository.get_all() == [cells, genetics]


def test_get_all_returns_empty_list(repositories):
    _, repository = repositories

    assert repository.get_all() == []


def test_get_by_subject_returns_matching_topics(repositories):
    _, repository = repositories

    genetics = Topic(
        topic_id="genetics",
        name="Genetics",
        subject_id="biology",
    )
    cells = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )

    repository.add(genetics)
    repository.add(cells)

    assert repository.get_by_subject("biology") == [cells, genetics]


def test_get_by_subject_returns_empty_list_for_unknown_subject(repositories):
    _, repository = repositories

    assert repository.get_by_subject("unknown") == []


def test_add_subtopic(repositories):
    _, repository = repositories

    parent = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )
    child = Topic(
        topic_id="cell_structure",
        name="Cell Structure",
        subject_id="biology",
        parent_topic_id="cells",
    )

    repository.add(parent)
    repository.add(child)

    assert repository.get("cell_structure") == child


def test_get_subtopics_returns_direct_children(repositories):
    _, repository = repositories

    parent = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )
    child_one = Topic(
        topic_id="cell_structure",
        name="Cell Structure",
        subject_id="biology",
        parent_topic_id="cells",
    )
    child_two = Topic(
        topic_id="cell_division",
        name="Cell Division",
        subject_id="biology",
        parent_topic_id="cells",
    )
    grandchild = Topic(
        topic_id="mitosis",
        name="Mitosis",
        subject_id="biology",
        parent_topic_id="cell_division",
    )

    repository.add(parent)
    repository.add(child_one)
    repository.add(child_two)
    repository.add(grandchild)

    assert repository.get_subtopics("cells") == [
        child_two,
        child_one,
    ]


def test_get_subtopics_returns_empty_list(repositories):
    _, repository = repositories

    assert repository.get_subtopics("unknown") == []


def test_add_topic_with_unknown_subject_raises_error(repositories):
    _, repository = repositories

    topic = Topic(
        topic_id="unknown_topic",
        name="Unknown Topic",
        subject_id="unknown",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(topic)


def test_add_subtopic_with_unknown_parent_raises_error(repositories):
    _, repository = repositories

    topic = Topic(
        topic_id="orphan",
        name="Orphan Topic",
        subject_id="biology",
        parent_topic_id="unknown_parent",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(topic)


def test_add_duplicate_topic_raises_error(repositories):
    _, repository = repositories

    topic = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )

    repository.add(topic)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(topic)


def test_get_topic_tree_returns_depth_first_order(repositories):
    _, repository = repositories

    cells = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )
    cell_structure = Topic(
        topic_id="cell_structure",
        name="Cell Structure",
        subject_id="biology",
        parent_topic_id="cells",
    )
    nucleus = Topic(
        topic_id="nucleus",
        name="Nucleus",
        subject_id="biology",
        parent_topic_id="cell_structure",
    )
    cell_division = Topic(
        topic_id="cell_division",
        name="Cell Division",
        subject_id="biology",
        parent_topic_id="cells",
    )
    genetics = Topic(
        topic_id="genetics",
        name="Genetics",
        subject_id="biology",
    )

    for topic in (
        cells,
        cell_structure,
        nucleus,
        cell_division,
        genetics,
    ):
        repository.add(topic)

    assert repository.get_topic_tree("biology") == [
        cells,
        cell_division,
        cell_structure,
        nucleus,
        genetics,
    ]


def test_get_topic_tree_returns_empty_list(repositories):
    _, repository = repositories

    assert repository.get_topic_tree("biology") == []


def test_get_topic_tree_excludes_topics_from_other_subjects(repositories):
    _, repository = repositories

    topic = Topic(
        topic_id="cells",
        name="Cells",
        subject_id="biology",
    )

    repository.add(topic)

    assert repository.get_topic_tree("unknown_subject") == []
