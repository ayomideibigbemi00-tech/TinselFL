"""Tests for learner concept recommendations."""

import pytest

from tinsel_edu import recommender
from tinsel_edu.concepts import Concept
from tinsel_edu.data import Interaction
from tinsel_edu.mastery import estimate_mastery
from tinsel_edu.recommender import (
    LOW_MASTERY_THRESHOLD,
    NO_AVAILABLE_QUESTIONS,
    PREREQUISITE_MASTERY_THRESHOLD,
    PREREQUISITES_NOT_MET,
    STRONG_MASTERY_THRESHOLD,
    NoEligibleConceptError,
    UnmetPrerequisite,
    _count_prerequisites,
    recommend_next_concept,
)


def make_interaction(
    concept,
    correct,
    difficulty=0.5,
    timestamp=1761000000,
    learner_id="student_001",
):
    return Interaction(
        learner_id=learner_id,
        school_id="school_001",
        concept_id=concept,
        question_id=f"question_{concept}_{timestamp}",
        difficulty=difficulty,
        correct=correct,
        timestamp=timestamp,
    )


def test_recommends_concept_with_lowest_mastery():
    interactions = [
        make_interaction("fractions", True),
        make_interaction("fractions", True),
        make_interaction("algebra", False),
        make_interaction("algebra", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
    )

    assert result["recommended_concept"] == "algebra"
    assert result["attempts"] == 2


def test_recommends_unattempted_concept_when_existing_mastery_is_high():
    interactions = [
        make_interaction("fractions", True),
        make_interaction("fractions", True),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "geometry"],
    )

    assert result["recommended_concept"] == "geometry"
    assert result["attempts"] == 0


def test_prioritises_weak_attempted_concept_over_unattempted_concept():
    interactions = [
        make_interaction("fractions", False),
        make_interaction("fractions", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "geometry"],
    )

    assert result["recommended_concept"] == "fractions"
    assert result["attempts"] == 2


def test_recommends_lower_mastery_when_multiple_concepts_are_attempted():
    interactions = [
        make_interaction("fractions", True),
        make_interaction("fractions", True),
        make_interaction("algebra", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
    )

    assert result["recommended_concept"] == "algebra"


def test_uses_attempt_count_to_break_mastery_ties():
    interactions = [
        make_interaction("algebra", False),
        make_interaction("fractions", True),
        make_interaction("fractions", False),
        make_interaction("fractions", False),
        make_interaction("fractions", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
    )

    assert result["recommended_concept"] == "algebra"
    assert result["attempts"] == 1


def test_recommendation_includes_difficulty():
    interactions = [
        make_interaction("fractions", False),
        make_interaction("fractions", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions"],
    )

    assert result["recommended_difficulty"] == 0.3


def test_unattempted_concept_starts_at_beginner_difficulty():
    result = recommend_next_concept(
        [],
        "student_001",
        ["fractions"],
    )

    assert result["recommended_difficulty"] == 0.3
    assert result["attempts"] == 0


def test_rejects_empty_learner_id():
    with pytest.raises(ValueError):
        recommend_next_concept([], " ", ["fractions"])


def test_rejects_empty_concept_list():
    with pytest.raises(ValueError):
        recommend_next_concept([], "student_001", [])


def test_recommendation_is_deterministic():
    interactions = [
        make_interaction("fractions", False),
        make_interaction("algebra", False),
    ]

    first = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
    )

    second = recommend_next_concept(
        interactions,
        "student_001",
        ["algebra", "fractions"],
    )

    assert first == second


def test_excludes_concepts_without_available_questions():
    interactions = [
        make_interaction("fractions", False),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "geometry"],
        available_concepts=["geometry"],
    )

    assert result["recommended_concept"] == "geometry"


def test_rejects_when_no_concepts_have_available_questions():
    with pytest.raises(
        ValueError,
        match="No concepts have available questions",
    ):
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", "geometry"],
            available_concepts=[],
        )


def test_preserves_existing_behaviour_without_availability_filter():
    result = recommend_next_concept(
        [],
        "student_001",
        ["fractions", "geometry"],
    )

    assert result["recommended_concept"] == "fractions"


