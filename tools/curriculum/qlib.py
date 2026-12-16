"""Small helpers for writing generated worked examples and questions.

Generators compute every answer in Python, so a generated answer can't be
mistyped. Each helper returns plain dictionaries in the topic-file shape.
"""

from __future__ import annotations

import math
import random
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Self

LONG_NUMBER = re.compile(r"-?\d{4,}")
NO_COMMAS = "Give the number without commas."
# "... Give the number of cm³." becomes "... Give the number of cm³, without commas."
NUMBER_OF = re.compile(r"(Give the number of [^.]+)\.$")


@dataclass
class Extra:
    """Generated material for one concept."""

    examples: list[dict] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)

    def example(self, title: str, body: str, difficulty: float) -> None:
        item = {"title": title, "body": str(body).strip() + "\n"}
        regular = getattr(body, "regular", "")

        if regular:
            item["regular"] = regular.strip() + "\n"

        item["difficulty"] = round(difficulty, 2)
        item["generated"] = True
        self.examples.append(item)

    def short(
        self,
        prompt: str,
        answer: object,
        difficulty: float,
        working: Sequence[str] = (),
    ) -> None:
        text = answer if isinstance(answer, str) else fmt(answer)

        if (
            LONG_NUMBER.fullmatch(text)
            and "without commas" not in prompt
            and "digits only" not in prompt
        ):
            merged = NUMBER_OF.sub(r"\1, without commas.", prompt)
            prompt = merged if merged != prompt else f"{prompt} {NO_COMMAS}"

        self.questions.append(
            {
                "prompt": prompt,
                "type": "short_answer",
                "answer": text,
                **_working(working, text),
                "difficulty": round(difficulty, 2),
                "generated": True,
            }
        )

    def choice(
        self,
        prompt: str,
        answer: str,
        distractors: Iterable[str],
        difficulty: float,
        rng: random.Random,
        working: Sequence[str] = (),
    ) -> None:
        options = [answer]

        for item in distractors:
            if item not in options:
                options.append(item)

        if len(options) < 2:
            raise ValueError(f"No usable distractors for {prompt!r}")

        options = options[:4]
        rng.shuffle(options)
        self.questions.append(
            {
                "prompt": prompt,
                "type": "multiple_choice",
                "options": options,
                "answer": answer,
                **_working(working, answer),
                "difficulty": round(difficulty, 2),
                "generated": True,
            }
        )

    def truth(
        self,
        prompt: str,
        answer: bool,
        difficulty: float,
        working: Sequence[str] = (),
    ) -> None:
        text = "True" if answer else "False"
        self.questions.append(
            {
                "prompt": prompt,
                "type": "true_false",
                "answer": text,
                **_working(working, text),
                "difficulty": round(difficulty, 2),
                "generated": True,
            }
        )


def _steps_text(steps: Sequence[str], answer: str) -> str:
    lines = [f"{number}. {step}" for number, step in enumerate(steps, start=1)]
    return "\n".join([*lines, "", f"Answer: {answer}"])


def _working(steps: Sequence[str], answer: str) -> dict[str, str]:
    """A question's working: its numbered steps and answer, shown to the
    learner after they answer. Steps made with ``simple`` or ``both`` give a
    different Regular text too."""

    if not steps:
        return {}

    simplified = _steps_text([str(step) for step in steps], answer)
    regular = _steps_text(regular_steps(steps), answer)
    item = {"working": simplified + "\n"}

    if regular != simplified:
        item["working_regular"] = regular + "\n"

    return item


Generator = Callable[[random.Random], Extra]


def fmt(value: object) -> str:
    """Canonical text for a number: integers plainly, fractions as a/b,
    decimals without trailing zeros."""

    if isinstance(value, bool):
        raise TypeError("booleans are not numbers here")

    if isinstance(value, Fraction):
        if value.denominator == 1:
            return str(value.numerator)
        return f"{value.numerator}/{value.denominator}"

    if isinstance(value, int):
        return str(value)

    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        text = f"{value:.10f}".rstrip("0").rstrip(".")
        return "0" if text == "-0" else text

    return str(value)


def dec(value: Fraction | float, places: int) -> str:
    """Round half up to ``places`` decimal places, as taught in school."""

    exact = Fraction(str(value)) if isinstance(value, float) else Fraction(value)
    scale = 10**places
    scaled = exact * scale
    sign = -1 if scaled < 0 else 1
    rounded = Fraction(math.floor(abs(scaled) + Fraction(1, 2)) * sign, scale)

    if places == 0:
        return str(int(rounded))

    text = f"{float(rounded):.{places}f}"
    return text


def commas(value: int) -> str:
    return f"{value:,}"


def frac(value: Fraction) -> str:
    return fmt(Fraction(value))


def mixed(value: Fraction) -> str:
    value = Fraction(value)

    if value.denominator == 1 or abs(value) < 1:
        return frac(value)

    whole = int(abs(value)) * (1 if value > 0 else -1)
    rest = abs(value - whole)
    return f"{whole} {rest.numerator}/{rest.denominator}"


