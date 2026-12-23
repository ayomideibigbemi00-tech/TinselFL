"""Mark every typed question in the curriculum with right and wrong answers."""

from decimal import Decimal
from pathlib import Path

import pytest

from tinsel_edu.answer_units import asked_units
from tinsel_edu.curriculum_files import load_curriculum
from tinsel_edu.grader import answers_match, normalize_answer
from tinsel_edu.questions import Question

BUNDLES = sorted(
    path.parent
    for path in (Path(__file__).parents[1] / "curricula" / "nerdc").glob(
        "*/curriculum.toml"
    )
)

# One way of writing each unit.
UNITS = {
    "mm": "mm",
    "cm": "cm",
    "m": "metres",
    "km": "km",
    "cm^2": "cm²",
    "m^2": "square metres",
    "cm^3": "cm³",
    "m^3": "m³",
    "degree": "°",
    "percent": "%",
    "naira": "naira",
    "m/s": "m/s",
    "km/h": "km/h",
    "m/s^2": "m/s²",
    "g/cm^3": "g/cm³",
    "kg": "kg",
    "litre": "litres",
    "year": "years",
    "hour": "hours",
    "minute": "minutes",
}


def _typed_questions(bundle: Path) -> list[Question]:
    curriculum = load_curriculum(bundle).curriculum
    return [
        question
        for question in (
            *curriculum.questions,
            *(
                template.generate(seed)
                for template in curriculum.templates
                for seed in (0, 1)
            ),
        )
        if question.question_type == "short_answer"
    ]


def _as_decimal(answer: str) -> Decimal | None:
    """Read a plain number, leaving out codes such as the bearing 090."""

    digits = answer.replace(",", "")
    if len(digits) > 1 and digits[0] == "0" and digits[1] != ".":
        return None
    return Decimal(digits) if digits.lstrip("-").replace(".", "").isdigit() else None


@pytest.mark.parametrize("bundle", BUNDLES, ids=lambda bundle: bundle.name)
def test_right_answers_pass_and_wrong_units_and_numbers_fail(bundle):
    problems = []

    for question in _typed_questions(bundle):
        prompt, answer = question.prompt, question.correct_answer
        asked = asked_units(normalize_answer(prompt))

        def mark(typed: str, expected: bool, prompt=prompt, answer=answer) -> None:
            if answers_match(typed, answer, prompt=prompt) is not expected:
                problems.append((prompt, answer, typed, expected))

        mark(answer, True)

        for unit, written in UNITS.items():
            mark(f"{answer} {written}", unit in asked)

        number = _as_decimal(answer)
        if number is None:
            continue

        # Off by one, by a factor of ten, by a sign, or by one in the last
        # digit: no rounding rule may let these through.
        last_digit = Decimal(1).scaleb(number.as_tuple().exponent)
        for wrong in (
            number + 1,
            number - 1,
            number * 10,
            -number,
            number + last_digit,
            number - last_digit,
        ):
            if wrong != number:
                mark(format(wrong, "f"), False)

    assert not problems, problems[:10]
