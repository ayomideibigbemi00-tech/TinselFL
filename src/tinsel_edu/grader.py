"""Grade learner answers against registered question answers."""

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction

from .answer_units import CURRENCY_PREFIXES, asked_units, unit_of
from .notation import powers_as_carets
from .questions import Question
from .responses import LearnerResponse


def normalize_answer(answer: str) -> str:
    """Normalize an answer for consistent comparison.

    Powers compare the same typed with a caret or as superscripts, so
    "2^3 × 3^2" matches "2³ × 3²".
    """

    return re.sub(r"\s+", " ", powers_as_carets(answer).strip()).casefold()


# A plain number: optional sign, digits (thousands may be grouped in threes
# consistently with commas or spaces) and an optional decimal part. No
# fractions, exponents or units.
_PLAIN_NUMBER = re.compile(
    r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d{1,3}(?: \d{3})+|\d+)?(?:\.\d+)?"
)
_LEADING_ZERO_CODE = re.compile(r"[-+]?0\d+")


def _as_number(answer: str) -> Decimal | None:
    """Read a normalized answer as a plain number, or return None.

    Accepts a leading naira sign (before or after a sign), thousands separators
    (commas or spaces) and a Unicode minus sign, so "₦28,800", "28 800",
    "28800" and "28800.00" all read as the same number. Multi-digit integers
    with a leading zero (such as 3-figure bearings "090" or binary codes
    "00111") are not treated as plain numbers so exact formatting is preserved.
    """

    text = answer.replace("\u2212", "-").strip()
    sign = ""

    if text[:1] in ("+", "-"):
        sign = text[0]
        text = text[1:].lstrip()

    if text.startswith("₦"):
        text = text[1:].strip()
        if not sign and text[:1] in ("+", "-"):
            sign = text[0]
            text = text[1:].lstrip()

    text = f"{sign}{text}"

    if not any(character.isdigit() for character in text):
        return None

    if _PLAIN_NUMBER.fullmatch(text) is None:
        return None

    compact = text.replace(",", "").replace(" ", "")

    if _LEADING_ZERO_CODE.fullmatch(compact) is not None:
        return None

    try:
        return Decimal(compact)
    except InvalidOperation:
        return None


# A typed answer split into an optional currency sign, a number (or fraction,
# or mixed number) and an optional unit: "₦1,250", "12 m/s", "2 1/2 km".
_ANSWER_PARTS = re.compile(
    r"(?P<sign>[-+\u2212]?) ?(?P<currency>₦|ngn|n|#|£|\$)? ?"
    r"(?P<number>[-+\u2212]?(?:\d+ )?\d+/\d+|[-+\u2212]?[\d.][\d,. ]*)"
    r"(?P<unit>.*)"
)


def _without_unit(submitted: str, prompt: str) -> str | None:
    """Return a normalized answer's number, with its unit taken off.

    Returns None when the unit is not the one ``prompt`` asks for, so a right
    number with a wrong unit stays wrong.
    """

    parts = _ANSWER_PARTS.fullmatch(submitted)

    if parts is None:
        return None

    typed = {parts["unit"].strip().removesuffix(".")} - {""}
    units = {unit_of(unit) for unit in typed}

    if parts["currency"]:
        units.add(CURRENCY_PREFIXES[parts["currency"]])

    if units and not units <= asked_units(prompt):
        return None

    return f"{parts['sign']}{parts['number'].strip()}"


_COUNT = r"(\d+|one|two|three|four|five|six)"
_COUNT_WORDS = {
    word: number
    for number, word in enumerate(("one", "two", "three", "four", "five", "six"), 1)
}
_DECIMAL_PLACES = re.compile(rf"\b{_COUNT} (?:decimal places?\b|d\.? ?p\b)")
_SIGNIFICANT_FIGURES = re.compile(rf"\b{_COUNT} (?:significant figures?\b|s\.? ?f\b)")
# "Correct to the nearest km", but not "measured to the nearest cm" (that is
# about the question's own numbers) or "to the nearest 0.1 m" or "ten".
_NEAREST_WHOLE = re.compile(
    r"(?<!measured )(?<!recorded )(?<!given )(?<!heights )(?<!lengths )(?<!masses )"
    r"\bto the nearest (?!\d|ten|hundred|thousand|million|half|quarter)[a-z]"
)

# Rounding is the skill being tested: "Round 5.341 to 2 decimal places",
# "Using 1 significant figure for each number, estimate 41 × 14", or a bare
# sum such as "Work out 71.6 × 6.8 and give the answer correct to 1 decimal
# place". These keep needing the exact rounded answer.
_TESTS_ROUNDING = re.compile(
    r"\bround(?:ed|ing)?\b|\bestimate\b.*\bsignificant\b|\bsignificant\b.*\bestimate\b"
    r"|\b(?:work out|calculate|evaluate|find|write|express|give) "
    r"[\d.,\s()×÷*/+\u2212-]+ ?(?:,|and|correct|to|in|as)\b"
)

# The working uses a constant that is itself rounded (π, a sine, a root, a
# logarithm) or runs to fractions of a kobo (compound interest), so an answer
# rounded at the end is as good as the stored one.
_ROUGH_WORKING = re.compile(
    r"π|\bpi\b|√|\b(?:sin|cos|tan)\b|\blog(?:\b|_|[₀-₉])|\bcompound interest\b"
)
_KEPT_FIGURES = 3

