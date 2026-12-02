"""Tests for the concept repository."""

import sqlite3

import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    SubjectRepository,
    TopicRepository,
)


@pytest.fixture
def repository(tmp_path):
    """Create an initialized database and concept repository."""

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

    topic_repository.add(
        Topic(
            topic_id="cells",
            name="Cells",
            subject_id="biology",
        )
    )

    return ConceptRepository(database)


def test_add_and_get_concept(repository):
    concept = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
        description="Structure of the cell membrane",
    )

    repository.add(concept)

    assert repository.get("cell_membrane") == concept


def test_get_unknown_concept_raises_error(repository):
    with pytest.raises(KeyError, match="Unknown concept"):
        repository.get("unknown")


def test_get_all_returns_concepts_alphabetically(repository):
    genetics = Concept(
        concept_id="genetics",
        name="Genetics",
        subject_id="biology",
        topic_id="cells",
    )
    membrane = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )

    repository.add(genetics)
    repository.add(membrane)

    assert repository.get_all() == [membrane, genetics]


def test_get_all_returns_empty_list(repository):
    assert repository.get_all() == []


def test_get_by_topic_returns_matching_concepts(repository):
    membrane = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )
    nucleus = Concept(
        concept_id="nucleus",
        name="Nucleus",
        subject_id="biology",
        topic_id="cells",
    )

    repository.add(membrane)
    repository.add(nucleus)

    assert repository.get_by_topic("cells") == [membrane, nucleus]


def test_get_by_topic_returns_empty_list_for_unknown_topic(repository):
    assert repository.get_by_topic("unknown") == []


def test_get_by_subject_returns_matching_concepts(repository):
    membrane = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )
    nucleus = Concept(
        concept_id="nucleus",
        name="Nucleus",
        subject_id="biology",
        topic_id="cells",
    )

    repository.add(membrane)
    repository.add(nucleus)

    assert repository.get_by_subject("biology") == [membrane, nucleus]


def test_get_by_subject_returns_empty_list_for_unknown_subject(repository):
    assert repository.get_by_subject("unknown") == []


def test_add_concept_with_prerequisite(repository):
    membrane = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )
    osmosis = Concept(
        concept_id="osmosis",
        name="Osmosis",
        subject_id="biology",
        topic_id="cells",
        prerequisites=("cell_membrane",),
    )

    repository.add(membrane)
    repository.add(osmosis)

    assert repository.get("osmosis") == osmosis


def test_add_concept_with_multiple_prerequisites(repository):
    membrane = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )
    diffusion = Concept(
        concept_id="diffusion",
        name="Diffusion",
        subject_id="biology",
        topic_id="cells",
    )
    osmosis = Concept(
        concept_id="osmosis",
        name="Osmosis",
        subject_id="biology",
        topic_id="cells",
        prerequisites=("cell_membrane", "diffusion"),
    )

    repository.add(membrane)
    repository.add(diffusion)
    repository.add(osmosis)

    assert repository.get("osmosis") == osmosis


def test_get_concept_without_prerequisites(repository):
    concept = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )

    repository.add(concept)

    assert repository.get("cell_membrane").prerequisites == ()


def test_add_concept_with_unknown_subject_raises_error(repository):
    concept = Concept(
        concept_id="unknown_concept",
        name="Unknown Concept",
        subject_id="unknown",
        topic_id="cells",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(concept)


def test_add_concept_with_unknown_topic_raises_error(repository):
    concept = Concept(
        concept_id="unknown_concept",
        name="Unknown Concept",
        subject_id="biology",
        topic_id="unknown",
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(concept)


def test_add_concept_with_unknown_prerequisite_rolls_back(repository):
    concept = Concept(
        concept_id="osmosis",
        name="Osmosis",
        subject_id="biology",
        topic_id="cells",
        prerequisites=("unknown_concept",),
    )

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(concept)

    with pytest.raises(KeyError):
        repository.get("osmosis")


def test_add_duplicate_concept_raises_error(repository):
    concept = Concept(
        concept_id="cell_membrane",
        name="Cell Membrane",
        subject_id="biology",
        topic_id="cells",
    )

    repository.add(concept)

    with pytest.raises(sqlite3.IntegrityError):
        repository.add(concept)
