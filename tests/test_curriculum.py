import pytest

from tinsel_edu.curriculum import AcademicField, Subject, Topic


def test_valid_academic_field_can_be_created():
    field = AcademicField(
        field_id="science",
        name="Science",
        description="Scientific disciplines",
    )

    assert field.name == "Science"


@pytest.mark.parametrize("field_id", ["", " "])
def test_empty_field_id_is_rejected(field_id):
    with pytest.raises(ValueError, match="field_id"):
        AcademicField(field_id=field_id, name="Science")


def test_valid_subject_can_be_created():
    subject = Subject(
        subject_id="mathematics",
        name="Mathematics",
        field_id="science",
    )

    assert subject.name == "Mathematics"
    assert subject.field_id == "science"


def test_empty_subject_field_id_is_rejected():
    with pytest.raises(ValueError, match="field_id"):
        Subject(
            subject_id="mathematics",
            name="Mathematics",
            field_id=" ",
        )


def test_valid_topic_can_be_created():
    topic = Topic(
        topic_id="geometry",
        name="Geometry",
        subject_id="mathematics",
    )

    assert topic.name == "Geometry"
    assert topic.parent_topic_id is None


def test_subtopic_can_reference_parent_topic():
    subtopic = Topic(
        topic_id="trigonometry",
        name="Trigonometry",
        subject_id="mathematics",
        parent_topic_id="geometry",
    )

    assert subtopic.parent_topic_id == "geometry"


def test_topic_cannot_be_its_own_parent():
    with pytest.raises(ValueError, match="own parent"):
        Topic(
            topic_id="geometry",
            name="Geometry",
            subject_id="mathematics",
            parent_topic_id="geometry",
        )


def test_empty_topic_id_is_rejected():
    with pytest.raises(ValueError, match="topic_id"):
        Topic(
            topic_id=" ",
            name="Geometry",
            subject_id="mathematics",
        )
