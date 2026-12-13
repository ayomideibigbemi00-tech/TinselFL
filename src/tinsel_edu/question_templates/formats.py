"""Write template values as text, the way a learner will read or type them.

A placeholder in a template's text is ``{formula}`` or ``{formula:format}``.
The format names are listed in ``FORMATS``. The answer is written with the
template's ``format`` and graded by ``tinsel_edu.grader``, which matches
plain numbers by value and everything else (fractions, text) as text, so
templates that ask for a fraction say "in its lowest terms" and get one.
"""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Any

from ..notation import powers_as_superscripts
from .expressions import (
    EvaluationFailed,
    decimal_exponent,
    exact,
    is_number,
    round_dp,
    round_sf,
)

FIXED_FORMATS = {
    "auto": "whole numbers as 12, terminating decimals as 0.25, other "
    "fractions as 1/3 (floats must be rounded first)",
    "int": "a whole number (fails if the value is not whole)",
    "comma": "a whole or terminating decimal number with thousands commas: 12,500",
    "fraction": "a fraction in lowest terms, 7/4 (whole numbers as 3)",
    "mixed": "a mixed number, 1 3/4 (proper fractions as 3/4, whole numbers as 2)",
    "decimal": "an exact decimal (fails if the decimal does not end)",
    "money": "naira with commas, ₦1,250 or ₦1,250.50",
    "percent": "a percentage, 12.5%",
    "signed": "a number with its sign, +3 or -3",
    "text": "text as it is",
}

# dp0..dp6: fixed decimal places (3.50). sf1..sf6: significant figures.
# std1..std6: standard form with that many significant figures, 3.2 × 10^4.
_PATTERNS = {
    "dp": re.compile(r"^dp([0-6])$"),
    "sf": re.compile(r"^sf([1-6])$"),
    "std": re.compile(r"^std([1-6])$"),
}

FORMATS = (
    *FIXED_FORMATS,
    *(f"dp{n}" for n in range(7)),
    *(f"sf{n}" for n in range(1, 7)),
    *(f"std{n}" for n in range(1, 7)),
)


def is_format(name: str) -> bool:
    return name in FORMATS


def format_value(value: Any, style: str = "auto") -> str:
    """Write one value as text in a format. Raises ``EvaluationFailed`` when
    the value does not suit the format."""

    if style not in FORMATS:
        raise EvaluationFailed(f"Unknown format {style!r}")

    if isinstance(value, bool):
        return "True" if value else "False"

    if isinstance(value, str):
        return value

    if isinstance(value, tuple):
        return ", ".join(format_value(item, style) for item in value)

    if not is_number(value):
        raise EvaluationFailed(f"Cannot write {value!r} as text")

    if style == "text":
        style = "auto"

    if style.startswith("dp"):
        places = int(style[2:])
        return _fixed(round_dp(value, places), places)

    if style.startswith("sf"):
        figures = int(style[2:])
        rounded = round_sf(value, figures)
        # Keep trailing zeros that are significant: 2.50 to 3 s.f.
        places = (
            max(0, figures - 1 - decimal_exponent(Fraction(rounded))) if rounded else 0
        )
        return _fixed(rounded, places)

    if style.startswith("std"):
        return _standard_form(value, int(style[3:]))

    if isinstance(value, float):
        raise EvaluationFailed(
            "A value that is not exact must be rounded first (use a dp or sf "
            "format, or round_dp/round_sf)"
        )

    value = exact(value)

    if style == "auto":
        return _plain(value) if _terminates(value) else _fraction(value)

    if style == "int":
        if not isinstance(value, int):
            raise EvaluationFailed(f"{value} is not a whole number")
        return str(value)

    if style == "comma":
        return _with_commas(value)

    if style == "fraction":
        return _fraction(value)

    if style == "mixed":
        return _mixed(value)

    if style == "decimal":
        return _plain(value)

    if style == "money":
        amount = _with_commas(value)
        if "." in amount and len(amount.split(".")[1]) == 1:
            amount += "0"
        if "." in amount and len(amount.split(".")[1]) > 2:
            raise EvaluationFailed(f"{value} is not a whole number of kobo")
        return f"-₦{amount[1:]}" if amount.startswith("-") else f"₦{amount}"

    if style == "percent":
        return f"{_plain(value)}%"

    if style == "signed":
        text = _plain(value) if _terminates(value) else _fraction(value)
        return text if text.startswith("-") else f"+{text}"

    raise EvaluationFailed(f"Unknown format {style!r}")  # pragma: no cover


def _terminates(value: int | Fraction) -> bool:
    denominator = Fraction(value).denominator

    for factor in (2, 5):
        while denominator % factor == 0:
            denominator //= factor

    return denominator == 1


def _plain(value: int | Fraction) -> str:
    """An exact decimal without trailing zeros: 3, 0.25, -1.5."""

    if isinstance(value, int):
        return str(value)

    if not _terminates(value):
        raise EvaluationFailed(f"{value} has no exact decimal; round it first")

    places = 0

    while (value * 10**places).denominator != 1:
        places += 1

    return _fixed(value, places)


def _fixed(value: int | Fraction, places: int) -> str:
    """Exactly ``places`` decimal places (value must already be rounded)."""

    scaled = Fraction(value) * 10**places

    if scaled.denominator != 1:
        raise EvaluationFailed(f"{value} has more than {places} decimal places")

    digits = str(abs(scaled.numerator)).rjust(places + 1, "0")
    sign = "-" if scaled < 0 else ""

    if places == 0:
        return sign + digits

    return f"{sign}{digits[:-places]}.{digits[-places:]}"


def _with_commas(value: int | Fraction) -> str:
    text = _plain(value)
    sign = "-" if text.startswith("-") else ""
    whole, _, decimals = text.lstrip("-").partition(".")
    grouped = f"{int(whole):,}"
    return sign + grouped + (f".{decimals}" if decimals else "")


def _fraction(value: int | Fraction) -> str:
    fraction = Fraction(value)

    if fraction.denominator == 1:
        return str(fraction.numerator)

    return f"{fraction.numerator}/{fraction.denominator}"


def _mixed(value: int | Fraction) -> str:
    fraction = Fraction(value)

    if fraction.denominator == 1 or abs(fraction) < 1:
        return _fraction(fraction)

    sign = "-" if fraction < 0 else ""
    whole, remainder = divmod(abs(fraction.numerator), fraction.denominator)
    return f"{sign}{whole} {remainder}/{fraction.denominator}"


def _standard_form(value: Any, figures: int) -> str:
    """Standard form, A × 10ⁿ with 1 <= A < 10, to ``figures`` s.f."""

    rounded = Fraction(round_sf(value, figures))

    if rounded == 0:
        raise EvaluationFailed("0 has no standard form")

    power = decimal_exponent(rounded)
    mantissa = rounded / Fraction(10) ** power
    return powers_as_superscripts(f"{_fixed(mantissa, figures - 1)} × 10^{power}")
