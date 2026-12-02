import pytest

from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.curriculum_catalogue import CurriculumCatalogue


@pytest.fixture
def catalogue():
    result = CurriculumCatalogue()

    result.add_field(AcademicField("science", "Science"))

    result.add_subject(Subject("mathematics", "Mathematics", "science"))

    return result


def test_field_can_be_added_and_retrieved(catalogue):
    assert catalogue.get_field("science").name == "Science"


def test_duplicate_field_is_rejected(catalogue):
    with pytest.raises(ValueError, match="already exists"):
        catalogue.add_field(AcademicField("science", "Science"))


def test_subject_can_be_added_and_retrieved(catalogue):
    assert catalogue.get_subject("mathematics").name == "Mathematics"


def test_subject_with_unknown_field_is_rejected():
    catalogue = CurriculumCatalogue()

    subject = Subject("mathematics", "Mathematics", "unknown")

    with pytest.raises(ValueError, match="Unknown academic field"):
        catalogue.add_subject(subject)


def test_subjects_can_be_filtered_by_field(catalogue):
    catalogue.add_subject(Subject("physics", "Physics", "science"))

    subjects = catalogue.get_subjects_by_field("science")

    assert len(subjects) == 2


def test_topic_can_be_added_and_retrieved(catalogue):
    topic = Topic("geometry", "Geometry", "mathematics")

    catalogue.add_topic(topic)

    assert catalogue.get_topic("geometry") == topic


def test_topic_with_unknown_subject_is_rejected(catalogue):
    topic = Topic("geometry", "Geometry", "unknown")

    with pytest.raises(ValueError, match="Unknown subject"):
        catalogue.add_topic(topic)


def test_subtopic_can_be_added(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    trigonometry = Topic(
        "trigonometry",
        "Trigonometry",
        "mathematics",
        parent_topic_id="geometry",
    )

    catalogue.add_topic(trigonometry)

    assert catalogue.get_topic("trigonometry") == trigonometry


def test_subtopic_with_unknown_parent_is_rejected(catalogue):
    topic = Topic(
        "trigonometry",
        "Trigonometry",
        "mathematics",
        parent_topic_id="unknown",
    )

    with pytest.raises(ValueError, match="Unknown parent topic"):
        catalogue.add_topic(topic)


def test_subtopic_cannot_have_parent_from_another_subject(catalogue):
    catalogue.add_subject(Subject("physics", "Physics", "science"))

    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    topic = Topic(
        "mechanics",
        "Mechanics",
        "physics",
        parent_topic_id="geometry",
    )

    with pytest.raises(ValueError, match="same subject"):
        catalogue.add_topic(topic)


def test_get_subtopics_returns_direct_children(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    catalogue.add_topic(
        Topic(
            "trigonometry",
            "Trigonometry",
            "mathematics",
            parent_topic_id="geometry",
        )
    )

    children = catalogue.get_subtopics("geometry")

    assert len(children) == 1
    assert children[0].topic_id == "trigonometry"


def test_topics_can_be_filtered_by_subject(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    topics = catalogue.get_topics_by_subject("mathematics")

    assert len(topics) == 1
    assert topics[0].name == "Geometry"


def test_get_topic_tree_returns_all_descendants(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    catalogue.add_topic(
        Topic(
            "trigonometry",
            "Trigonometry",
            "mathematics",
            parent_topic_id="geometry",
        )
    )

    catalogue.add_topic(
        Topic(
            "trig_ratios",
            "Trigonometric Ratios",
            "mathematics",
            parent_topic_id="trigonometry",
        )
    )

    catalogue.add_topic(
        Topic(
            "sine",
            "Sine",
            "mathematics",
            parent_topic_id="trig_ratios",
        )
    )

    result = catalogue.get_topic_tree("geometry")

    result_ids = [topic.topic_id for topic in result]

    assert result_ids == [
        "geometry",
        "trigonometry",
        "trig_ratios",
        "sine",
    ]


def test_get_topic_tree_rejects_unknown_topic(catalogue):
    with pytest.raises(KeyError, match="Unknown topic"):
        catalogue.get_topic_tree("unknown")


def test_get_topic_tree_returns_only_requested_branch(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    catalogue.add_topic(Topic("algebra", "Algebra", "mathematics"))

    catalogue.add_topic(
        Topic(
            "trigonometry",
            "Trigonometry",
            "mathematics",
            parent_topic_id="geometry",
        )
    )

    result = catalogue.get_topic_tree("geometry")

    result_ids = [topic.topic_id for topic in result]

    assert result_ids == ["geometry", "trigonometry"]


def test_validate_curriculum_accepts_valid_structure(catalogue):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    catalogue.add_topic(
        Topic(
            "trigonometry",
            "Trigonometry",
            "mathematics",
            parent_topic_id="geometry",
        )
    )

    catalogue.validate_curriculum()


def test_validate_curriculum_accepts_multiple_independent_branches(
    catalogue,
):
    catalogue.add_topic(Topic("geometry", "Geometry", "mathematics"))

    catalogue.add_topic(Topic("algebra", "Algebra", "mathematics"))

    catalogue.validate_curriculum()


def test_validate_curriculum_accepts_empty_catalogue():
    catalogue = CurriculumCatalogue()

    catalogue.validate_curriculum()
