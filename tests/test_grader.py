"""Tests for learner response grading."""

import pytest

from tinsel_edu.grader import answers_match, grade_response, normalize_answer
from tinsel_edu.questions import Question


@pytest.fixture
def multiple_choice_question() -> Question:
    return Question(
        question_id="q1",
        concept_id="biology.photosynthesis",
        prompt="What process do plants use to make food?",
        difficulty=0.5,
        question_type="multiple_choice",
        options=(
            "Respiration",
            "Photosynthesis",
            "Fermentation",
        ),
        correct_answer="Photosynthesis",
    )


@pytest.fixture
def true_false_question() -> Question:
    return Question(
        question_id="q2",
        concept_id="biology.cells",
        prompt="All living organisms are made of cells.",
        difficulty=0.3,
        question_type="true_false",
        correct_answer="True",
    )


@pytest.fixture
def short_answer_question() -> Question:
    return Question(
        question_id="q3",
        concept_id="biology.cells",
        prompt="What is the basic unit of life?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="Cell",
    )


def test_normalize_answer():
    assert normalize_answer("  HELLO   World  ") == "hello world"


def test_normalize_answer_ignores_case():
    assert normalize_answer("Photosynthesis") == normalize_answer("PHOTOSYNTHESIS")


def test_correct_multiple_choice_answer(multiple_choice_question):
    response = grade_response(
        question=multiple_choice_question,
        response_id="r1",
        learner_id="learner1",
        submitted_answer="Photosynthesis",
        timestamp=1000,
    )

    assert response.is_correct is True


def test_incorrect_multiple_choice_answer(multiple_choice_question):
    response = grade_response(
        question=multiple_choice_question,
        response_id="r2",
        learner_id="learner1",
        submitted_answer="Respiration",
        timestamp=1001,
    )

    assert response.is_correct is False


def test_grading_ignores_case_and_extra_whitespace(
    multiple_choice_question,
):
    response = grade_response(
        question=multiple_choice_question,
        response_id="r3",
        learner_id="learner1",
        submitted_answer="  PHOTOSYNTHESIS  ",
        timestamp=1002,
    )

    assert response.is_correct is True


def test_correct_true_false_answer(true_false_question):
    response = grade_response(
        question=true_false_question,
        response_id="r4",
        learner_id="learner1",
        submitted_answer="true",
        timestamp=1003,
    )

    assert response.is_correct is True


def test_incorrect_true_false_answer(true_false_question):
    response = grade_response(
        question=true_false_question,
        response_id="r5",
        learner_id="learner1",
        submitted_answer="False",
        timestamp=1004,
    )

    assert response.is_correct is False


def test_correct_short_answer(short_answer_question):
    response = grade_response(
        question=short_answer_question,
        response_id="r6",
        learner_id="learner1",
        submitted_answer="  CELL ",
        timestamp=1005,
    )

    assert response.is_correct is True


def test_incorrect_short_answer(short_answer_question):
    response = grade_response(
        question=short_answer_question,
        response_id="r7",
        learner_id="learner1",
        submitted_answer="Tissue",
        timestamp=1006,
    )

    assert response.is_correct is False


def test_empty_submitted_answer_is_rejected(multiple_choice_question):
    with pytest.raises(ValueError, match="submitted_answer cannot be empty"):
        grade_response(
            question=multiple_choice_question,
            response_id="r8",
            learner_id="learner1",
            submitted_answer="   ",
            timestamp=1007,
        )


def test_response_contains_correct_metadata(multiple_choice_question):
    response = grade_response(
        question=multiple_choice_question,
        response_id="r9",
        learner_id="learner2",
        submitted_answer="Photosynthesis",
        timestamp=1008,
    )

    assert response.response_id == "r9"
    assert response.learner_id == "learner2"
    assert response.question_id == "q1"
    assert response.submitted_answer == "Photosynthesis"
    assert response.timestamp == 1008


def test_grader_rejects_question_without_correct_answer():
    question = Question(
        question_id="q4",
        concept_id="biology.ecology",
        prompt="Explain an ecosystem.",
        difficulty=0.6,
        question_type="short_answer",
    )

    with pytest.raises(ValueError, match="without a correct answer"):
        grade_response(
            question=question,
            response_id="r10",
            learner_id="learner1",
            submitted_answer="A biological community",
            timestamp=1009,
        )