def test_prerequisite_concepts_must_meet_mastery_threshold():
    concepts = [
        Concept("fractions", "Fractions", "math", "numbers"),
        Concept(
            "algebra",
            "Basic algebra",
            "math",
            "algebra_topic",
            prerequisites=("fractions",),
        ),
        Concept(
            "equations",
            "Linear equations",
            "math",
            "equations_topic",
            prerequisites=("algebra",),
        ),
    ]
    interactions = [
        make_interaction("fractions", True, timestamp=1),
        make_interaction("fractions", True, timestamp=2),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra", "equations"],
        available_concepts=["algebra", "equations"],
        concept_records=concepts,
    )

    assert result["recommended_concept"] == "algebra"
    assert result["concept_name"] == "Basic algebra"
    assert result["prerequisites"] == ("fractions",)


def test_blocks_concept_when_prerequisite_mastery_is_below_threshold():
    concepts = [
        Concept("fractions", "Fractions", "math", "numbers"),
        Concept(
            "algebra",
            "Basic algebra",
            "math",
            "algebra_topic",
            prerequisites=("fractions",),
        ),
    ]

    with pytest.raises(
        ValueError,
        match="No available concepts meet their prerequisite requirements",
    ):
        recommend_next_concept(
            [make_interaction("fractions", True)],
            "student_001",
            ["algebra"],
            available_concepts=["algebra"],
            concept_records=concepts,
        )


def test_concept_without_prerequisites_remains_eligible():
    concept = Concept("fractions", "Fractions", "math", "numbers")
    result = recommend_next_concept(
        [],
        "student_001",
        ["fractions"],
        available_concepts=["fractions"],
        concept_records=[concept],
    )

    assert result["recommended_concept"] == "fractions"


def make_concept(concept_id, *prerequisites):
    return Concept(
        concept_id,
        concept_id.title(),
        "math",
        "topic",
        prerequisites=tuple(prerequisites),
    )


def mastered(concept, first_timestamp=1):
    """Three correct answers at medium difficulty (mastery 0.80)."""

    return [
        make_interaction(concept, True, timestamp=first_timestamp + offset)
        for offset in range(3)
    ]


# --- Named thresholds -------------------------------------------------------


def test_threshold_values_are_unchanged():
    assert PREREQUISITE_MASTERY_THRESHOLD == 0.70
    assert STRONG_MASTERY_THRESHOLD == 0.70
    assert LOW_MASTERY_THRESHOLD == 0.40


def test_changing_prerequisite_policy_does_not_change_strong_mastery(
    monkeypatch,
):
    monkeypatch.setattr(recommender, "PREREQUISITE_MASTERY_THRESHOLD", 0.95)
    interactions = [
        make_interaction("fractions", True, timestamp=1),
        make_interaction("fractions", True, timestamp=2),
    ]

    # Mastery is 0.75, which is still "strong".
    explored = recommend_next_concept(
        interactions, "student_001", ["fractions", "geometry"]
    )
    practised = recommend_next_concept(interactions, "student_001", ["fractions"])

    assert explored["recommended_concept"] == "geometry"
    assert practised["recommended_difficulty"] == 0.70


def test_changing_strong_mastery_does_not_change_prerequisite_policy(
    monkeypatch,
):
    monkeypatch.setattr(recommender, "STRONG_MASTERY_THRESHOLD", 0.95)
    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]
    interactions = [
        make_interaction("fractions", True, timestamp=1),
        make_interaction("fractions", True, timestamp=2),
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
        available_concepts=["algebra"],
        concept_records=concepts,
    )

    # Mastery 0.75 meets the unchanged prerequisite threshold.
    assert result["recommended_concept"] == "algebra"


@pytest.mark.parametrize(
    ("answers", "expected_difficulty"),
    [
        ([False, False, False], 0.30),
        ([True], 0.50),
        ([True, True, True], 0.70),
    ],
)
def test_recommended_difficulty_follows_mastery_band(
    answers,
    expected_difficulty,
):
    interactions = [
        make_interaction("fractions", correct, timestamp=index + 1)
        for index, correct in enumerate(answers)
    ]

    result = recommend_next_concept(interactions, "student_001", ["fractions"])

    assert result["recommended_difficulty"] == expected_difficulty


# --- Explanations -----------------------------------------------------------


def test_reason_for_low_mastery():
    interactions = [
        make_interaction("fractions", False, timestamp=index) for index in range(1, 4)
    ]

    result = recommend_next_concept(interactions, "student_001", ["fractions"])

    assert "low estimated mastery" in result["reason"]


