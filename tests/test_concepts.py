import pytest

from tinsel_edu.concepts import Concept


def make_concept(**overrides):
    values = {
        "concept_id": "quadratic_equations",
        "name": "Quadratic Equations",
        "subject_id": "mathematics",
        "topic_id": "algebra",
        "description": "Solving equations of degree two",
        "prerequisites": ("linear_equations",),
    }
    values.update(overrides)
    return Concept(**values)


def test_valid_concept_can_be_created():
    concept = make_concept()

    assert concept.name == "Quadratic Equations"
    assert concept.prerequisites == ("linear_equations",)


@pytest.mark.parametrize(
    "field",
    ["concept_id", "name", "subject_id", "topic_id"],
)
def test_empty_required_fields_are_rejected(field):
    with pytest.raises(ValueError, match="cannot be empty"):
        make_concept(**{field: " "})


def test_concept_cannot_depend_on_itself():
    with pytest.raises(ValueError, match="depend on itself"):
        make_concept(prerequisites=("quadratic_equations",))


def test_duplicate_prerequisites_are_rejected():
    with pytest.raises(ValueError, match="must be unique"):
        make_concept(prerequisites=("linear_equations", "linear_equations"))


def test_concept_can_have_no_prerequisites():
    concept = make_concept(prerequisites=())

    assert concept.prerequisites == ()


@pytest.mark.parametrize("prerequisite_id", ["", " ", "\t"])
def test_empty_prerequisite_ids_are_rejected(prerequisite_id):
    with pytest.raises(ValueError, match="Prerequisite IDs cannot be empty"):
        make_concept(prerequisites=(prerequisite_id,))
