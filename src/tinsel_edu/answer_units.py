"""Units in typed answers: which unit a question asks for, and what was typed.

A learner who answers "12 m/s" to "What is its speed, in m/s?" is right, and
one who answers "12 km/h" is not. Questions store the bare number, so the unit
asked for is read from the question's own words (``asked_units``) and compared
with the unit the learner typed (``unit_of``).

Prompts and answers are compared as ``grader.normalize_answer`` writes them:
lower case, single spaces and powers with a caret (cm², typed "cm^2").
"""

import re
from functools import lru_cache

# Every way each unit is written. The key names the unit; the first power of a
# length also gives its square and cube (see _with_powers).
_LENGTHS: dict[str, tuple[str, ...]] = {
    "mm": ("mm", "millimetre", "millimetres", "millimeter", "millimeters"),
    "cm": ("cm", "cms", "centimetre", "centimetres", "centimeter", "centimeters"),
    "m": ("m", "metre", "metres", "meter", "meters"),
    "km": ("km", "kms", "kilometre", "kilometres", "kilometer", "kilometers"),
    "unit": ("unit", "units"),
}

_OTHER_UNITS: dict[str, tuple[str, ...]] = {
    "nmi": ("nautical mile", "nautical miles", "nmi", "nm"),
    "degree": ("°", "degree", "degrees", "deg", "degs"),
    "celsius": ("°c", "° c", "degrees celsius", "degree celsius", "celsius"),
    "percent": ("%", "percent", "per cent"),
    "naira": ("naira", "₦", "ngn", "n", "#"),
    "kobo": ("kobo", "k"),
    "pound": ("pounds", "pound", "£"),
    "dollar": ("dollars", "dollar", "$"),
    "cfa": ("cfa francs", "cfa franc", "cfa", "francs"),
    "m/s^2": (
        "m/s^2",
        "m/s2",
        "ms^-2",
        "m s^-2",
        "metres per second squared",
        "meters per second squared",
        "metres per second per second",
    ),
    "m/s": (
        "m/s",
        "ms^-1",
        "m s^-1",
        "metres per second",
        "meters per second",
        "metre per second",
        "m per s",
    ),
    "km/h": (
        "km/h",
        "km/hr",
        "kph",
        "kmh",
        "kmh^-1",
        "km h^-1",
        "kilometres per hour",
        "kilometers per hour",
        "km per hour",
    ),
    "g/cm^3": ("g/cm^3", "g/cm3", "gcm^-3", "g cm^-3", "grams per cubic centimetre"),
    "kg/m^3": ("kg/m^3", "kg/m3", "kgm^-3", "kg m^-3", "kilograms per cubic metre"),
    "kg": ("kg", "kgs", "kilogram", "kilograms", "kilogramme", "kilogrammes"),
    "g": ("g", "gram", "grams", "gramme", "grammes"),
    "tonne": ("tonne", "tonnes", "ton", "tons"),
    "ml": ("ml", "millilitre", "millilitres", "milliliter", "milliliters"),
    "litre": ("l", "litre", "litres", "liter", "liters"),
    "year": ("year", "years", "yr", "yrs", "years old"),
    "month": ("month", "months"),
    "week": ("week", "weeks", "wk", "wks"),
    "day": ("day", "days"),
    "hour": ("hour", "hours", "hr", "hrs", "h"),
    "minute": ("minute", "minutes", "min", "mins"),
    "second": ("second", "seconds", "sec", "secs", "s"),
}


def _with_powers() -> dict[str, tuple[str, ...]]:
    """Return the length units with their squares and cubes."""

    units = dict(_LENGTHS)

    for name, spellings in _LENGTHS.items():
        for power, words in (
            (2, ("square", "sq", "sq.")),
            (3, ("cubic", "cu", "cu.")),
        ):
            units[f"{name}^{power}"] = (
                *(f"{word} {spelling}" for word in words for spelling in spellings),
                *(f"{spelling}^{power}" for spelling in spellings),
                *(f"{spelling}{power}" for spelling in spellings),
            )

    return units


_SPELLINGS = {
    spelling: name
    for units in (_with_powers(), _OTHER_UNITS)
    for name, spellings in units.items()
    for spelling in spellings
}

# Signs written before the number: ₦500, N500, #500, £5, $5.
CURRENCY_PREFIXES = {
    "₦": "naira",
    "ngn": "naira",
    "n": "naira",
    "#": "naira",
    "£": "pound",
    "$": "dollar",
}

