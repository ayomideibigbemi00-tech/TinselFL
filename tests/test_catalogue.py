import pytest

from tinsel_edu.catalogue import ConceptCatalogue
from tinsel_edu.concepts import Concept


def make_concept(concept_id="fractions", name="Fractions"):
    return Concept(
        concept_id=concept_id,
        name=name,
        subject_id="mathematics",
        topic_id="number",
    )


def test_concept_can_be_added_and_retrieved():
    catalogue = ConceptCatalogue()
    concept = make_concept()

    catalogue.add(concept)

    assert catalogue.get("fractions") == concept


def test_duplicate_concepts_are_rejected():
    catalogue = ConceptCatalogue()
    concept = make_concept()

    catalogue.add(concept)

    with pytest.raises(ValueError, match="already exists"):
        catalogue.add(concept)


def test_unknown_concept_raises_error():
    catalogue = ConceptCatalogue()

    with pytest.raises(KeyError, match="Unknown concept"):
        catalogue.get("unknown")


def test_get_all_returns_registered_concepts():
    catalogue = ConceptCatalogue()
    fractions = make_concept()
    algebra = make_concept("algebra", "Algebra")

    catalogue.add(fractions)
    catalogue.add(algebra)

    assert len(catalogue.get_all()) == 2
    assert fractions in catalogue.get_all()
    assert algebra in catalogue.get_all()


def test_catalogue_length():
    catalogue = ConceptCatalogue()

    assert len(catalogue) == 0

    catalogue.add(make_concept())

    assert len(catalogue) == 1


def test_valid_prerequisites_are_accepted():
    catalogue = ConceptCatalogue()

    algebra = make_concept("algebra", "Algebra")
    geometry = make_concept("geometry", "Geometry")

    catalogue.add(algebra)
    catalogue.add(geometry)

    catalogue.validate_prerequisites()


def test_missing_prerequisite_is_rejected():
    catalogue = ConceptCatalogue()

    algebra = Concept(
        concept_id="algebra",
        name="Algebra",
        subject_id="mathematics",
        topic_id="number",
        prerequisites=("geometry",),
    )

    catalogue.add(algebra)

    with pytest.raises(ValueError, match="Unknown prerequisite"):
        catalogue.validate_prerequisites()


def test_circular_prerequisites_are_rejected():
    catalogue = ConceptCatalogue()

    algebra = Concept(
        concept_id="algebra",
        name="Algebra",
        subject_id="mathematics",
        topic_id="number",
        prerequisites=("geometry",),
    )

    geometry = Concept(
        concept_id="geometry",
        name="Geometry",
        subject_id="mathematics",
        topic_id="shape",
        prerequisites=("algebra",),
    )

    catalogue.add(algebra)
    catalogue.add(geometry)

    with pytest.raises(ValueError, match="Circular prerequisite"):
        catalogue.validate_prerequisites()