def test_reason_for_middling_mastery():
    result = recommend_next_concept(
        [make_interaction("fractions", True)],
        "student_001",
        ["fractions"],
    )

    assert "lowest estimated mastery" in result["reason"]


def test_reason_when_every_available_concept_is_strong():
    result = recommend_next_concept(
        mastered("fractions"),
        "student_001",
        ["fractions"],
    )

    assert result["reason"].startswith("All available concepts show strong mastery")
    assert "lowest estimated mastery" not in result["reason"]


def test_reason_names_the_weaker_concept_that_builds_on_the_recommended_one():
    records = [
        Concept("factors", "Prime factors", "maths", "numbers"),
        Concept(
            "hcf",
            "Highest common factor",
            "maths",
            "numbers",
            prerequisites=("factors",),
        ),
    ]
    interactions = [
        make_interaction("factors", True, timestamp=1),
        make_interaction("hcf", False, timestamp=2),
        make_interaction("hcf", False, timestamp=3),
    ]

    result = recommend_next_concept(
        interactions, "student_001", ["factors", "hcf"], concept_records=records
    )

    assert result["recommended_concept"] == "factors"
    assert result["reason"] == (
        "Highest common factor builds on this concept. "
        "Work on this one first, then go back to it."
    )


def test_reason_names_the_waiting_concept_when_its_prerequisite_is_new():
    records = [
        Concept("factors", "Prime factors", "maths", "numbers"),
        Concept(
            "hcf",
            "Highest common factor",
            "maths",
            "numbers",
            prerequisites=("factors",),
        ),
    ]

    result = recommend_next_concept(
        [make_interaction("hcf", False)],
        "student_001",
        ["factors", "hcf"],
        concept_records=records,
    )

    assert result["recommended_concept"] == "factors"
    assert result["reason"].startswith("Highest common factor builds on this concept")


def test_reason_does_not_claim_the_lowest_mastery_when_a_weaker_one_is_unavailable():
    result = recommend_next_concept(
        [
            make_interaction("fractions", True, timestamp=1),
            make_interaction("algebra", False, timestamp=2),
        ],
        "student_001",
        ["fractions", "algebra"],
        available_concepts=["fractions"],
    )

    assert result["recommended_concept"] == "fractions"
    assert result["reason"] == (
        "This concept has the lowest estimated mastery "
        "among the concepts you can continue now."
    )


def test_reason_for_a_new_concept_does_not_hide_a_weak_unavailable_one():
    result = recommend_next_concept(
        [*mastered("fractions"), make_interaction("algebra", False)],
        "student_001",
        ["fractions", "algebra", "sets"],
        available_concepts=["fractions", "sets"],
    )

    assert result["recommended_concept"] == "sets"
    assert result["reason"].startswith("The concepts you can continue now")


# --- Unknown concept records ------------------------------------------------


def test_unknown_concept_records_are_rejected():
    with pytest.raises(KeyError, match="geometry"):
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", "geometry"],
            concept_records=[make_concept("fractions")],
        )


# --- Attempt counts and learner isolation -----------------------------------


def test_attempt_count_ignores_other_learners():
    interactions = [
        make_interaction("fractions", True, timestamp=1),
        make_interaction("fractions", True, timestamp=2, learner_id="student_002"),
        make_interaction("fractions", True, timestamp=3, learner_id="student_002"),
    ]

    result = recommend_next_concept(interactions, "student_001", ["fractions"])

    assert result["attempts"] == 1


def test_other_learners_mastery_does_not_unlock_a_concept():
    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]
    other_learner = [
        make_interaction("fractions", True, timestamp=index, learner_id="student_002")
        for index in range(1, 4)
    ]

    with pytest.raises(NoEligibleConceptError):
        recommend_next_concept(
            other_learner,
            "student_001",
            ["algebra"],
            available_concepts=["algebra"],
            concept_records=concepts,
        )


def test_prerequisite_with_a_single_answered_question_can_unlock_dependent():
    """There is deliberately no minimum-attempts rule.

    A school with one question for a prerequisite must not be left with a
    curriculum dead end. One answer unlocks the dependent concept exactly when
    the mastery estimate reaches the prerequisite threshold.
    """

    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]
    interactions = [make_interaction("fractions", True, difficulty=0.9)]

    # Precondition, taken from the real mastery model rather than assumed.
    mastery = estimate_mastery(interactions)[("student_001", "fractions")]
    assert mastery >= PREREQUISITE_MASTERY_THRESHOLD

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "algebra"],
        available_concepts=["algebra"],
        concept_records=concepts,
    )

    assert result["recommended_concept"] == "algebra"