# One letter can be a unit or a variable, so in running text it only counts
# straight after a number or after words that ask for a unit.
_WORDY = [spelling for spelling in _SPELLINGS if len(spelling) > 1 or spelling in "°%₦"]


def _any_of(spellings: list[str]) -> str:
    """Return a pattern for a whole unit, longest spelling first.

    It must not run on into a longer unit ("cm" in "cm^2", "metres" in "metres
    per second") or a formula ("m" in "m = 3").
    """

    options = "|".join(
        re.escape(spelling) for spelling in sorted(spellings, key=len, reverse=True)
    )
    return rf"({options})(?![\w^/]| ?=| per (?!cent)| squared| cubed)"


# "in cm", "to the nearest km", "the number of m²", "how many litres", "what hour".
_ASKED = re.compile(
    r"\b(?:in|into|to|nearest(?: whole)?|number of"
    r"|what(?= hour)|how many(?: (?:more|whole|full|complete))?) "
    + _any_of(list(_SPELLINGS))
)
# "9n" and "2k" in a question are algebra, not naira and kobo.
_AFTER_NUMBER = re.compile(
    r"(?<=[\d)]) ?" + _any_of([s for s in _SPELLINGS if s not in {"n", "k"}])
)
_IN_WORDS = re.compile(r"(?<![\w^/])" + _any_of(_WORDY))
# "₦1,200" and "£5": the sign comes before its number.
_BEFORE_NUMBER = re.compile(r"([₦£$]) ?\d")
# "What is x?" about a variable angle, such as "x°" or "(2x + 5)°".
_VARIABLE_ANGLE = re.compile(r"[a-z)]°")
_ASKS_VARIABLE = re.compile(r"\b(?:what is|find|value of) [a-z](?![\w^²(])")

_TRIANGLE = re.compile(r"△|∠|\btriangle\b")

_COUNTED = re.compile(
    r"\bhow many (?:(?:more|whole|full|complete|different) )?([a-z]{3,})\b"
)
_SENTENCE_END = re.compile(r"(?<=[.?!]) (?!\d)")

_TIMES = frozenset({"year", "month", "week", "day", "hour", "minute", "second"})
_MASSES = frozenset({"kg", "g", "tonne"})
_CAPACITIES = frozenset({"litre", "ml"})
_MONEY = frozenset({"naira", "kobo", "pound", "dollar", "cfa"})
_LENGTH_UNITS = frozenset(_LENGTHS) | {"nmi"}
_AREAS = frozenset(f"{name}^2" for name in _LENGTHS)
_VOLUMES = frozenset(f"{name}^3" for name in _LENGTHS)

# What the question asks for, when it does not name the unit: the first of
# these words found in the asking sentence decides the kind of unit.
_QUANTITIES: tuple[tuple[re.Pattern[str], frozenset[str]], ...] = (
    (
        re.compile(
            r"\bratio\b|\bfraction\b|\bprobability\b|\bfactor\b|\bcosine\b"
            r"|\b(?:sin|cos|tan)\b|\bfor (?:what|which)\b"
        ),
        frozenset(),
    ),
    (
        re.compile(r"\bpercent(?:age)?\b|\bper cent\b|\brate per annum\b"),
        frozenset({"percent"}),
    ),
    (
        re.compile(r"\bangles?\b|\bbearing\b|\blatitude\b|\b(?:is|of|find) ∠"),
        frozenset({"degree"}),
    ),
    (re.compile(r"\bareas?\b"), _AREAS),
    (re.compile(r"\bvolumes?\b|\bcapacity\b"), _VOLUMES | _CAPACITIES),
    (re.compile(r"\bacceleration\b"), frozenset({"m/s^2"})),
    (re.compile(r"\bspeed\b|\bvelocity\b"), frozenset({"m/s", "km/h"})),
    (re.compile(r"\bdensity\b"), frozenset({"g/cm^3", "kg/m^3"})),
    (re.compile(r"\btemperature\b"), frozenset({"celsius", "degree"})),
    (re.compile(r"\bmass\b|\bweigh(?:t|s)?\b|\bheavy\b"), _MASSES),
    (re.compile(r"\bhow old\b|\bage\b"), frozenset({"year"})),
    (
        re.compile(
            r"\blengths?\b|\bperimeter\b|\bcircumference\b|\bheight\b|\bwidth\b"
            r"|\bbreadth\b|\bradius\b|\bdiameter\b|\bdistance\b|\bdepth\b"
            r"|\bhow (?:far|tall|high|wide|deep)\b"
        ),
        _LENGTH_UNITS,
    ),
    (re.compile(r"\bhow long\b"), _LENGTH_UNITS | _TIMES),
    (
        re.compile(
            r"\bcosts?\b|\bprice\b|\binterest\b|\bprofit\b|\bloss\b|\bpays?\b"
            r"|\bearns?\b|\bsalary\b|\bamount\b|\bhow much\b|\bmoney\b"
            r"|\btax\b|\bcommission\b|\bdiscount\b"
        ),
        _MONEY,
    ),
)


