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


# Unit families for prompt-aware short-answer grading.
# Each entry is (prompt_pattern, suffixes, prefixes). Prompts are normalized
# with normalize_answer() first, so superscripts like cm² and m/s² appear as
# cm^2 and m/s^2. Negative lookaheads prevent "cm^2" or "m/s" from matching
# plain length units ("cm" or "m").
_UNIT_FAMILIES: tuple[tuple[re.Pattern[str], tuple[str, ...], tuple[str, ...]], ...] = (
    (
        re.compile(r"\bdegrees?\b|°|\bangles?\b|\bbearings?\b"),
        ("°", "degrees", "degree", "degs", "deg"),
        (),
    ),
    (
        re.compile(r"\bpercent(?:age)?\b|\bper\s+cent\b|%"),
        ("%", "percent", "per cent"),
        (),
    ),
    (
        re.compile(r"\bnaira\b|₦"),
        ("naira",),
        ("₦", "ngn", "n"),
    ),
    (
        re.compile(r"\bkobo\b"),
        ("kobo", "k"),
        (),
    ),
    (
        re.compile(r"\bm/s\^2\b|\bmet(?:re|er)s?\s+per\s+second\s+squared\b"),
        ("m/s^2", "m/s2", "m s^-2", "ms^-2"),
        (),
    ),
    (
        re.compile(r"\bm/s(?![\^2])\b|\bmet(?:re|er)s?\s+per\s+second\b"),
        ("m/s", "m s^-1", "ms^-1", "metres per second", "meters per second"),
        (),
    ),
    (
        re.compile(r"\bkm/h(?:r)?\b|\bkph\b|\bkilomet(?:re|er)s?\s+per\s+hour\b"),
        (
            "km/hr",
            "km/h",
            "kph",
            "km h^-1",
            "kilometres per hour",
            "kilometers per hour",
        ),
        (),
    ),
    (
        re.compile(r"\bcm\^3\b|\bcubic\s+centimet(?:re|er)s?\b|\bcu\.?\s*cm\b"),
        (
            "cubic centimetres",
            "cubic centimetre",
            "cubic centimeters",
            "cubic centimeter",
            "cubic cm",
            "cu. cm",
            "cu cm",
            "cm^3",
            "cm3",
        ),
        (),
    ),
    (
        re.compile(r"\bcm\^2\b|\bsquare\s+centimet(?:re|er)s?\b|\bsq\.?\s*cm\b"),
        (
            "square centimetres",
            "square centimetre",
            "square centimeters",
            "square centimeter",
            "square cm",
            "sq. cm",
            "sq cm",
            "cm^2",
            "cm2",
        ),
        (),
    ),
    (
        re.compile(
            r"(?<!\bsquare\s)(?<!\bcubic\s)(?<!\bsq\s)(?<!\bsq\.\s)"
            r"(?<!\bcu\s)(?<!\bcu\.\s)"
            r"(?:\bcm(?![\^23])\b|\bcentimet(?:re|er)s?(?!\s+per\b)\b)"
        ),
        ("centimetres", "centimetre", "centimeters", "centimeter", "cm"),
        (),
    ),
    (
        re.compile(r"\bm\^3\b|\bcubic\s+met(?:re|er)s?\b|\bcu\.?\s*m\b"),
        (
            "cubic metres",
            "cubic metre",
            "cubic meters",
            "cubic meter",
            "cubic m",
            "cu. m",
            "cu m",
            "m^3",
            "m3",
        ),
        (),
    ),
    (
        re.compile(r"\bm\^2\b|\bsquare\s+met(?:re|er)s?\b|\bsq\.?\s*m\b"),
        (
            "square metres",
            "square metre",
            "square meters",
            "square meter",
            "square m",
            "sq. m",
            "sq m",
            "m^2",
            "m2",
        ),
        (),
    ),
    (
        re.compile(
            r"(?<!\bsquare\s)(?<!\bcubic\s)(?<!\bsq\s)(?<!\bsq\.\s)"
            r"(?<!\bcu\s)(?<!\bcu\.\s)"
            r"(?:\b(?:in|to|into|nearest)\s+m(?![\^23/])\b"
            r"|\d\s+m(?![\^23/])\b"
            r"|\bmet(?:re|er)s?(?!\s+per\b)\b)"
        ),
        ("metres", "metre", "meters", "meter", "m"),
        (),
    ),
    (
        re.compile(r"\bkm\^2\b|\bsquare\s+kilomet(?:re|er)s?\b|\bsq\.?\s*km\b"),
        (
            "square kilometres",
            "square kilometre",
            "square kilometers",
            "square kilometer",
            "square km",
            "sq. km",
            "sq km",
            "km^2",
            "km2",
        ),
        (),
    ),
    (
        re.compile(
            r"(?<!\bsquare\s)(?<!\bcubic\s)(?<!\bsq\s)(?<!\bsq\.\s)"
            r"(?<!\bcu\s)(?<!\bcu\.\s)"
            r"(?:\bkm(?![\^23/])\b|\bkilomet(?:re|er)s?(?!\s+per\b)\b)"
        ),
        ("kilometres", "kilometre", "kilometers", "kilometer", "km"),
        (),
    ),
    (
        re.compile(r"\bmm(?![\^23])\b|\bmillimet(?:re|er)s?\b"),
        ("millimetres", "millimetre", "millimeters", "millimeter", "mm"),
        (),
    ),
    (
        re.compile(r"\bnautical\s+miles?\b|\bnmi\b"),
        ("nautical miles", "nautical mile", "nmi", "nm"),
        (),
    ),
    (
        re.compile(r"\bsquare\s+units?\b|\bunits?\^2\b"),
        ("square units", "square unit", "sq units", "sq. units", "units^2", "unit^2"),
        (),
    ),
    (
        re.compile(r"\bcubic\s+units?\b|\bunits?\^3\b"),
        ("cubic units", "cubic unit", "cu units", "cu. units", "units^3", "unit^3"),
        (),
    ),
    (
        re.compile(r"\bkilogram(?:me)?s?\b|\bkg\b"),
        ("kilogrammes", "kilogramme", "kilograms", "kilogram", "kg"),
        (),
    ),
    (
        re.compile(r"\bgram(?:me)?s?\b|\bin\s+g\b"),
        ("grammes", "gramme", "grams", "gram", "g"),
        (),
    ),
    (
        re.compile(r"\bmillilit(?:re|er)s?\b|\bml\b"),
        ("millilitres", "millilitre", "milliliters", "milliliter", "ml"),
        (),
    ),
    (
        re.compile(r"\blit(?:re|er)s?\b|\bin\s+l\b"),
        ("litres", "litre", "liters", "liter", "l"),
        (),
    ),
    (
        re.compile(r"\byears?\b"),
        ("years", "year", "yrs", "yr"),
        (),
    ),
    (
        re.compile(r"\bmonths?\b"),
        ("months", "month"),
        (),
    ),
    (
        re.compile(r"\bweeks?\b"),
        ("weeks", "week", "wks", "wk"),
        (),
    ),
    (
        re.compile(r"\bdays?\b"),
        ("days", "day"),
        (),
    ),
    (
        re.compile(r"(?<!\bper\s)\bhours?\b"),
        ("hours", "hour", "hrs", "hr", "h"),
        (),
    ),
    (
        re.compile(r"(?<!\bper\s)\bminutes?\b"),
        ("minutes", "minute", "mins", "min"),
        (),
    ),
    (
        re.compile(r"(?<!\bper\s)\bseconds?\b"),
        ("seconds", "second", "secs", "sec", "s"),
        (),
    ),
)

