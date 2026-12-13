"""Powers are shown as superscripts and graded the same either way."""

import pytest

from tinsel_edu.grader import answers_match
from tinsel_edu.notation import powers_as_carets, powers_as_superscripts


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2^3 × 3^2", "2³ × 3²"),
        ("3.2 × 10^-4", "3.2 × 10⁻⁴"),
        ("x^2 + 1.05^12", "x² + 1.05¹²"),
        ("So it is 10^8.", "So it is 10⁸."),
        ("A × 10^n with", "A × 10ⁿ with"),
        # No clean superscript: left alone.
        ("2^(n - 1)", "2^(n - 1)"),
        ("e^x", "e^x"),
        ("10^1.5", "10^1.5"),
        ("a ^2", "a ^2"),
        ("2^nd", "2^nd"),
        ("2^12a", "2^12a"),
        ("2³ already", "2³ already"),
    ],
)
def test_simple_caret_powers_become_superscripts(text, expected):
    assert powers_as_superscripts(text) == expected


def test_superscripts_read_back_as_carets():
    assert powers_as_carets("2³ × 3² and 10⁻⁴") == "2^3 × 3^2 and 10^-4"


@pytest.mark.parametrize("typed", ["2^3 × 3^2", "2³ × 3²", " 2^3  ×  3² "])
def test_either_way_of_writing_a_power_is_graded_the_same(typed):
    assert answers_match(typed, "2³ × 3²")
    assert answers_match(typed, "2^3 × 3^2")


def test_different_powers_still_differ():
    assert not answers_match("2^2 × 3^3", "2³ × 3²")
