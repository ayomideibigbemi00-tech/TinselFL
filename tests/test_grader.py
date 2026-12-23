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


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        # The unit the question names, however it is written.
        ("What is its speed, in m/s?", "12 m/s", "12"),
        ("What is its speed, in m/s?", "12 ms⁻¹", "12"),
        ("What is its density, in g/cm³?", "2.7 g/cm3", "2.7"),
        ("How much interest, in naira?", "#500", "500"),
        ("How far is it, in km?", "2 km.", "2"),
        # The question asks for a quantity without naming the unit.
        ("A rectangle is 4 cm by 3 cm. What is its area?", "12 cm²", "12"),
        ("A box is 2 m by 3 m by 4 m. Find its volume.", "24 m^3", "24"),
        ("A car goes 60 km in 2 hours at 30 km/h. What speed?", "30 km/h", "30"),
        ("Two angles on a straight line are 50° and x°. What is x?", "130°", "130"),
        ("In △PQR, p = 10 cm, ∠P = 55°. Use the sine rule to find q.", "8 cm", "8"),
        ("Increase ₦1,500 by 40%.", "₦2,100", "2100"),
        ("At night it is -2 °C. By how many degrees must it rise?", "2°C", "2"),
        # Counted things.
        ("40 pupils: 12 are boys. How many girls are there?", "28 girls", "28"),
        ("How many whole tins must be bought?", "1 tin", "1"),
        # A fraction with a unit still needs the right form.
        ("What fraction of a metre is left, in metres?", "3/4 m", "3/4"),
    ],
)
def test_the_unit_asked_for_is_accepted(prompt, submitted, correct):
    assert answers_match(submitted, correct, prompt=prompt)


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        ("What is its speed, in m/s?", "12 km/h", "12"),
        ("What is its speed, in m/s?", "12 m", "12"),
        ("What is its speed, in m/s?", "13 m/s", "12"),
        ("What is its speed, in m/s?", "12 m/s fast", "12"),
        ("What is its perimeter, in metres?", "₦52", "52"),
        # Units of the question's own numbers are not the answer's unit.
        ("A rectangle is 4 cm by 3 cm. What is its area?", "12 cm", "12"),
        (
            "A tin holds 5 litres. How many tins fill a 90-litre drum?",
            "18 litres",
            "18",
        ),
        ("Pens cost ₦140 each. How many can you buy with ₦700?", "₦5", "5"),
        ("Increase 1,500 by 40%.", "2100%", "2100"),
        (
            "A photo 6 cm wide is enlarged to 15 cm. What is the scale factor?",
            "2.5 cm",
            "2.5",
        ),
        ("What is the exact value of 2 sin 30° × tan 45°?", "1°", "1"),
        ("Solve 8n - 9 = 47. Give the value of n.", "7 naira", "7"),
        ("How many pupils are 160 cm or taller (to the nearest cm)?", "17 cm", "17"),
        # An equal length in another unit is not what was asked for.
        ("Give the length in metres.", "1.2 km", "1200"),
    ],
)
def test_a_wrong_unit_is_wrong(prompt, submitted, correct):
    assert not answers_match(submitted, correct, prompt=prompt)


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        # Rounded less than the question asked, but rounds to the answer.
        ("Find the side, in cm, correct to 1 decimal place.", "23.38", "23.4"),
        ("Find the side, in cm, correct to 1 decimal place.", "23.382 cm", "23.4"),
        ("Find the area to 3 significant figures.", "45.36", "45.4"),
        ("Find the distance to the nearest km.", "4524.8 km", "4525"),
        # The working is approximate and no rounding was asked for.
        ("Find the area. Take π = 3.14. Give the number of m².", "379.9", "379.94"),
        ("Find the area. Take π = 3.14. Give the number of m².", "380", "379.94"),
        ("Take tan 30° = 0.577. What is the height in metres?", "23.1 m", "23.08"),
        ("Given log 2 = 0.3010, find log 18.", "1.255", "1.2552"),
        ("Find the total at 5% compound interest, in naira.", "₦25,861", "25860.75"),
        # No form was asked for, so equal fractions and decimals count.
        ("Find the gradient of the line AB.", "2.67", "8/3"),
        ("Find the gradient of the line AB.", "2 2/3", "8/3"),
        ("Find the gradient of the line AB.", "-10/4", "-5/2"),
        ("Find the gradient of the line AB.", "-2.5", "-5/2"),
    ],
)
def test_reasonable_rounding_is_accepted(prompt, submitted, correct):
    assert answers_match(submitted, correct, prompt=prompt)


@pytest.mark.parametrize(
    ("prompt", "submitted", "correct"),
    [
        # Rounded to the wrong digit, or more coarsely than asked.
        ("Find the side, in cm, correct to 1 decimal place.", "23.3", "23.4"),
        ("Find the side, in cm, correct to 1 decimal place.", "23", "23.4"),
        ("Find the side, in cm, correct to 1 decimal place.", "23.46", "23.4"),
        ("Find the area. Take π = 3.14.", "379.8", "379.94"),
        ("Find the area. Take π = 3.14.", "379", "379.94"),
        ("Find the area. Take π = 3.14.", "5.3", "5.25"),
        # Exact working: nothing to round.
        ("Work out 12.4 + 4.7.", "17", "17.1"),
        ("Work out 20.7 - 5.51.", "15.2", "15.19"),
        ("What is the mean?", "57", "57.1"),
        # The question is about rounding.
        ("Round 5.3411 to 2 decimal places.", "5.3411", "5.34"),
        ("Round 7,349 to the nearest ten.", "7349", "7350"),
        (
            "Work out 71.6 × 6.8 and give the answer correct to 1 decimal place.",
            "486.88",
            "486.9",
        ),
        (
            "Using 1 significant figure for each number, estimate 52 × 98.",
            "5096",
            "5000",
        ),
        # The rounding is about the question's numbers, not the answer.
        (
            "Masses recorded to the nearest kilogram. How many are over 9 kg?",
            "20.3",
            "20",
        ),
        # A form was asked for.
        ("Write 9/12 in its lowest terms.", "9/12", "3/4"),
        ("What is the probability? Give a fraction in lowest terms.", "0.5", "1/2"),
        ("Find the gradient of the line AB.", "2.7", "8/3"),
        ("Find the gradient of the line AB.", "2.66", "8/3"),
        ("Find the gradient of the line AB.", "1/0", "8/3"),
        ("Find the area. Take π = 3.14.", "1" * 5000 + ".5", "379.94"),
    ],
)
def test_unreasonable_or_untested_rounding_is_wrong(prompt, submitted, correct):
    assert not answers_match(submitted, correct, prompt=prompt)


def test_multiple_choice_options_are_not_marked_leniently():
    question = Question(
        question_id="q_options",
        concept_id="maths.area",
        prompt="Take π = 3.14. What is the area, in cm²?",
        difficulty=0.3,
        question_type="multiple_choice",
        options=("379.94", "380", "379.94 cm²"),
        correct_answer="379.94",
    )

    assert grade_response(question, "r1", "s1", "379.94", 1).is_correct
    assert not grade_response(question, "r2", "s1", "380", 1).is_correct
    assert not grade_response(question, "r3", "s1", "379.94 cm²", 1).is_correct
