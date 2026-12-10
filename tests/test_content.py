"""Tests for the teaching-content data structure."""

import pytest

from tinsel_edu.content import LESSON, WORKED_EXAMPLE, LearningContent


def make_content(**overrides):
    values = {
        "content_id": "long_division_lesson",
        "concept_id": "long_division",
        "kind": LESSON,
        "title": "Long division",
        "body": "Divide, multiply, subtract, bring down.",
        "position": 0,
    }
    values.update(overrides)
    return LearningContent(**values)


def test_valid_lesson_and_worked_example():
    assert make_content().kind == LESSON
    assert make_content(kind=WORKED_EXAMPLE, position=2).position == 2


@pytest.mark.parametrize("field_name", ["content_id", "concept_id", "title", "body"])
def test_blank_text_fields_are_rejected(field_name):
    with pytest.raises(ValueError, match=field_name):
        make_content(**{field_name: "   "})


@pytest.mark.parametrize("field_name", ["content_id", "concept_id", "title", "body"])
def test_non_string_text_fields_are_rejected(field_name):
    with pytest.raises(TypeError, match=field_name):
        make_content(**{field_name: 7})


def test_unknown_kind_is_rejected():
    with pytest.raises(ValueError, match="kind"):
        make_content(kind="video")


@pytest.mark.parametrize("position", [1.0, "1", True])
def test_position_must_be_an_integer(position):
    with pytest.raises(TypeError, match="position"):
        make_content(position=position)


def test_negative_position_is_rejected():
    with pytest.raises(ValueError, match="position"):
        make_content(position=-1)


def test_regular_body_must_be_text():
    import pytest

    from tinsel_edu.content import LESSON, LearningContent

    with pytest.raises(TypeError, match="regular_body"):
        LearningContent("c", "a", LESSON, "T", "B", 0, regular_body=None)