def test_single_answer_below_the_mastery_threshold_does_not_unlock_dependent():
    """The mastery estimate decides, not the number of attempts."""

    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]
    interactions = [make_interaction("fractions", True, difficulty=0.5)]

    mastery = estimate_mastery(interactions)[("student_001", "fractions")]
    assert mastery < PREREQUISITE_MASTERY_THRESHOLD

    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            interactions,
            "student_001",
            ["fractions", "algebra"],
            available_concepts=["algebra"],
            concept_records=concepts,
        )

    assert caught.value.reason == PREREQUISITES_NOT_MET


# --- Ordering of unattempted concepts ---------------------------------------


def test_concepts_with_fewer_prerequisites_are_offered_first():
    concepts = [
        make_concept("arithmetic"),
        make_concept("fractions", "arithmetic"),
        make_concept("algebra", "arithmetic", "fractions"),
        make_concept("geometry"),
    ]
    interactions = mastered("arithmetic") + mastered("fractions", 10)

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["arithmetic", "fractions", "algebra", "geometry"],
        concept_records=concepts,
    )

    # Alphabetical order would offer "algebra" (two prerequisites) first.
    assert result["recommended_concept"] == "geometry"


def test_indirect_prerequisites_count_towards_ordering():
    concepts = [
        make_concept("basics"),
        make_concept("intermediate", "basics"),
        make_concept("advanced", "intermediate"),
        make_concept("side", "basics"),
    ]
    interactions = mastered("basics") + mastered("intermediate", 10)

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["basics", "intermediate", "advanced", "side"],
        concept_records=concepts,
    )

    # "advanced" and "side" each list one direct prerequisite, but "advanced"
    # sits one level deeper and must come later.
    assert result["recommended_concept"] == "side"


def test_equal_prerequisite_counts_fall_back_to_concept_id():
    concepts = [
        make_concept("delta"),
        make_concept("charlie"),
        make_concept("bravo"),
    ]

    result = recommend_next_concept(
        [],
        "student_001",
        ["delta", "charlie", "bravo"],
        concept_records=concepts,
    )

    assert result["recommended_concept"] == "bravo"


def test_ordering_is_independent_of_input_order():
    concepts = [
        make_concept("arithmetic"),
        make_concept("algebra", "arithmetic"),
        make_concept("geometry"),
    ]
    interactions = mastered("arithmetic")

    first = recommend_next_concept(
        interactions,
        "student_001",
        ["arithmetic", "algebra", "geometry"],
        concept_records=concepts,
    )
    second = recommend_next_concept(
        interactions,
        "student_001",
        ["geometry", "algebra", "arithmetic"],
        concept_records=list(reversed(concepts)),
    )

    assert first == second
    assert first["recommended_concept"] == "geometry"


def test_id_only_calls_keep_alphabetical_order_without_attempts():
    result = recommend_next_concept(
        [],
        "student_001",
        ["zeta", "alpha", "mid"],
    )

    assert result["recommended_concept"] == "alpha"


def test_id_only_calls_keep_alphabetical_order_when_exploring():
    result = recommend_next_concept(
        mastered("zeta"),
        "student_001",
        ["zeta", "beta", "alpha"],
    )

    assert result["recommended_concept"] == "alpha"


def test_count_prerequisites_includes_indirect_prerequisites():
    records = {
        concept.concept_id: concept
        for concept in [
            make_concept("a"),
            make_concept("b", "a"),
            make_concept("c", "b"),
            make_concept("d", "a", "b"),
        ]
    }

    counts = _count_prerequisites(records, ["a", "b", "c", "d"])

    assert counts == {"a": 0, "b": 1, "c": 2, "d": 2}


def test_count_prerequisites_always_ranks_dependents_after_prerequisites():
    records = {
        concept.concept_id: concept
        for concept in [
            make_concept("a"),
            make_concept("b", "a"),
            make_concept("c", "b"),
        ]
    }

    counts = _count_prerequisites(records, ["a", "b", "c"])

    assert counts["a"] < counts["b"] < counts["c"]


def test_count_prerequisites_terminates_on_circular_records():
    records = {
        concept.concept_id: concept
        for concept in [make_concept("x", "y"), make_concept("y", "x")]
    }

    assert _count_prerequisites(records, ["x", "y"]) == {"x": 1, "y": 1}


