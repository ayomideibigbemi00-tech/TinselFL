"""Tests for school classes and class-aware recommendations."""

import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.class_levels import (
    CLASS_LEVELS,
    STRUGGLING_MIN_ATTEMPTS,
    class_rank,
    class_scope,
    infer_class_level,
    validate_class_level,
)
from tinsel_edu.concepts import Concept
from tinsel_edu.content import LESSON, WORKED_EXAMPLE, LearningContent
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.data import Interaction
from tinsel_edu.database import Database
from tinsel_edu.learning_service import (
    SOURCE_LEARNER_CHOICE,
    SOURCE_RECOMMENDATION,
    LearningService,
)
from tinsel_edu.questions import Question
from tinsel_edu.recommender import recommend_next_concept
from tinsel_edu.repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
    SubjectRepository,
)
from tinsel_edu.seed import Curriculum, seed_institution

# A tiny three-class chain: a1 -> a2 (JSS1) -> b1 -> b2 (JSS2) -> c1, c2 (SS1).
# c2 also needs c1, a prerequisite inside SS1 itself.
CHAIN = {
    "a1": ("jss1_maths", ()),
    "a2": ("jss1_maths", ("a1",)),
    "b1": ("jss2_maths", ("a2",)),
    "b2": ("jss2_maths", ("b1",)),
    "c1": ("ss1_maths", ("b2",)),
    "c2": ("ss1_maths", ("c1",)),
}
SUBJECT_LEVELS = {"jss1_maths": "jss1", "jss2_maths": "jss2", "ss1_maths": "ss1"}


def chain_concepts() -> list[Concept]:
    return [
        Concept(
            concept_id=concept_id,
            name=f"{concept_id} name",
            subject_id=subject_id,
            topic_id=f"{subject_id}_topic",
            prerequisites=prerequisites,
            position=index + 1,
        )
        for index, (concept_id, (subject_id, prerequisites)) in enumerate(CHAIN.items())
    ]


def chain_curriculum() -> Curriculum:
    concepts = tuple(chain_concepts())

    return Curriculum(
        fields=(AcademicField("mathematics", "Mathematics"),),
        subjects=tuple(
            Subject(subject_id, subject_id, "mathematics", class_level=level)
            for subject_id, level in SUBJECT_LEVELS.items()
        ),
        topics=tuple(
            Topic(f"{subject_id}_topic", "Topic", subject_id)
            for subject_id in SUBJECT_LEVELS
        ),
        concepts=concepts,
        content=tuple(
            item
            for concept in concepts
            for item in (
                LearningContent(
                    f"{concept.concept_id}_lesson",
                    concept.concept_id,
                    LESSON,
                    "Lesson",
                    "Teach.",
                ),
                LearningContent(
                    f"{concept.concept_id}_example",
                    concept.concept_id,
                    WORKED_EXAMPLE,
                    "Example",
                    "Show.",
                ),
            )
        ),
        questions=tuple(
            Question(
                question_id=f"{concept.concept_id}_q{number}",
                concept_id=concept.concept_id,
                prompt="2 + 2?",
                difficulty=0.3,
                question_type="short_answer",
                correct_answer="4",
            )
            for concept in concepts
            for number in range(1, 7)
        ),
    )


def rows(learner: str, concept_id: str, results: list[bool]) -> list[Interaction]:
    return [
        Interaction(
            learner_id=learner,
            school_id="class_test",
            concept_id=concept_id,
            question_id=f"{concept_id}_q{index}",
            difficulty=0.3,
            correct=correct,
            timestamp=index,
        )
        for index, correct in enumerate(results, start=1)
    ]


# Class levels


def test_class_levels_run_from_jss1_to_ss3() -> None:
    assert CLASS_LEVELS == ("jss1", "jss2", "jss3", "ss1", "ss2", "ss3")
    assert class_rank("jss1") < class_rank("jss3") < class_rank("ss1")


@pytest.mark.parametrize("value", ["", "sss1", "JSS1", "primary6"])
def test_unknown_class_levels_are_rejected(value: str) -> None:
    with pytest.raises(ValueError):
        validate_class_level(value)


def test_an_empty_class_is_allowed_only_when_asked() -> None:
    assert validate_class_level("", allow_empty=True) == ""