def spread(count: int, low: float, high: float) -> list[float]:
    """``count`` difficulties rising evenly from ``low`` to ``high``."""

    if count == 1:
        return [round(low, 2)]

    step = (high - low) / (count - 1)
    return [round(low + step * index, 2) for index in range(count)]


def pick_distinct(
    rng: random.Random, make: Callable[[], object], count: int, tries: int = 500
) -> list:
    seen: list = []

    for _ in range(tries):
        item = make()

        if item not in seen:
            seen.append(item)

        if len(seen) == count:
            return seen

    raise ValueError(f"Could only make {len(seen)} distinct items")


def near_numbers(answer: int, rng: random.Random, spread_by: Sequence[int]) -> list:
    values = []

    for step in spread_by:
        for candidate in (answer + step, answer - step):
            if candidate != answer and candidate not in values:
                values.append(candidate)

    rng.shuffle(values)
    return values


class Step(str):
    """A worked-example step whose Regular wording differs from its Simplified
    wording. The string itself is the Simplified text; ``regular`` is the
    Regular text, or None to leave the step out of Regular."""

    regular: str | None

    def __new__(cls, simplified: str, regular: str | None) -> Self:
        step = super().__new__(cls, simplified)
        step.regular = regular
        return step


def simple(text: str) -> Step:
    """A step for Simplified only: an explanation of a word or idea that a
    Regular reader already knows."""

    return Step(text, None)


def both(simplified: str, regular: str) -> Step:
    """A step said one way in Simplified and more briefly in Regular."""

    return Step(simplified, regular)


class Worked(str):
    """A worked-example body (the Simplified one) that also carries its
    Regular body, or "" when Regular is the same."""

    regular: str

    def __new__(cls, body: str, regular: str) -> Self:
        text = super().__new__(cls, body)
        text.regular = "" if regular == body else regular
        return text


def _worked_text(question: str, steps: Sequence[str], answer: str) -> str:
    lines = [question, ""]

    for number, step in enumerate(steps, start=1):
        lines.append(f"{number}. {step}")

    lines += ["", f"Answer: {answer}"]
    return "\n".join(lines)


def regular_steps(steps: Sequence[str]) -> list[str]:
    """The steps as a Regular reader sees them."""

    shown = []

    for step in steps:
        if isinstance(step, Step):
            if step.regular is not None:
                shown.append(str(step.regular))
        else:
            shown.append(str(step))

    return shown


def worked(question: str, steps: Sequence[str], answer: str) -> Worked:
    """A worked-example body: the question, numbered steps, the answer. Steps
    made with ``simple`` or ``both`` also give it a different Regular body."""

    plain = [str(step) for step in steps]
    return Worked(
        _worked_text(question, plain, answer),
        _worked_text(question, regular_steps(steps), answer),
    )


ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = [
    "_",
    "_",
    "twenty",
    "thirty",
    "forty",
    "fifty",
    "sixty",
    "seventy",
    "eighty",
    "ninety",
]
GROUPS = ["", "thousand", "million", "billion", "trillion"]


def _below_thousand(value: int) -> str:
    hundreds, rest = divmod(value, 100)
    parts = []

    if hundreds:
        parts.append(f"{ONES[hundreds]} hundred")

    if rest:
        if rest < 20:
            words = ONES[rest]
        else:
            tens, ones = divmod(rest, 10)
            words = TENS[tens] + (f"-{ONES[ones]}" if ones else "")
        parts.append(words)

    return " and ".join(parts)


def words(value: int) -> str:
    """British-style number names, as in Nigerian textbooks:
    45,207,013 -> forty-five million, two hundred and seven thousand and
    thirteen."""

    if value == 0:
        return "zero"

    groups = []
    index = 0

    while value:
        value, group = divmod(value, 1000)
        groups.append((index, group))
        index += 1

    named = [
        (index, group, _below_thousand(group) + (f" {GROUPS[index]}" if index else ""))
        for index, group in reversed(groups)
        if group
    ]
    text = ", ".join(part for _, _, part in named)
    last_index, last_group, _ = named[-1]

    if len(named) > 1 and last_index == 0 and last_group < 100:
        head = ", ".join(part for _, _, part in named[:-1])
        text = f"{head} and {named[-1][2]}"

    return text


SUPERSCRIPTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sup(value: int) -> str:
    return str(value).translate(SUPERSCRIPTS)


def levels(count: int) -> list[float]:
    """Positions 0..1 for ``count`` items, so generators can make later items
    harder (bigger numbers, more steps)."""

    if count == 1:
        return [0.0]

    return [index / (count - 1) for index in range(count)]


