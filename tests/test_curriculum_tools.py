"""The tools that generate curriculum examples and questions."""

from __future__ import annotations

import random
from fractions import Fraction
from pathlib import Path

import pytest

from tools.curriculum.expand import expand_bundle
from tools.curriculum.qlib import (
    Problem,
    build,
    dec,
    dstr,
    frac_answer,
    linear,
    prompt_key,
    words,
)

ROOT = Path(__file__).resolve().parents[1]
GENERATORS = ROOT / "tools" / "curriculum" / "generators"
GENERATED = sorted(
    path.parent
    for path in (ROOT / "curricula").rglob("curriculum.toml")
    if (GENERATORS / f"{path.parent.name.replace('-', '_')}.py").exists()
)


def test_some_bundles_are_generated() -> None:
    assert GENERATED


@pytest.mark.parametrize("bundle", GENERATED, ids=lambda path: path.name)
def test_generated_items_are_up_to_date(bundle: Path) -> None:
    """Running the generators again must not change the committed files."""

    assert expand_bundle(bundle, check=True) == []


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (Fraction(11, 2), "5.5"),
        (Fraction(-3, 8), "-0.375"),
        (Fraction(1, 20), "0.05"),
        (7, "7"),
    ],
)
def test_dstr_writes_exact_decimals(value: Fraction | int, text: str) -> None:
    assert dstr(value) == text


def test_dstr_refuses_recurring_decimals() -> None:
    with pytest.raises(ValueError, match="terminating"):
        dstr(Fraction(1, 3))


@pytest.mark.parametrize(
    ("value", "places", "text"),
    [
        (Fraction(2045, 1000), 2, "2.05"),
        (Fraction(25, 10), 0, "3"),
        (1.25, 1, "1.3"),
        (1.15, 1, "1.2"),
        (1.005, 2, "1.01"),
        (0.35, 1, "0.4"),
    ],
)
def test_dec_rounds_half_up(value: Fraction | float, places: int, text: str) -> None:
    assert dec(value, places) == text


@pytest.mark.parametrize(
    ("value", "answer"),
    [(Fraction(6, 3), "2"), (Fraction(3, 4), "3/4"), (Fraction(11, 4), "2 3/4")],
)
def test_frac_answer_picks_one_canonical_form(value: Fraction, answer: str) -> None:
    assert frac_answer(value)[1] == answer


def test_linear_hides_ones_and_zeros() -> None:
    assert linear([(1, "a"), (-1, "b"), (0, "c"), (-4, "")]) == "a - b - 4"
    assert linear([(-3, "x²"), (2, "x")]) == "-3x² + 2x"
    assert linear([(0, "x")]) == "0"


def test_prompt_key_ignores_case_spacing_and_punctuation() -> None:
    assert prompt_key("What is 2 + 2?") == prompt_key("what is 2+2")


def test_words_uses_british_number_names() -> None:
    assert words(45_207_013) == (
        "forty-five million, two hundred and seven thousand and thirteen"
    )
    assert words(1_000_000) == "one million"


def test_build_rises_in_difficulty_and_never_repeats() -> None:
    def maker(rng: random.Random, level: float) -> Problem:
        n = rng.randint(1, 1000)
        return Problem(f"What is {n} + 1?", n + 1, [f"{n} + 1 = {n + 1}."])

    extra = build(random.Random(1), maker, title="Adding one", avoid=["What is 5 + 1?"])
    prompts = [item["prompt"] for item in extra.questions]

    assert len(extra.examples) == 8
    assert len(prompts) == len(set(prompts)) == 12
    assert "What is 5 + 1?" not in prompts
    difficulties = [item["difficulty"] for item in extra.questions]
    assert difficulties == sorted(difficulties)


def test_worked_examples_carry_a_regular_version() -> None:
    from tools.curriculum.qlib import Extra, both, simple, worked

    body = worked(
        "What is 2 + 3?",
        [
            simple("Adding means putting together."),
            both("2 + 3 = 5.", "So 5."),
            "Done.",
        ],
        "5",
    )

    assert body == (
        "What is 2 + 3?\n\n1. Adding means putting together.\n2. 2 + 3 = 5.\n"
        "3. Done.\n\nAnswer: 5"
    )
    assert body.regular == "What is 2 + 3?\n\n1. So 5.\n2. Done.\n\nAnswer: 5"

    extra = Extra()
    extra.example("Adding", body, 0.2)
    extra.example("Plain", worked("Q?", ["Step."], "A"), 0.3)

    assert extra.examples[0]["regular"].startswith("What is 2 + 3?\n\n1. So 5.")
    assert "regular" not in extra.examples[1]