@pytest.mark.parametrize(
    ("subject_id", "expected"),
    [
        ("jss1_mathematics", "jss1"),
        ("jss3_english", "jss3"),
        ("sss2_mathematics", "ss2"),
        ("ss3_physics", "ss3"),
        ("arithmetic", ""),
        ("jss4_mathematics", ""),
        ("jss1mathematics", ""),
    ],
)
def test_infers_a_class_from_a_subject_id(subject_id: str, expected: str) -> None:
    assert infer_class_level(subject_id) == expected


def test_subjects_reject_unknown_classes() -> None:
    with pytest.raises(ValueError):
        Subject("maths", "Maths", "mathematics", class_level="sss1")


# Class scope


def test_scope_starts_at_the_class_and_presumes_earlier_classes() -> None:
    scope = class_scope("jss2", chain_concepts(), SUBJECT_LEVELS, {}, {})

    assert scope is not None
    assert scope.pool == ("b1", "b2")
    assert scope.presumed == {"a1", "a2"}
    assert scope.exposed == frozenset()


def test_scope_never_presumes_the_learners_own_or_later_classes() -> None:
    scope = class_scope("jss2", chain_concepts(), SUBJECT_LEVELS, {}, {})

    assert scope is not None
    assert not scope.presumed & {"b1", "b2", "c1", "c2"}


def test_scope_keeps_practised_foundations_of_the_class() -> None:
    # SS1's c1 builds directly on JSS2's b2.
    scope = class_scope("ss1", chain_concepts(), SUBJECT_LEVELS, {"b2": 0.3}, {"b2": 1})

    assert scope is not None
    assert scope.pool == ("b2", "c1", "c2")


def test_scope_follows_practised_foundations_down_the_chain() -> None:
    # c1 builds on b2, which builds on b1: practice on both counts.
    scope = class_scope(
        "ss1",
        chain_concepts(),
        SUBJECT_LEVELS,
        {"b2": 0.8, "b1": 0.3},
        {"b2": 1, "b1": 1},
    )

    assert scope is not None
    assert scope.pool == ("b1", "b2", "c1", "c2")


def test_other_earlier_practice_stays_out_of_the_class() -> None:
    # JSS1's a2 was tried (and missed), but SS1 does not build on it directly.
    scope = class_scope("ss1", chain_concepts(), SUBJECT_LEVELS, {"a2": 0.2}, {"a2": 1})

    assert scope is not None
    assert scope.pool == ("c1", "c2")


def test_struggling_outside_the_class_exposes_nothing() -> None:
    scope = class_scope(
        "ss1",
        chain_concepts(),
        SUBJECT_LEVELS,
        {"a2": 0.1},
        {"a2": STRUGGLING_MIN_ATTEMPTS},
    )

    assert scope is not None
    assert scope.pool == ("c1", "c2")
    assert scope.exposed == frozenset()


def test_a_weak_foundation_exposes_the_next_step_back() -> None:
    scope = class_scope(
        "ss1",
        chain_concepts(),
        SUBJECT_LEVELS,
        {"c1": 0.2, "b2": 0.2},
        {"c1": STRUGGLING_MIN_ATTEMPTS, "b2": STRUGGLING_MIN_ATTEMPTS},
    )

    assert scope is not None
    assert scope.exposed == {"b2", "b1"}
    assert "a2" in scope.presumed


def test_struggling_exposes_the_earlier_foundation() -> None:
    scope = class_scope(
        "ss1",
        chain_concepts(),
        SUBJECT_LEVELS,
        {"c1": 0.2},
        {"c1": STRUGGLING_MIN_ATTEMPTS},
    )

    assert scope is not None
    assert "b2" in scope.pool
    assert "b2" not in scope.presumed
    assert scope.exposed == {"b2"}
    # Only one step back: b2's own foundation is still presumed.
    assert "b1" in scope.presumed


def test_one_slip_is_not_struggling() -> None:
    scope = class_scope(
        "ss1",
        chain_concepts(),
        SUBJECT_LEVELS,
        {"c1": 0.2},
        {"c1": STRUGGLING_MIN_ATTEMPTS - 1},
    )

    assert scope is not None
    assert scope.exposed == frozenset()


def test_no_scope_when_the_class_has_no_concepts() -> None:
    assert class_scope("ss3", chain_concepts(), SUBJECT_LEVELS, {}, {}) is None


# Recommender with presumed prerequisites


