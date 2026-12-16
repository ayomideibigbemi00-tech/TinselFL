"""Grade learner answers against registered question answers."""

import re
from decimal import Decimal, InvalidOperation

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


def answers_match(submitted_answer: str, correct_answer: str) -> bool:
    """Compare two answers after normalization.

    Two plain numbers match when they are equal in value (so "0.50" matches
    "0.5" and "1,200" matches "1200"). Everything else, including fractions,
    must match as text: "2/4" does not match "1/2".
    """

    submitted = normalize_answer(submitted_answer)
    correct = normalize_answer(correct_answer)

    if submitted == correct:
        return True

    submitted_number = _as_number(submitted)
    correct_number = _as_number(correct)

    return (
        submitted_number is not None
        and correct_number is not None
        and submitted_number == correct_number
    )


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

    is_correct = answers_match(submitted_answer, question.correct_answer)

    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question.question_id,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        timestamp=timestamp,
    )