def test_count_prerequisites_counts_prerequisites_without_records():
    records = {"x": make_concept("x", "ghost")}

    assert _count_prerequisites(records, ["x"]) == {"x": 1}


# --- Diagnostics when nothing can be recommended ----------------------------


def test_no_eligible_concept_error_is_a_value_error():
    assert issubclass(NoEligibleConceptError, ValueError)


def test_exhausted_question_banks_are_reported_as_such():
    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", "geometry"],
            available_concepts=[],
        )

    assert caught.value.reason == NO_AVAILABLE_QUESTIONS
    assert caught.value.blockers == {}


def test_blocked_prerequisites_report_unmastered_prerequisite_details():
    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]

    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            [make_interaction("fractions", False)],
            "student_001",
            ["fractions", "algebra"],
            available_concepts=["algebra"],
            concept_records=concepts,
        )

    error = caught.value
    assert error.reason == PREREQUISITES_NOT_MET

    (blocker,) = error.blockers["algebra"]
    assert blocker.prerequisite_id == "fractions"
    assert blocker.mastery == pytest.approx(1 / 3)
    assert blocker.attempts == 1
    assert blocker.available is False

    message = str(error)
    assert "No available concepts meet their prerequisite requirements" in message
    assert "algebra needs fractions (mastery 0.33" in message
    assert "not among the available concepts" in message


def test_blocked_prerequisites_report_unattempted_prerequisite():
    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
    ]

    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", "algebra"],
            available_concepts=["algebra"],
            concept_records=concepts,
        )

    (blocker,) = caught.value.blockers["algebra"]
    assert blocker == UnmetPrerequisite("fractions", None, 0, False)
    assert "fractions (not attempted" in str(caught.value)


def test_blocked_prerequisites_distinguish_available_prerequisites():
    concepts = [
        make_concept("fractions"),
        make_concept("algebra", "fractions"),
        make_concept("equations", "algebra"),
    ]

    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", "algebra", "equations"],
            available_concepts=["algebra", "equations"],
            concept_records=concepts,
        )

    blockers = caught.value.blockers
    assert blockers["algebra"][0].available is False
    assert blockers["equations"][0].available is True


def test_long_blocker_lists_are_truncated_in_the_message():
    concepts = [make_concept("fractions")] + [
        make_concept(f"topic{index}", "fractions") for index in range(7)
    ]
    topics = [f"topic{index}" for index in range(7)]

    with pytest.raises(NoEligibleConceptError) as caught:
        recommend_next_concept(
            [],
            "student_001",
            ["fractions", *topics],
            available_concepts=topics,
            concept_records=concepts,
        )

    assert len(caught.value.blockers) == 7
    assert "and 2 more" in str(caught.value)


def test_equal_prerequisite_counts_follow_curriculum_position_first():
    concepts = [
        Concept("alpha", "Alpha", "maths", "topic", position=3),
        Concept("bravo", "Bravo", "maths", "topic", position=1),
        Concept("charlie", "Charlie", "maths", "topic", position=2),
    ]

    result = recommend_next_concept(
        [],
        "student_001",
        ["alpha", "bravo", "charlie"],
        concept_records=concepts,
    )

    assert result["recommended_concept"] == "bravo"


def test_prerequisite_count_still_comes_before_curriculum_position():
    concepts = [
        Concept("first", "First", "maths", "topic", position=1),
        Concept(
            "second", "Second", "maths", "topic", prerequisites=("first",), position=2
        ),
        Concept("third", "Third", "maths", "topic", position=3),
    ]
    interactions = [
        make_interaction("first", True, difficulty=0.9, timestamp=1761000000 + i)
        for i in range(6)
    ]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["first", "second", "third"],
        concept_records=concepts,
    )

    assert result["recommended_concept"] == "third"


def test_reason_does_not_claim_no_attempts_when_the_learner_has_history():
    interactions = [make_interaction("fractions", True)]

    result = recommend_next_concept(
        interactions,
        "student_001",
        ["fractions", "geometry"],
        available_concepts=["geometry"],
    )

    assert result["recommended_concept"] == "geometry"
    assert "No recorded attempts" not in result["reason"]
    assert "no new questions" in result["reason"]


def test_reason_for_a_new_learner_mentions_no_attempts():
    result = recommend_next_concept([], "student_001", ["fractions"])

    assert result["reason"].startswith("No recorded attempts.")