@pytest.mark.parametrize(
    ("submitted", "correct"),
    [
        ("28800", "28800"),
        ("28,800", "28800"),
        ("₦28,800", "28800"),
        ("₦ 28800", "28800"),
        ("28 800", "28,800"),
        ("400000000", "400,000,000"),
        ("0.50", "0.5"),
        (".5", "0.5"),
        ("120.470", "120.47"),
        ("12.0", "12"),
        ("−5", "-5"),
        ("-₦500", "-500"),
        ("+₦500", "500"),
        ("₦-500", "-500"),
        ("+7", "7"),
        (" 31 ", "31"),
    ],
)
def test_equal_numbers_in_different_forms_match(submitted, correct):
    assert answers_match(submitted, correct)


@pytest.mark.parametrize(
    ("submitted", "correct"),
    [
        ("2/4", "1/2"),
        ("0.5", "1/2"),
        ("120.5", "120.47"),
        ("28,80", "2880"),
        ("1,000 000", "1000000"),
        ("90", "090"),
        ("111", "00111"),
        ("1e3", "1000"),
        ("31 cm", "31"),
        ("1 5", "15"),
        ("2 80", "280"),
        ("x = 31", "31"),
        ("10 2/3", "32/3"),
        ("", "0"),
        ("₦", "0"),
    ],
)
def test_different_values_or_forms_do_not_match(submitted, correct):
    assert not answers_match(submitted, correct)


def test_numeric_short_answer_with_thousands_commas_is_graded_correct():
    question = Question(
        question_id="q_money",
        concept_id="maths.interest",
        prompt="How much interest, in naira?",
        difficulty=0.4,
        question_type="short_answer",
        correct_answer="28800",
    )

    response = grade_response(question, "r1", "student_001", "₦28,800", 1761000000)

    assert response.is_correct
    assert response.submitted_answer == "₦28,800"


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        ("What is its perimeter, in metres?", "52 m", "52"),
        ("What is its perimeter, in metres?", "52m", "52"),
        ("What is its perimeter, in metres?", "52 metres", "52"),
        ("Find the missing angle in degrees.", "89°", "89"),
        ("Find the missing angle in degrees.", "89 degrees", "89"),
        ("Find the area in cm².", "14 cm²", "14"),
        ("Find the area in cm².", "14 cm^2", "14"),
        ("Find the area in cm².", "14 sq cm", "14"),
        ("Find the volume in cm³.", "120 cm^3", "120"),
        ("What percentage of the class passed?", "25%", "25"),
        ("What percentage of the class passed?", "25 percent", "25"),
        ("How much interest, in naira?", "500 naira", "500"),
        ("How much interest, in naira?", "N500", "500"),
        ("How much interest, in naira?", "-N500", "-500"),
        ("How much interest, in naira?", "NGN 500", "500"),
        ("Find the speed in km/h.", "60 km/h", "60"),
        ("Find the acceleration in m/s².", "4.5 m/s^2", "4.5"),
        ("Give the 3-figure bearing of B from A.", "090°", "090"),
    ],
)
def test_prompt_aware_units_are_accepted(prompt, submitted, correct):
    assert answers_match(submitted, correct, prompt=prompt)


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        ("What is its perimeter, in metres?", "52 cm", "52"),
        ("Find the area in cm².", "14 cm", "14"),
        ("Find the area in square centimetres.", "500 cm", "500"),
        ("Find the speed in metres per second.", "500 m", "500"),
        ("Solve for m: 2m + 3 = 107", "52m", "52"),
        ("Convert 2 m to cm.", "200 m", "200"),
        ("A rectangle is 4 cm by 3 cm. Find its area in cm².", "12 cm", "12"),
        ("Find the speed in m/s.", "10 km/h", "10"),
        ("Give the 3-figure bearing of B from A.", "90°", "090"),
        ("Solve for x.", "31 cm", "31"),
    ],
)
def test_mismatched_or_unexpected_units_are_rejected(prompt, submitted, correct):
    assert not answers_match(submitted, correct, prompt=prompt)


def test_grade_response_accepts_unit_named_in_question_prompt():
    question = Question(
        question_id="q_perim",
        concept_id="maths.perimeter",
        prompt="A rectangle is 14 m by 12 m. What is its perimeter, in metres?",
        difficulty=0.3,
        question_type="short_answer",
        correct_answer="52",
    )

    assert grade_response(question, "r1", "student_001", "52 m", 1761000000).is_correct
    assert not grade_response(
        question, "r2", "student_001", "52 cm", 1761000001
    ).is_correct