# Words that say how the answer must be written.
_ASKS_FOR_FORM = re.compile(
    r"\bfractions?\b(?! \()|\b(?:lowest|simplest|simplify|mixed|improper|decimal|exact)\b"
)
_FRACTION = re.compile(r"([-+]?)(?:(\d{1,12}) )?(\d{1,12})/(\d{1,12})")
_LONGEST_NUMBER = 24


def _asked_precision(prompt: str) -> tuple[str, int] | None:
    """Return ("places" or "figures", count) if the prompt says how to round."""

    for kind, pattern in (
        ("places", _DECIMAL_PLACES),
        ("figures", _SIGNIFICANT_FIGURES),
    ):
        found = pattern.search(prompt)
        if found:
            count = found[1]
            return kind, _COUNT_WORDS.get(count) or int(count[:3])

    return ("places", 0) if _NEAREST_WHOLE.search(prompt) else None


def _places(number: Decimal) -> int:
    """Return how many decimal places ``number`` is written with."""

    return max(0, -int(number.as_tuple().exponent))


def _round(number: Decimal, places: int) -> Decimal:
    return number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _figures_to_places(number: Decimal, figures: int) -> int:
    return figures - 1 - number.adjusted()


def _is_fairly_rounded(submitted: Decimal, correct: Decimal, prompt: str) -> bool:
    """Accept a right answer that is rounded differently from the stored one.

    * If the prompt says how to round, a longer answer that rounds to the
      stored one is right (23.38 for 23.4). Rounding less finely than asked,
      or to the wrong digit, is not.
    * If it does not, and the working itself is approximate, the stored answer
      rounded to fewer decimal places is right, keeping three significant
      figures (380 or 379.9 for 379.94).
    * Never when rounding is what the question tests.
    """

    if any(len(str(number)) > _LONGEST_NUMBER for number in (submitted, correct)):
        return False

    if not submitted or not correct or _TESTS_ROUNDING.search(prompt):
        return False

    asked = _asked_precision(prompt)

    if asked is not None:
        kind, count = asked
        places = count if kind == "places" else _figures_to_places(correct, count)
        return 0 <= places < _places(submitted) and (
            _round(submitted, places) == correct
        )

    if _ROUGH_WORKING.search(prompt) is None:
        return False

    places = _places(submitted)

    return (
        places < _places(correct)
        and places >= _figures_to_places(correct, _KEPT_FIGURES)
        and _round(correct, places) == submitted
    )


def _as_fraction(text: str) -> Fraction | None:
    """Read "8/3", "-5/2" or "2 2/3", or return None."""

    parts = _FRACTION.fullmatch(text.replace("\u2212", "-"))

    if parts is None or int(parts[4]) == 0:
        return None

    value = int(parts[2] or 0) + Fraction(int(parts[3]), int(parts[4]))
    return -value if parts[1] == "-" else value


def _equals_fraction(submitted: str, correct: str, prompt: str) -> bool:
    """Accept another way of writing a fraction the prompt set no form for.

    "Find the gradient" with the answer 8/3 also takes 16/6, 2 2/3 and 2.67
    (two decimal places or more). If the prompt asks for a fraction, lowest
    terms or any other form, the answer must match as text.
    """

    value = _as_fraction(correct)

    if value is None or not prompt or _ASKS_FOR_FORM.search(prompt):
        return False

    if _as_fraction(submitted) == value:
        return True

    number = _as_number(submitted)

    if number is None or len(str(number)) > _LONGEST_NUMBER:
        return False

    if Fraction(number) == value:
        return True

    places = _places(number)
    exact = Decimal(value.numerator) / Decimal(value.denominator)
    return places >= 2 and _round(exact, places) == number


def answers_match(
    submitted_answer: str,
    correct_answer: str,
    prompt: str = "",
) -> bool:
    """Compare two answers after normalization.

    Two plain numbers match when they are equal in value (so "0.50" matches
    "0.5" and "1,200" matches "1200"). Everything else must match as text:
    "2/4" does not match "1/2".

    Pass the question's ``prompt`` to mark a typed answer as a teacher would:
    the unit the question asks for may be written after the number (a different
    unit is wrong), and a sensibly rounded number or an equal form of a fraction
    is accepted unless the question is about rounding or asks for a form.
    """

    submitted = normalize_answer(submitted_answer)
    correct = normalize_answer(correct_answer)

    if submitted == correct:
        return True

    if prompt.strip():
        prompt = normalize_answer(prompt)
        without_unit = _without_unit(submitted, prompt)

        # A wrong unit, or not a number at all.
        if without_unit is None:
            return False

        submitted = without_unit

        if submitted == correct:
            return True

    submitted_number = _as_number(submitted)
    correct_number = _as_number(correct)

    if submitted_number is not None and correct_number is not None:
        return submitted_number == correct_number or (
            bool(prompt.strip())
            and _is_fairly_rounded(submitted_number, correct_number, prompt)
        )

    return _equals_fraction(submitted, correct, prompt.strip())


def grade_response(
    question: Question,
    response_id: str,
    learner_id: str,
    submitted_answer: str,
    timestamp: int,
) -> LearnerResponse:
    """Grade an answer and return a recorded learner response."""

    if not submitted_answer.strip():
        raise ValueError("submitted_answer cannot be empty")

    if not question.correct_answer.strip():
        raise ValueError("Cannot grade a question without a correct answer")

    is_correct = answers_match(
        submitted_answer,
        question.correct_answer,
        # Options are matched as written: a choice with the wrong unit or a
        # rounded value is a different choice.
        prompt=question.prompt if question.question_type == "short_answer" else "",
    )

    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question.question_id,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        timestamp=timestamp,
    )
