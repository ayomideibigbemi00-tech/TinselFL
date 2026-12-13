"""Tests for the question template engine: formulas, formats and templates."""

import tomllib
from fractions import Fraction
from pathlib import Path

import pytest

from tinsel_edu.grader import answers_match
from tinsel_edu.question_templates import (
    MAX_SEED,
    QuestionTemplate,
    TemplateError,
    TemplateExpressionError,
    check_template,
    format_value,
    parse_instance_id,
    question_key,
)
from tinsel_edu.question_templates.expressions import (
    EvaluationFailed,
    Expression,
    round_dp,
    round_sf,
)

JSS1_TEMPLATES = (
    Path(__file__).resolve().parent.parent
    / "curricula/nerdc/jss1-mathematics/templates"
)


def evaluate(source, **values):
    return Expression(source).evaluate(values)


# Formulas


def test_decimals_and_division_are_exact():
    assert evaluate("0.1 + 0.2") == Fraction(3, 10)
    assert evaluate("1 / 3 + 1 / 6") == Fraction(1, 2)
    assert evaluate("6 / 3") == 2
    assert isinstance(evaluate("6 / 3"), int)


def test_functions_work_on_exact_numbers():
    assert evaluate("frac(6, 8)") == Fraction(3, 4)
    assert evaluate("gcd(12, 18, 30)") == 6
    assert evaluate("lcm(4, 6)") == 12
    assert evaluate("sqrt(49)") == 7
    assert evaluate("sqrt(frac(9, 4))") == Fraction(3, 2)
    assert isinstance(evaluate("sqrt(2)"), float)
    assert evaluate("factors(12)") == (1, 2, 3, 4, 6, 12)
    assert evaluate("prime_factors(360)") == (2, 2, 2, 3, 3, 5)
    assert evaluate("power_form(72)") == "2^3 × 3^2"
    assert evaluate("to_base(6, 2)") == "110"
    assert evaluate("from_base('110', 2)") == 6
    assert evaluate("poly(3, 'x', -1, 'y', 5, '')") == "3x - y + 5"
    assert evaluate("poly(-1, 'x', 0, 'y')") == "-x"
    assert evaluate("poly(0, 'x')") == "0"
    assert evaluate("median((4, 1, 3, 2))") == Fraction(5, 2)
    assert evaluate("mean((1, 2, 6))") == 3
    assert evaluate("ordinal(1) + ordinal(12) + ordinal(23)") == "1st12th23rd"
    assert evaluate("br(-3) + br(3)") == "(-3)3"
    assert evaluate("pair[1]", pair=("pen", 50)) == 50
    assert evaluate("'a' if x > 2 else 'b'", x=3) == "a"


def test_rounding_is_half_up_and_exact():
    assert round_dp(Fraction("7.035"), 2) == Fraction("7.04")
    assert round_dp(Fraction("-2.5"), 0) == -3
    assert round_dp(2.675, 2) == Fraction("2.68")
    assert round_sf(446923, 2) == 450000
    assert round_sf(Fraction("0.004567"), 2) == Fraction("0.0046")


@pytest.mark.parametrize(
    "source",
    [
        "__import__('os')",
        "x.real",
        "(lambda: 1)()",
        "open('f')",
        "[i for i in (1, 2)]",
        "{'a': 1}",
        "{1, 2}",
        "x[0:2]",
        "f'{x}'",
        "x := 3",
        "_secret",
        "x is None",
        "~x",
        "x @ x",
    ],
)
def test_unsafe_formulas_are_refused(source):
    with pytest.raises(TemplateExpressionError):
        Expression(source)


def test_random_functions_only_in_vars():
    with pytest.raises(TemplateExpressionError, match="only be used in vars"):
        Expression("randint(1, 6)")

    Expression("randint(1, 6)", allow_random=True)


def test_impossible_values_fail_rather_than_crash():
    for source in ("1 / 0", "10 ** 100", "2 ** 0.5", "frac(1, 0)", "(1, 2)[5]"):
        with pytest.raises(EvaluationFailed):
            evaluate(source)


# Formats