def test_presumed_prerequisites_count_as_met_until_attempted() -> None:
    concepts = chain_concepts()

    result = recommend_next_concept(
        [],
        "ana",
        ["b1", "b2"],
        concept_records=concepts,
        presumed_mastered={"a1", "a2"},
    )

    assert result["recommended_concept"] == "b1"


def test_without_presumption_an_unattempted_prerequisite_still_blocks() -> None:
    from tinsel_edu.recommender import NoEligibleConceptError

    with pytest.raises(NoEligibleConceptError):
        recommend_next_concept(
            [], "ana", ["b1", "b2"], concept_records=chain_concepts()
        )


def test_an_attempted_presumed_prerequisite_uses_real_mastery() -> None:
    from tinsel_edu.recommender import NoEligibleConceptError

    with pytest.raises(NoEligibleConceptError):
        recommend_next_concept(
            rows("ana", "a2", [False, False]),
            "ana",
            ["b1", "b2"],
            concept_records=chain_concepts(),
            presumed_mastered={"a1", "a2"},
        )


def test_presumed_prerequisites_do_not_push_concepts_down_the_order() -> None:
    concepts = chain_concepts()
    # c1 has five prerequisites in total and c2 six, all but c1 presumed.
    result = recommend_next_concept(
        [],
        "ana",
        ["c1", "c2"],
        concept_records=concepts,
        presumed_mastered={"a1", "a2", "b1", "b2"},
    )

    assert result["recommended_concept"] == "c1"


# Learning service


@pytest.fixture
def learning(tmp_path) -> LearningService:
    database = Database("class_test", tmp_path)
    seed_institution(database, chain_curriculum())
    assessment = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="class_test",
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )
    return LearningService(
        assessment=assessment,
        concepts=ConceptRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )


def answer_wrong(learning: LearningService, concept_id: str, times: int) -> None:
    for number in range(1, times + 1):
        learning.assessment.submit_answer(
            question_id=f"{concept_id}_q{number}",
            response_id=f"{concept_id}_r{number}",
            learner_id="ana",
            submitted_answer="5",
            timestamp=number,
        )


def test_subjects_store_their_class(learning: LearningService) -> None:
    subjects = SubjectRepository(learning.concepts.database).get_all()

    assert {item.subject_id: item.class_level for item in subjects} == SUBJECT_LEVELS


def test_a_new_learner_starts_at_their_class(learning: LearningService) -> None:
    assert learning.recommend("ana", "ss1")["recommended_concept"] == "c1"
    assert learning.recommend("ana", "jss2")["recommended_concept"] == "b1"


def test_without_a_class_the_recommendation_is_unchanged(
    learning: LearningService,
) -> None:
    assert learning.recommend("ana")["recommended_concept"] == "a1"


def test_next_activity_starts_at_the_class(learning: LearningService) -> None:
    activity = learning.next_activity("ana", "lessons_first", class_level="ss1")

    assert activity["concept_id"] == "c1"
    assert activity["source"] == SOURCE_RECOMMENDATION


def test_struggling_sends_the_learner_back_one_step(
    learning: LearningService,
) -> None:
    answer_wrong(learning, "c1", STRUGGLING_MIN_ATTEMPTS)

    recommendation = learning.recommend("ana", "ss1")

    assert recommendation["recommended_concept"] == "b2"
    assert "earlier class" in str(recommendation["reason"])


def test_missing_an_earlier_class_concept_does_not_take_over_the_class(
    learning: LearningService,
) -> None:
    # Struggling on a JSS1 concept that SS1 does not build on directly.
    answer_wrong(learning, "a2", STRUGGLING_MIN_ATTEMPTS)

    recommendation = learning.recommend("ana", "ss1")
    assert recommendation["recommended_concept"] == "c1"
    # Practice outside SS1 is not mentioned as SS1 practice.
    assert "practised" not in str(recommendation["reason"])
    # JSS2 builds on a2, so there the gap is real: the learner goes back to
    # a2's own foundation, a1.
    assert learning.recommend("ana", "jss2")["recommended_concept"] == "a1"


def test_warnings_leave_out_presumed_prerequisites(learning: LearningService) -> None:
    activity = learning.next_activity(
        "ana", "lessons_first", concept_id="c1", class_level="ss1"
    )

    assert activity["source"] == SOURCE_LEARNER_CHOICE
    assert activity["prerequisite_warning"] == []

    # c2's prerequisite c1 is in the learner's own class, so it is still flagged.
    activity = learning.next_activity(
        "ana", "lessons_first", concept_id="c2", class_level="ss1"
    )
    assert [item["prerequisite_id"] for item in activity["prerequisite_warning"]] == [
        "c1"
    ]