def _units_in(text: str) -> set[str]:
    """Return every unit written in ``text`` with a number or as a word."""

    found = {
        _SPELLINGS[match[1]]
        for pattern in (_AFTER_NUMBER, _IN_WORDS)
        for match in pattern.finditer(text)
    }
    found.update(CURRENCY_PREFIXES[match[1]] for match in _BEFORE_NUMBER.finditer(text))

    return found


def _implied_units(prompt: str) -> set[str]:
    """Work out the unit when the prompt asks for a quantity without naming it.

    "A rectangle is 4 cm by 3 cm. What is its area?" asks for cm². Only units
    the prompt already uses count, so nothing is guessed from outside it.
    """

    asking = [
        sentence
        for sentence in _SENTENCE_END.split(prompt)
        if "?" in sentence
        or re.match(r"(?:find|calculate|work out|determine|what|how)\b", sentence)
    ]
    question = asking[-1] if asking else prompt
    present = _units_in(prompt)

    for word, kind in _QUANTITIES:
        if word.search(question) is None:
            continue

        if kind in (_AREAS, _VOLUMES | _CAPACITIES):
            power = 2 if kind is _AREAS else 3
            named = present & kind
            return named or {f"{name}^{power}" for name in present & set(_LENGTHS)}

        # An angle is in degrees and an age in years, said or not.
        return set(kind) if len(kind) == 1 else present & kind

    if _VARIABLE_ANGLE.search(prompt) and _ASKS_VARIABLE.search(question):
        return {"degree"}

    # "In △PQR, p = 10 cm ... find q": a side, in the triangle's own unit.
    sides = present & _LENGTH_UNITS
    if len(sides) == 1 and _TRIANGLE.search(prompt) and _ASKS_VARIABLE.search(question):
        return sides

    # "Increase ₦1,500 by 40%": money is the only thing there is an amount of.
    amounts = present - {"percent"} - _TIMES
    return amounts if amounts <= _MONEY else set()


def _asked_by_name(prompt: str) -> set[str]:
    """Return the unit or counted thing the prompt names for its answer."""

    for sentence in reversed(_SENTENCE_END.split(prompt)):
        units = list(_ASKED.finditer(sentence))
        counted = _COUNTED.search(sentence)

        # "How many pupils are 160 cm or taller (to the nearest cm)?" counts
        # pupils; "How many nautical miles ...?" asks for a unit.
        if counted and not any(unit.start() == counted.start() for unit in units):
            return {f"count:{_singular(counted[1])}"}

        if units:
            return {_SPELLINGS[units[-1][1]]}

    return set()


@lru_cache(maxsize=1024)
def asked_units(prompt: str) -> frozenset[str]:
    """Return the unit (rarely, units) an answer to ``prompt`` may carry.

    A unit the question names for its answer ("in cm²", "to the nearest km",
    "how many litres") is the only one that counts, and the last one wins.
    Otherwise it is worked out from what the question asks for. Counted things
    ("How many pupils ...?") are returned as "count:pupil".
    """

    units = _asked_by_name(prompt) or _implied_units(prompt)

    # "By how many degrees has it risen?" in a question about °C.
    if "degree" in units and "celsius" in _units_in(prompt):
        units.add("celsius")

    return frozenset(units)


def unit_of(text: str) -> str | None:
    """Return the unit ``text`` names, "count:..." for another word, or None."""

    if text in _SPELLINGS:
        return _SPELLINGS[text]

    return f"count:{_singular(text)}" if re.fullmatch(r"[a-z]{3,}", text) else None


def _singular(word: str) -> str:
    return word.removesuffix("s")