def ranged(
    rng: random.Random, level: float, low: tuple[int, int], high: tuple[int, int]
) -> int:
    """A random whole number whose range slides from ``low`` to ``high`` as
    ``level`` goes from 0 to 1."""

    start = round(low[0] + (high[0] - low[0]) * level)
    stop = round(low[1] + (high[1] - low[1]) * level)
    return rng.randint(min(start, stop), max(start, stop))


def dstr(value: Fraction | int) -> str:
    """Exact decimal text for a terminating fraction: 11/2 -> 5.5."""

    value = Fraction(value)
    places = 0

    while (value * 10**places).denominator != 1:
        places += 1

        if places > 12:
            raise ValueError(f"{value} is not a terminating decimal")

    if places == 0:
        return str(value.numerator)

    scaled = value * 10**places
    sign = "-" if scaled < 0 else ""
    digits = str(abs(scaled.numerator)).rjust(places + 1, "0")
    return f"{sign}{digits[:-places]}.{digits[-places:]}"


def frac_answer(value: Fraction) -> tuple[str, str]:
    """The instruction and canonical answer for a fraction result: a whole
    number, a proper fraction in lowest terms, or a mixed number."""

    value = Fraction(value)

    if value.denominator == 1:
        return "Give a whole number.", str(value.numerator)

    if abs(value) < 1:
        return "Give a fraction in lowest terms, for example 3/7.", frac(value)

    return "Give a mixed number in lowest terms, for example 2 3/4.", mixed(value)


def signed(term: int, first: bool = False) -> str:
    """Show a number as a term in a sum: ' + 3', ' - 3', or '-3' first."""

    if first:
        return str(term)

    return f" + {term}" if term >= 0 else f" - {-term}"


def linear(terms: Sequence[tuple[int, str]]) -> str:
    """Canonical text for a sum of terms like [(3, "a"), (-5, "b"), (2, "")]:
    '3a - 5b + 2'. Zero terms are left out; a coefficient of 1 is hidden."""

    parts: list[str] = []

    for coefficient, letter in terms:
        if coefficient == 0:
            continue

        size = abs(coefficient)
        body = letter if letter and size == 1 else f"{size}{letter}"

        if not parts:
            parts.append(("-" if coefficient < 0 else "") + body)
        else:
            parts.append((" - " if coefficient < 0 else " + ") + body)

    return "".join(parts) or "0"


@dataclass
class Problem:
    """One generated problem. It becomes either a worked example (with its
    steps) or a question (without them)."""

    prompt: str
    answer: object
    steps: Sequence[str]
    distractors: Sequence[object] | None = None
    shown: str | None = None
    truth: bool | None = None
    title: str | None = None


Maker = Callable[[random.Random, float], Problem]


def prompt_key(prompt: str) -> str:
    """Prompts that differ only in case, spacing or punctuation count as the
    same question."""

    return re.sub(r"[^a-z0-9²³√π₂]", "", prompt.lower())


def article(value: int | str) -> str:
    """'a' or 'an' before a number said aloud: an 8, an 11, an 18, a 7."""

    text = str(value)
    return (
        "an"
        if text[0] == "8" or text in ("11", "18") or text.startswith(("11,", "18,"))
        else "a"
    )


def _text(value: object) -> str:
    return value if isinstance(value, str) else fmt(value)


def build(
    rng: random.Random,
    maker: Maker,
    *,
    title: str,
    examples: int = 8,
    questions: int = 12,
    example_range: tuple[float, float] = (0.2, 0.9),
    question_range: tuple[float, float] = (0.15, 0.95),
    avoid: Iterable[str] = (),
) -> Extra:
    """Make worked examples and questions from one maker. The maker gets a
    level from 0 (easiest) to 1 (hardest) and should make harder problems as
    the level rises. Prompts are never repeated."""

    extra = Extra()
    seen = {prompt_key(item) for item in avoid}

    def fresh(level: float) -> Problem:
        for _ in range(300):
            problem = maker(rng, level)
            key = prompt_key(problem.prompt)

            if key not in seen:
                seen.add(key)
                return problem

        raise ValueError(f"{title}: no new problem at level {level:.2f}")

    for level, difficulty in zip(
        levels(examples), spread(examples, *example_range), strict=True
    ):
        problem = fresh(level)

        if problem.truth is not None:
            answer = "True" if problem.truth else "False"
        else:
            answer = problem.shown or _text(problem.answer)

        extra.example(
            problem.title or title,
            worked(problem.prompt, problem.steps, answer),
            difficulty,
        )

    for level, difficulty in zip(
        levels(questions), spread(questions, *question_range), strict=True
    ):
        problem = fresh(level)

        if problem.truth is not None:
            extra.truth(problem.prompt, problem.truth, difficulty, problem.steps)
        elif problem.distractors is not None:
            extra.choice(
                problem.prompt,
                _text(problem.answer),
                [_text(item) for item in problem.distractors],
                difficulty,
                rng,
                problem.steps,
            )
        else:
            extra.short(problem.prompt, problem.answer, difficulty, problem.steps)

    return extra