@pytest.mark.parametrize(
    ("value", "style", "text"),
    [
        (Fraction(3, 4), "auto", "0.75"),
        (Fraction(1, 3), "auto", "1/3"),
        (12, "auto", "12"),
        (Fraction(7, 4), "fraction", "7/4"),
        (Fraction(7, 4), "mixed", "1 3/4"),
        (Fraction(-7, 4), "mixed", "-1 3/4"),
        (Fraction(3, 4), "mixed", "3/4"),
        (Fraction(7, 2), "dp2", "3.50"),
        (Fraction(1, 3), "dp3", "0.333"),
        (Fraction(5, 2), "sf3", "2.50"),
        (446923, "sf2", "450000"),
        (12500, "comma", "12,500"),
        (Fraction(2501, 2), "money", "₦1,250.50"),
        (Fraction(1, 8), "percent", "0.125%"),
        (-3, "signed", "-3"),
        (3, "signed", "+3"),
        (32000, "std2", "3.2 × 10^4"),
        (Fraction(1, 4000), "std1", "3 × 10^-4"),
        (True, "auto", "True"),
    ],
)
def test_formats(value, style, text):
    assert format_value(value, style) == text


def test_inexact_values_must_be_rounded_before_they_are_shown():
    with pytest.raises(EvaluationFailed, match="rounded"):
        format_value(2**0.5, "auto")

    assert format_value(2**0.5, "dp3") == "1.414"


# Templates

ADD_FRACTIONS = {
    "id": "add_fractions_t1",
    "concept": "fractions",
    "difficulty": 0.4,
    "type": "short_answer",
    "prompt": "Work out {a}/{b} + {c}/{d}.",
    "answer": "frac(a, b) + frac(c, d)",
    "format": "fraction",
    "vars": {
        "b": "randint(2, 9)",
        "d": "randint(2, 9)",
        "a": "randint(1, b - 1)",
        "c": "randint(1, d - 1)",
    },
    "where": ["b != d"],
    "working": [
        "The LCM of {b} and {d} is {lcm(b, d)}.",
        {
            "when": "gcd(num(answer), den(answer)) == 1",
            "text": "It is in lowest terms.",
        },
    ],
    "checks": ["answer * b * d == a * d + c * b"],
}


def template(**changes):
    return QuestionTemplate.from_spec({**ADD_FRACTIONS, **changes})


def test_the_same_seed_gives_the_same_question():
    first = template().generate(42)
    again = template().generate(42)

    assert first == again
    assert first.question_id == f"add_fractions_t1@{template().fingerprint}.42"
    assert first.template_id == "add_fractions_t1"
    assert first.concept_id == "fractions"
    assert first.difficulty == 0.4


def test_different_seeds_give_different_numbers():
    prompts = {template().generate(seed).prompt for seed in range(50)}

    assert len(prompts) > 30


def test_the_answer_is_computed_and_the_working_is_numbered():
    question = template().generate(7)
    numbers = [
        int(token)
        for token in question.prompt.replace("/", " ").replace(".", " ").split()
        if token.isdigit()
    ]
    a, b, c, d = numbers
    expected = Fraction(a, b) + Fraction(c, d)

    assert question.correct_answer == (
        f"{expected.numerator}/{expected.denominator}"
        if expected.denominator != 1
        else str(expected.numerator)
    )
    assert question.working.startswith("1. The LCM of")
    assert question.working.endswith(f"Answer: {question.correct_answer}")
    assert "2. It is in lowest terms." in question.working


def test_a_failing_check_is_an_error_not_a_new_draw():
    broken = template(checks=["answer == 0"])

    with pytest.raises(TemplateError, match="check 'answer == 0' failed"):
        broken.generate(1)


def test_conditions_that_never_hold_are_reported():
    with pytest.raises(TemplateError, match="no suitable values"):
        template(where=["b > 100"]).generate(1)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"id": "Bad Id"}, "lower-case"),
        ({"surprise": 1}, "unknown keys"),
        ({"difficulty": 2}, "difficulty"),
        ({"type": "essay"}, "type must be"),
        ({"format": "roman"}, "unknown format"),
        ({"vars": {"a": "b + 1", "b": "randint(1, 2)"}}, "before they are set"),
        ({"vars": {"sum": "1"}}, "cannot be a value name"),
        ({"prompt": "What is {zz}?"}, "unknown values"),
        ({"prompt": "What is {a:roman}?"}, "unknown format"),
        ({"working": []}, "list of steps"),
        ({"options": ["a"]}, "only multiple choice"),
        ({"format_version": 2}, "not supported"),
        ({"answer": "randint(1, 2)"}, "only be used in vars"),
    ],
)
def test_malformed_templates_are_refused(changes, message):
    spec = {**ADD_FRACTIONS, **changes}

    with pytest.raises(TemplateError, match=message):
        QuestionTemplate.from_spec(spec)