_TARGET_UNIT_CLAUSE = re.compile(
    r"\b(?:in|to|into|nearest)\s+[^?.!,;]+",
)


def _strip_prompt_unit(submitted: str, prompt: str) -> str | None:
    """Strip a unit from ``submitted`` if that unit is named in ``prompt``."""

    if not prompt.strip():
        return None

    normalized_prompt = normalize_answer(prompt)
    clauses = _TARGET_UNIT_CLAUSE.findall(normalized_prompt)
    # When the prompt contains an explicit target-unit clause (e.g.
    # "Convert 2 m to cm" or "Find its area in cm²"), prefer units named in
    # those target clauses so input units are not accepted as the output unit.
    target_families = [
        family
        for family in _UNIT_FAMILIES
        if any(family[0].search(clause) is not None for clause in clauses)
    ]
    families = target_families or [
        family
        for family in _UNIT_FAMILIES
        if family[0].search(normalized_prompt) is not None
    ]

    sign = ""
    unsigned = submitted
    if unsigned[:1] in ("+", "-", "\u2212"):
        sign = "-" if unsigned[0] == "\u2212" else unsigned[0]
        unsigned = unsigned[1:].lstrip()

    for _, suffixes, prefixes in families:
        for suffix in suffixes:
            if submitted.endswith(suffix):
                head = submitted[: -len(suffix)].rstrip()
                if head and (head[-1].isdigit() or head[-1] == "."):
                    return head

        for prefix in prefixes:
            if unsigned.startswith(prefix):
                tail = unsigned[len(prefix) :].lstrip()
                if tail and (tail[0].isdigit() or tail[0] in ("+", "-", "\u2212", ".")):
                    return f"{sign}{tail}"

    return None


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


def answers_match(
    submitted_answer: str,
    correct_answer: str,
    prompt: str = "",
) -> bool:
    """Compare two answers after normalization.

    Two plain numbers match when they are equal in value (so "0.50" matches
    "0.5" and "1,200" matches "1200"). When ``prompt`` is supplied and names a
    unit (e.g. "in metres", "in degrees", "in cm²"), a learner answer carrying
    that same unit is also accepted. Everything else, including fractions,
    must match as text: "2/4" does not match "1/2".
    """

    submitted = normalize_answer(submitted_answer)
    correct = normalize_answer(correct_answer)

    if submitted == correct:
        return True

    submitted_number = _as_number(submitted)
    correct_number = _as_number(correct)

    if (
        submitted_number is not None
        and correct_number is not None
        and submitted_number == correct_number
    ):
        return True

    stripped = _strip_prompt_unit(submitted, prompt)

    if stripped is None:
        return False

    if stripped == correct:
        return True

    stripped_number = _as_number(stripped)

    return (
        stripped_number is not None
        and correct_number is not None
        and stripped_number == correct_number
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

    is_correct = answers_match(
        submitted_answer,
        question.correct_answer,
        prompt=question.prompt,
    )

    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question.question_id,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        timestamp=timestamp,
    )