def test_without_a_class_warnings_include_every_unmet_prerequisite(
    learning: LearningService,
) -> None:
    activity = learning.next_activity("ana", "lessons_first", concept_id="c1")

    assert [item["prerequisite_id"] for item in activity["prerequisite_warning"]] == [
        "b2"
    ]


def test_an_exhausted_class_widens_to_the_whole_curriculum(
    learning: LearningService,
) -> None:
    for concept_id in ("c1", "c2"):
        for number in range(1, 7):
            learning.assessment.submit_answer(
                question_id=f"{concept_id}_q{number}",
                response_id=f"{concept_id}_r{number}",
                learner_id="ana",
                submitted_answer="4",
                timestamp=number,
            )

    recommendation = learning.recommend("ana", "ss1")

    assert recommendation["recommended_concept"] not in {"c1", "c2"}


# Older databases


def test_older_databases_get_subject_classes_from_their_ids(tmp_path) -> None:
    path = tmp_path / "old_school.db"

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE academic_fields (
                field_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE subjects (
                subject_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                field_id TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO academic_fields VALUES ('mathematics', 'Mathematics', '');
            INSERT INTO subjects VALUES
                ('jss2_mathematics', 'JSS2 Mathematics', 'mathematics', ''),
                ('sss3_mathematics', 'SS3 Mathematics', 'mathematics', ''),
                ('arithmetic', 'Arithmetic', 'mathematics', '');
            """
        )

    database = Database("old_school", tmp_path)
    database.initialize()

    subjects = SubjectRepository(database).get_all()

    assert {item.subject_id: item.class_level for item in subjects} == {
        "jss2_mathematics": "jss2",
        "sss3_mathematics": "ss3",
        "arithmetic": "",
    }


# Choosing a subject (an academic field across every class)


@pytest.fixture
def two_subjects(tmp_path) -> LearningService:
    base = chain_curriculum()
    english = Concept(
        concept_id="e1",
        name="e1 name",
        subject_id="ss1_english",
        topic_id="ss1_english_topic",
        position=99,
    )
    curriculum = Curriculum(
        fields=(*base.fields, AcademicField("english", "English")),
        subjects=(
            *base.subjects,
            Subject("ss1_english", "SS1 English", "english", class_level="ss1"),
        ),
        topics=(*base.topics, Topic("ss1_english_topic", "Topic", "ss1_english")),
        concepts=(english, *base.concepts),
        content=(
            *base.content,
            LearningContent("e1_lesson", "e1", LESSON, "Lesson", "Teach."),
            LearningContent("e1_example", "e1", WORKED_EXAMPLE, "Example", "Show."),
        ),
        questions=(
            *base.questions,
            Question("e1_q1", "e1", "Spell cat", 0.3, "short_answer", (), "cat"),
        ),
    )
    database = Database("subject_test", tmp_path)
    seed_institution(database, curriculum)
    assessment = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="subject_test",
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )
    return LearningService(
        assessment=assessment,
        concepts=ConceptRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )


def test_a_chosen_subject_limits_recommendations(two_subjects) -> None:
    assert (
        two_subjects.recommend("ana", "ss1", "english")["recommended_concept"] == "e1"
    )
    assert (
        two_subjects.recommend("ana", "ss1", "mathematics")["recommended_concept"]
        == "c1"
    )


def test_a_chosen_subject_works_without_a_class(two_subjects) -> None:
    assert two_subjects.recommend("ana", "", "english")["recommended_concept"] == "e1"


def test_next_activity_follows_the_chosen_subject(two_subjects) -> None:
    activity = two_subjects.next_activity(
        "ana", "lessons_first", class_level="ss1", field_id="english"
    )

    assert activity["concept_id"] == "e1"


def test_a_subject_with_nothing_in_the_class_widens_to_other_classes(
    two_subjects,
) -> None:
    # English has no JSS2 concepts, so the learner is offered English anyway.
    assert (
        two_subjects.recommend("ana", "jss2", "english")["recommended_concept"] == "e1"
    )


def test_an_unknown_subject_is_reported(two_subjects) -> None:
    with pytest.raises(KeyError):
        two_subjects.recommend("ana", "ss1", "history")