def test_multiple_choice_options_are_distinct_and_hold_the_answer():
    choice = template(
        id="add_fractions_mc",
        type="multiple_choice",
        options=["frac(a + c, b + d)", "frac(a * c, b * d)", "frac(a + c, lcm(b, d))"],
    )

    for seed in range(100):
        question = choice.generate(seed)
        assert question.correct_answer in question.options
        assert len(question.options) == 4
        assert len({option.casefold() for option in question.options}) == 4


def test_true_false_answers_come_from_a_condition():
    statement = template(
        id="bigger",
        type="true_false",
        prompt="True or false: {a}/{b} is greater than {c}/{d}.",
        answer="frac(a, b) > frac(c, d)",
        working=["Compare {a}/{b} and {c}/{d}."],
        checks=[],
    )
    answers = {statement.generate(seed).correct_answer for seed in range(40)}

    assert answers == {"True", "False"}

    with pytest.raises(TemplateError, match="must be a condition"):
        template(id="not_a_condition", type="true_false", checks=[]).generate(1)


def test_braces_can_be_written_literally():
    sets = template(prompt="List {{{a}, {b}}} in order.", checks=[])

    assert sets.generate(3).prompt.startswith("List {")
    assert sets.generate(3).prompt.endswith("} in order.")


def test_instance_ids_round_trip():
    question = template().generate(MAX_SEED)
    instance = parse_instance_id(question.question_id)

    assert instance.template_id == "add_fractions_t1"
    assert instance.fingerprint == template().fingerprint
    assert instance.seed == MAX_SEED
    assert parse_instance_id("jss1_hcf_q3") is None
    assert parse_instance_id(f"x@{'0' * 8}.{MAX_SEED + 1}") is None


def test_changing_a_template_changes_its_fingerprint():
    assert template().fingerprint != template(difficulty=0.5).fingerprint


def test_variety_is_required():
    dull = template(
        vars={"b": "2", "d": "3", "a": "1", "c": "1"},
        where=[],
    )

    with pytest.raises(TemplateError, match="only 1 different"):
        check_template(dull)

    check_template(template(min_variety=10))


# The JSS1 Maths templates


def jss1_templates():
    templates = []

    for path in sorted(JSS1_TEMPLATES.glob("*.toml")):
        with path.open("rb") as handle:
            templates += [
                QuestionTemplate.from_spec(spec)
                for spec in tomllib.load(handle)["templates"]
            ]

    return templates


@pytest.mark.parametrize("item", jss1_templates(), ids=lambda item: item.template_id)
def test_every_jss1_template_survives_a_stress_test(item):
    """500 seeds each (the loader checks 60): every question builds, every
    check passes, answers grade as right against themselves and multiple
    choice never shows two options that read the same."""

    report = check_template(item, samples=500)

    assert report.distinct_prompts >= item.min_variety

    for seed in range(0, 500, 7):
        question = item.generate(seed * 104729)

        assert answers_match(question.correct_answer, question.correct_answer)
        assert "{" not in question.prompt and "}" not in question.prompt
        assert question.working.endswith(f"Answer: {question.correct_answer}")

        if question.options:
            texts = [option.strip().casefold() for option in question.options]
            assert len(texts) == len(set(texts))


def test_question_key_tells_multiple_choice_options_apart():
    choice = template(
        id="mc",
        type="multiple_choice",
        options=["frac(a + c, b + d)"],
        checks=[],
    )
    one = choice.generate(1)

    assert question_key(one) == question_key(choice.generate(1))
    assert question_key(one) != question_key(template().generate(1))


def test_options_that_often_clash_are_refused():
    """Like a triangle template whose wrong answers repeat the right one for
    one kind of triangle: that kind would never be asked."""

    clashing = template(
        id="clash",
        type="multiple_choice",
        vars={"k": "randint(0, 2)", "a": "1", "b": "2", "c": "1", "d": "3"},
        where=[],
        answer="('x', 'y', 'z')[k]",
        options=["('y', 'z', 'z')[k]"],
        format="text",
        working=["Kind {k}."],
        checks=[],
        min_variety=2,
    )

    with pytest.raises(TemplateError, match="two options read the same"):
        check_template(clashing)


def test_templates_that_throw_away_most_draws_are_refused():
    wasteful = template(where=["b != d", "a == 1", "c == 1", "b > 5"], checks=[])

    with pytest.raises(TemplateError, match="draws per question"):
        check_template(wasteful, samples=50)
