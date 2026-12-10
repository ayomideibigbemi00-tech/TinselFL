"""Generated examples and questions: JSS3 factorisation, formulae and
simultaneous equations."""

from __future__ import annotations

import random
import re
from fractions import Fraction
from math import gcd

from ..qlib import Problem, both, build, commas, dstr, linear, simple

LETTERS = "abcdkmnpqrstxy"


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _bracket(coefficient: int, letter: str, constant: int) -> str:
    """(2x + 3), (x - 4), (3 + c) when the letter part is a number."""

    return f"({linear([(coefficient, letter), (constant, '')])})"


def _p(value: int) -> str:
    return f"({value})" if value < 0 else str(value)


def _times(k: int, v: int) -> str:
    return _p(v) if k == 1 else f"{k} × {_p(v)}"


def _form(text: str) -> tuple:
    """Brackets in any order count as the same answer: (2p - 1)(2p + 5) is
    (2p + 5)(2p - 1)."""

    brackets = re.findall(r"\([^()]*\)²?", text)
    rest = re.sub(r"\([^()]*\)²?", "", text)
    return rest, tuple(sorted(brackets))


def _distinct(answer: str, candidates: list[str], count: int = 3) -> list[str]:
    out: list[str] = []
    seen = {_form(answer)}

    for item in candidates:
        if _form(item) not in seen:
            seen.add(_form(item))
            out.append(item)

    return out[:count]


# --------------------------------------------------------------- grouping


def factorising_grouping(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    x, y = sorted(rng.sample("abmnpqxy", 2))

    while True:
        a = 1 if level < 0.4 else r(1, 4)
        c = 1 if level < 0.7 else r(1, 3)
        p = r(1, 9) * rng.choice([1, -1])
        q = r(1, 9) * rng.choice([1, -1]) if level >= 0.2 else r(1, 9)

        if (
            abs(p) != abs(q)
            and gcd(a, abs(p)) == 1
            and gcd(c, abs(q)) == 1
            and not (a == 1 and c == 1 and level >= 0.6)
        ):
            break

    # (a x + p)(c y + q) = ac xy + aq x + pc y + pq
    expanded = linear([(a * c, x + y), (a * q, x), (p * c, y), (p * q, "")])
    answer = f"{_bracket(a, x, p)}{_bracket(c, y, q)}"
    wrong = _distinct(
        answer,
        [
            f"{_bracket(a, x, -p)}{_bracket(c, y, q)}",
            f"{_bracket(a, x, p)}{_bracket(c, y, -q)}",
            f"{_bracket(a, x, q)}{_bracket(c, y, p)}",
            f"{_bracket(a, x, -p)}{_bracket(c, y, -q)}",
            f"{_bracket(a, y, p)}{_bracket(c, x, q)}",
        ],
    )
    first = linear([(a * c, x + y), (a * q, x)])
    second = linear([(p * c, y), (p * q, "")])
    return Problem(
        f"Factorise {expanded}.",
        answer,
        [
            simple(
                "Grouping means splitting the four terms into two pairs, taking out "
                "what each pair has in common, then spotting a bracket that both "
                "parts share."
            ),
            both(
                f"Step 1: Put the first two terms together and the last two terms "
                f"together: ({first}) + ({second}).",
                f"Group the terms in pairs: ({first}) + ({second}).",
            ),
            both(
                f"Step 2: From ({first}) take out {linear([(a, x)])}, which leaves "
                f"{_bracket(c, y, q)}. From ({second}) take out {_p(p)}, which also "
                f"leaves {_bracket(c, y, q)}. This gives "
                f"{linear([(a, x)])}{_bracket(c, y, q)} "
                f"{'+' if p > 0 else '-'} {abs(p)}{_bracket(c, y, q)}.",
                f"Take out common factors: {linear([(a, x)])}{_bracket(c, y, q)} "
                f"{'+' if p > 0 else '-'} {abs(p)}{_bracket(c, y, q)}.",
            ),
            both(
                f"Step 3: Both parts have the bracket {_bracket(c, y, q)}. Take it out as "
                f"a common factor. What is left is {_bracket(a, x, p)}. So the answer is "
                f"{answer}.",
                f"The bracket {_bracket(c, y, q)} is common, so the answer is {answer}.",
            ),
            simple(f"Check: multiply out {answer} and you get {expanded} again."),
        ],
        distractors=wrong,
        title="Factorising by grouping",
    )


# ------------------------------------------------ difference of two squares


def difference_of_two_squares(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    x = rng.choice("abmnpqtxy")

    if kind == 0:
        a = r(2, 15)
        answer = f"({x} + {a})({x} - {a})"
        return Problem(
            f"Factorise {x}² - {a * a}.",
            answer,
            [
                simple(
                    "A difference of two squares is one square taken away from another, "
                    "A² - B². It always factorises as (A + B)(A - B)."
                ),
                both(
                    f"Step 1: {a * a} = {a} × {a} = {a}². So {x}² - {a * a} is the same "
                    f"as {x}² - {a}².",
                    f"{a * a} = {a}², so this is {x}² - {a}².",
                ),
                both(
                    f"Step 2: Use A² - B² = (A + B)(A - B) with A = {x} and B = {a}. "
                    f"The answer is {answer}.",
                    f"a² - b² = (a + b)(a - b): {answer}.",
                ),
                simple(
                    f"Check: ({x} + {a})({x} - {a}) = {x}² - {a}{x} + {a}{x} - {a * a}. "
                    f"The middle terms cancel, leaving {x}² - {a * a}."
                ),
            ],
            distractors=[f"({x} - {a})²", f"({x} + {a})²", f"({x} - {a * a})({x} + 1)"],
            title="Difference of two squares",
        )

    if kind == 1:
        p, q = r(2, 7), r(1, 9)

        while gcd(p, q) != 1:
            q = r(1, 9)

        y = rng.choice([v for v in "abmnpqtxy" if v != x])
        first = f"{p}{x}" if p > 1 else x
        second = f"{q}{y}" if q > 1 else y
        answer = f"({first} + {second})({first} - {second})"
        return Problem(
            f"Factorise {p * p}{x}² - {q * q if q > 1 else ''}{y}².",
            answer,
            [
                simple(
                    "A difference of two squares, A² - B², always factorises as "
                    "(A + B)(A - B). First write each term as something squared."
                ),
                both(
                    f"Step 1: {p * p}{x}² = ({first})², because {p} × {p} = {p * p}. "
                    f"And {q * q if q > 1 else ''}{y}² = ({second})²"
                    + (f", because {q} × {q} = {q * q}." if q > 1 else "."),
                    f"{p * p}{x}² = ({first})² and {q * q if q > 1 else ''}{y}² = ({second})².",
                ),
                both(
                    f"Step 2: Use A² - B² = (A + B)(A - B) with A = {first} and "
                    f"B = {second}. The answer is {answer}.",
                    f"So the answer is {answer}.",
                ),
                simple(
                    "Check: when you multiply out, the two middle terms cancel, leaving "
                    f"{p * p}{x}² - {q * q if q > 1 else ''}{y}²."
                ),
            ],
            distractors=[
                f"({first} - {second})²",
                f"({p * p}{x} + {second})({p * p}{x} - {second})",
                f"({first} + {second})²",
            ],
            title="Squares with coefficients",
        )

    if kind == 2:
        big = r(30, 99)
        small = r(big - 20, big - 2)
        product = (big + small) * (big - small)
        return Problem(
            f"Use the difference of two squares to work out {big}² - {small}².",
            product,
            [
                simple(
                    "Squaring two big numbers is slow. A² - B² = (A + B)(A - B) turns it "
                    "into one addition, one subtraction and one multiplication."
                ),
                both(
                    f"Step 1: {big}² - {small}² = ({big} + {small})({big} - {small}).",
                    f"{big}² - {small}² = ({big} + {small})({big} - {small}).",
                ),
                simple(
                    f"Step 2: {big} + {small} = {big + small} and {big} - {small} = "
                    f"{big - small}."
                ),
                both(
                    f"Step 3: {big + small} × {big - small} = {commas(product)}.",
                    f"= {big + small} × {big - small} = {commas(product)}.",
                ),
                simple(
                    f"Check: {big}² = {commas(big * big)} and {small}² = "
                    f"{commas(small * small)}. {commas(big * big)} - "
                    f"{commas(small * small)} = {commas(product)}."
                ),
            ],
            shown=commas(product),
            title="Using it to calculate",
        )

    if kind == 3:
        k, a = r(2, 7), r(2, 9)
        answer = f"{k}({x} + {a})({x} - {a})"
        return Problem(
            f"Factorise fully {k}{x}² - {k * a * a}.",
            answer,
            [
                simple(
                    "Factorise fully means keep going until no part can be factorised "
                    "any more. Always look for a common factor first."
                ),
                both(
                    f"Step 1: Both {k}{x}² and {k * a * a} divide by {k}. Take out {k}: "
                    f"{k}({x}² - {a * a}).",
                    f"Take out the common factor {k}: {k}({x}² - {a * a}).",
                ),
                both(
                    f"Step 2: {x}² - {a * a} is a difference of two squares, because "
                    f"{a * a} = {a}². So {x}² - {a * a} = ({x} + {a})({x} - {a}).",
                    f"Then {x}² - {a * a} = ({x} + {a})({x} - {a}).",
                ),
                both(
                    f"Step 3: Keep the {k} in front. The answer is {answer}.",
                    f"Answer: {answer}.",
                ),
                simple(
                    f"Check: ({x} + {a})({x} - {a}) = {x}² - {a * a}, and "
                    f"{k} × ({x}² - {a * a}) = {k}{x}² - {k * a * a}."
                ),
            ],
            distractors=[
                f"({k}{x} + {a})({x} - {a})",
                f"{k}({x} - {a})²",
                f"({x} + {k * a})({x} - {a})",
            ],
            title="Common factor first",
        )

    n = r(2, 15)
    return Problem(
        f"Solve {x}² - {n * n} = 0. Give the positive value of {x}.",
        n,
        [
            simple(
                f"Solving means finding the value of {x} that makes the equation true."
            ),
            both(
                f"Step 1: Factorise the left side. {n * n} = {n}², so "
                f"{x}² - {n * n} = ({x} + {n})({x} - {n}) = 0.",
                f"{x}² - {n * n} = ({x} + {n})({x} - {n}) = 0.",
            ),
            simple(
                "Step 2: When two things multiply to make 0, one of them must be 0. "
                f"So {x} + {n} = 0 or {x} - {n} = 0."
            ),
            both(
                f"Step 3: So {x} = -{n} or {x} = {n}. The positive value is {n}.",
                f"So {x} = {n} or {x} = -{n}. The positive value is {n}.",
            ),
            simple(f"Check: {n}² = {n * n}, and {n * n} - {n * n} = 0."),
        ],
        title="Solving with two squares",
    )


# --------------------------------------------------------- perfect squares


def perfect_squares(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    x = rng.choice("abmnpqtxy")

    if kind == 0:
        a = r(1, 12) * rng.choice([1, -1])
        sign = "+" if a > 0 else "-"
        answer = f"({x} {sign} {abs(a)})²"
        return Problem(
            f"Factorise {x}² {sign} {2 * abs(a)}{x} + {a * a}.",
            answer,
            [
                simple(
                    "A perfect square is a bracket multiplied by itself. "
                    f"({x} + k)² = {x}² + 2k{x} + k² and ({x} - k)² = {x}² - 2k{x} + k²."
                ),
                both(
                    f"Step 1: Look at the last term. {a * a} = {abs(a)} × {abs(a)} = "
                    f"{abs(a)}², so k = {abs(a)}.",
                    f"{a * a} = {abs(a)}² and {2 * abs(a)}{x} = 2 × {x} × {abs(a)}.",
                ),
                simple(
                    f"Step 2: Check the middle term. 2 × {x} × {abs(a)} = "
                    f"{2 * abs(a)}{x}. It matches, so this is a perfect square."
                ),
                both(
                    f"Step 3: The middle sign is {sign}, so the bracket has {sign} too. "
                    f"The answer is {answer}.",
                    f"So it is a perfect square: {answer}.",
                ),
            ],
            distractors=[
                f"({x} {'-' if a > 0 else '+'} {abs(a)})²",
                f"({x} + {abs(a)})({x} - {abs(a)})",
                f"({x} {sign} {abs(a) + 1})²",
            ],
            title="Spotting a perfect square",
        )

    if kind == 1:
        a = r(2, 15)
        sign = rng.choice(["+", "-"])
        return Problem(
            f"What number must be added to {x}² {sign} {2 * a}{x} to make a perfect square?",
            a * a,
            [
                simple(
                    f"In a perfect square {x}² + 2k{x} + k², the number on its own is "
                    f"always (half the number in front of {x})²."
                ),
                both(
                    f"Step 1: The coefficient of {x} (the number in front of {x}) is "
                    f"{2 * a}. Halve it: {2 * a} ÷ 2 = {a}.",
                    f"Halve the coefficient of {x}: {2 * a} ÷ 2 = {a}.",
                ),
                both(
                    f"Step 2: Square it: {a}² = {a} × {a} = {a * a}. So add {a * a}.",
                    f"Square it: {a}² = {a * a}. Then {x}² {sign} {2 * a}{x} + {a * a} = "
                    f"({x} {sign} {a})².",
                ),
                simple(
                    f"Check: {x}² {sign} {2 * a}{x} + {a * a} = ({x} {sign} {a})², a "
                    "bracket times itself."
                ),
            ],
            title="Completing the square",
        )

    if kind == 2:
        a = r(2, 9)
        b = a * a + rng.choice([0, 0, r(1, 6), -r(1, 6)])
        square = b == a * a
        return Problem(
            f"True or false: {x}² + {2 * a}{x} + {b} is a perfect square.",
            None,
            [
                simple(
                    f"In a perfect square {x}² + 2k{x} + k², the number on its own is "
                    f"always (half the number in front of {x})²."
                ),
                both(
                    f"Step 1: Half of {2 * a} is {a}, and {a}² = {a * a}. So for a "
                    f"perfect square, the number on its own must be {a * a}.",
                    f"For a perfect square, the number term must be (half of {2 * a})² = "
                    f"{a * a}.",
                ),
                both(
                    f"Step 2: Here it is {b}"
                    + (
                        f", which equals {a * a}. So it is a perfect square: ({x} + {a})²."
                        if square
                        else f", not {a * a}. So it is not a perfect square."
                    ),
                    f"Here it is {b}, so it is {'' if square else 'not '}a perfect square.",
                ),
            ],
            truth=square,
            title="Is it a perfect square?",
        )

    if kind == 3:
        p, q = r(2, 5), r(1, 7) * rng.choice([1, -1])

        while gcd(p, abs(q)) != 1:
            q = r(1, 7) * rng.choice([1, -1])

        sign = "+" if q > 0 else "-"
        answer = f"({p}{x} {sign} {abs(q)})²"
        return Problem(
            f"Factorise {p * p}{x}² {sign} {2 * p * abs(q)}{x} + {q * q}.",
            answer,
            [
                simple(
                    "A perfect square is a bracket multiplied by itself: "
                    "(A + B)² = A² + 2AB + B². Check the first and last terms are "
                    "squares, then check the middle."
                ),
                both(
                    f"Step 1: {p * p}{x}² = ({p}{x})², because {p} × {p} = {p * p}. "
                    f"And {q * q} = {abs(q)}².",
                    f"{p * p}{x}² = ({p}{x})² and {q * q} = {abs(q)}².",
                ),
                both(
                    f"Step 2: 2 × {p}{x} × {abs(q)} = {2 * p * abs(q)}{x}. This matches "
                    "the middle term, so it is a perfect square.",
                    f"2 × {p}{x} × {abs(q)} = {2 * p * abs(q)}{x}, which matches the "
                    "middle term.",
                ),
                both(
                    f"Step 3: The middle sign is {sign}, so the answer is {answer}.",
                    f"Answer: {answer}.",
                ),
            ],
            distractors=[
                f"({p}{x} {'-' if q > 0 else '+'} {abs(q)})²",
                f"({p * p}{x} {sign} {abs(q)})²",
                f"({p}{x} + {abs(q)})({p}{x} - {abs(q)})",
            ],
            title="Perfect squares with a coefficient",
        )

    a = r(2, 12)
    return Problem(
        f"x² + kx + {a * a} is a perfect square and k is positive. What is k?",
        2 * a,
        [
            simple(
                "(x + b)² = x² + 2bx + b². The middle number is 2 × b, where b² is the "
                "number on its own."
            ),
            both(
                f"Step 1: {a * a} = {a} × {a} = {a}², so b = {a} and the square is "
                f"(x + {a})².",
                f"{a * a} = {a}², so the square is (x + {a})².",
            ),
            both(
                f"Step 2: (x + {a})² = x² + {2 * a}x + {a * a}. The middle number is "
                f"2 × {a} = {2 * a}, so k = {2 * a}.",
                f"(x + {a})² = x² + {2 * a}x + {a * a}, so k = {2 * a}.",
            ),
        ],
        title="Finding the middle term",
    )


# --------------------------------------------- quadratics with a leading term


def factorising_general_quadratics(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    x = rng.choice("abmnpqtxy")

    while True:
        p = r(2, 4 + int(level * 2))
        q = r(1, 6) * (1 if kind == 0 else rng.choice([1, -1]))
        s = r(1, 6) * (1 if kind == 0 else rng.choice([1, -1]))
        c = 1 if level < 0.6 else r(1, 3)

        # (p x + q)(c x + s), with no common factor inside each bracket
        if gcd(p, abs(q)) == 1 and gcd(c, abs(s)) == 1 and p * s + q * c != 0:
            break

    a2, b2, c2 = p * c, p * s + q * c, q * s
    expression = linear([(a2, f"{x}²"), (b2, x), (c2, "")])
    answer = f"{_bracket(p, x, q)}{_bracket(c, x, s)}"

    if kind == 4:
        return Problem(
            f"{expression} = {_bracket(p, x, q)}({linear([(c, x)])} + k). What is k?",
            s,
            [
                simple(
                    "When two brackets are multiplied, their number terms multiply to "
                    "give the number on its own in the answer."
                ),
                both(
                    f"Step 1: The number terms are {_p(q)} and k. They must multiply to "
                    f"{c2}: {_p(q)} × k = {c2}.",
                    f"The number terms multiply to {c2}: {_p(q)} × k = {c2}.",
                ),
                both(
                    f"Step 2: Divide both sides by {_p(q)}: k = {c2} ÷ {_p(q)} = {s}.",
                    f"So k = {c2} ÷ {_p(q)} = {s}.",
                ),
                both(
                    f"Check the middle term: {p} × {_p(s)} + {_p(q)} × {c} = {b2}. "
                    "That matches.",
                    f"Check the middle: {p} × {_p(s)} + {_p(q)} × {c} = {b2}.",
                ),
            ],
            title="Finding the missing number",
        )

    if kind == 1 and rng.random() < 0.5:
        return Problem(
            f"For {expression}, what is a × c (the first coefficient times the number "
            "term)?",
            a2 * c2,
            [
                simple(
                    f"In ax² + bx + c, a is the number in front of {x}², b is the number "
                    f"in front of {x}, and c is the number on its own."
                ),
                both(
                    f"Step 1: Here a = {a2} and c = {c2}.",
                    f"a = {a2} and c = {c2}.",
                ),
                both(
                    f"Step 2: a × c = {a2} × {_p(c2)} = {a2 * c2}.",
                    f"a × c = {a2 * c2}. Then find two numbers that multiply to {a2 * c2} "
                    f"and add to {b2}: {p * s} and {q * c}.",
                ),
                simple(
                    f"This number helps you split the middle term: two numbers that "
                    f"multiply to {a2 * c2} and add to {b2} are {p * s} and {q * c}."
                ),
            ],
            title="The a × c method",
        )

    wrong = _distinct(
        answer,
        [
            f"{_bracket(p, x, s)}{_bracket(c, x, q)}",
            f"{_bracket(p, x, -q)}{_bracket(c, x, -s)}",
            f"{_bracket(p, x, -q)}{_bracket(c, x, s)}",
            f"{_bracket(p, x, q)}{_bracket(c, x, -s)}",
            f"{_bracket(p, x, -s)}{_bracket(c, x, -q)}",
            f"{_bracket(p, x, s)}{_bracket(c, x, -q)}",
            f"{_bracket(p, x, -s)}{_bracket(c, x, q)}",
        ],
    )
    return Problem(
        f"Factorise {expression}.",
        answer,
        [
            simple(
                "The a × c method: multiply the first number by the last, find two "
                "numbers that multiply to that and add to the middle number, split the "
                "middle term, then group."
            ),
            both(
                f"Step 1: a × c = {a2} × {_p(c2)} = {a2 * c2}.",
                f"a × c = {a2} × {_p(c2)} = {a2 * c2}. Two numbers that multiply to "
                f"{a2 * c2} and add to {b2} are {p * s} and {q * c}.",
            ),
            simple(
                f"Step 2: Find two numbers that multiply to {a2 * c2} and add to {b2}: "
                f"{q * c} and {p * s}."
            ),
            simple(
                f"Step 3: Split the middle term: "
                f"{linear([(a2, f'{x}²'), (q * c, x), (p * s, x), (c2, '')])}."
            ),
            simple(
                f"Step 4: Take out what each pair shares: "
                f"{linear([(c, x)])}{_bracket(p, x, q)} {'+' if s > 0 else '-'} "
                f"{abs(s)}{_bracket(p, x, q)}."
            ),
            both(
                f"Step 5: The bracket {_bracket(p, x, q)} is common, so the answer is "
                f"{answer}.",
                f"Split the middle term and group: {answer}.",
            ),
        ],
        distractors=wrong,
        title="Factorising ax² + bx + c",
    )


# ---------------------------------------------------- unknown denominators


def equations_unknown_denominator(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        x, k = r(2, 12), r(2, 9)
        return Problem(
            f"Solve {x * k}/x = {k}. Give the value of x.",
            x,
            [
                simple(
                    "When x is on the bottom of a fraction, multiply both sides by x to "
                    "bring it to the top."
                ),
                both(
                    f"Step 1: Multiply both sides by x: {x * k} = {k}x.",
                    f"Multiply both sides by x: {x * k} = {k}x.",
                ),
                both(
                    f"Step 2: Divide both sides by {k}: x = {x * k} ÷ {k} = {x}.",
                    f"x = {x * k} ÷ {k} = {x}.",
                ),
                simple(f"Check: {x * k} ÷ {x} = {k}."),
            ],
            title="Unknown in the denominator",
        )

    if kind == 1:
        x, p, k = r(1, 12), r(1, 6) * rng.choice([1, -1]), r(1, 6)

        while x + p <= 0:
            x = r(1, 12)

        num = k * (x + p)
        bracket = f"x {'+' if p > 0 else '-'} {abs(p)}"
        return Problem(
            f"Solve {num}/({bracket}) = {k}. Give the value of x.",
            x,
            [
                simple(
                    "Multiply both sides by the bracket on the bottom. This clears the "
                    "fraction."
                ),
                both(
                    f"Step 1: Multiply both sides by ({bracket}): {num} = "
                    f"{k if k > 1 else ''}({bracket}).",
                    f"Multiply both sides by ({bracket}): {num} = "
                    f"{k if k > 1 else ''}({bracket}).",
                ),
                simple(
                    f"Step 2: Expand the bracket: {num} = {linear([(k, 'x'), (k * p, '')])}."
                ),
                both(
                    f"Step 3: {'Take away' if k * p > 0 else 'Add'} {abs(k * p)} on both "
                    f"sides: {linear([(k, 'x')])} = {k * x}."
                    + (f" Divide both sides by {k}: x = {x}." if k > 1 else ""),
                    f"{num} = {linear([(k, 'x'), (k * p, '')])}, so "
                    f"{linear([(k, 'x')])} = {k * x} and x = {x}.",
                ),
                simple(
                    f"Check: {x} {'+' if p > 0 else '-'} {abs(p)} = {x + p}, and "
                    f"{num} ÷ {x + p} = {k}."
                ),
            ],
            title="A bracket underneath",
        )

    if kind in (2, 3):
        while True:
            a, b = r(2, 9), r(2, 9)
            p, q = r(0, 6), r(1, 6)

            # a/(x + p) = b/(x + q)  ->  a(x + q) = b(x + p)  ->  (a - b)x = bp - aq
            if a != b and (b * p - a * q) % (a - b) == 0:
                x = (b * p - a * q) // (a - b)

                if x + p > 0 and x + q > 0 and p != q:
                    break

        left = f"x + {p}" if p else "x"
        right = f"x + {q}"
        return Problem(
            f"Solve {a}/({left}) = {b}/({right}). Give the value of x.",
            x,
            [
                simple(
                    "Cross-multiplying: if A/B = C/D, then A × D = C × B. It clears both "
                    "fractions in one go."
                ),
                both(
                    f"Step 1: Cross-multiply: {a}({right}) = {b}({left}).",
                    f"Cross-multiply: {a}({right}) = {b}({left}).",
                ),
                both(
                    f"Step 2: Expand both brackets: {linear([(a, 'x'), (a * q, '')])} = "
                    f"{linear([(b, 'x'), (b * p, '')])}.",
                    f"{a}x + {a * q} = {b}x + {b * p}.",
                ),
                both(
                    f"Step 3: Move the x terms to one side and the numbers to the other: "
                    f"{linear([(a - b, 'x')])} = {b * p - a * q}."
                    + (f" Divide by {a - b}: x = {x}." if a - b != 1 else ""),
                    f"{linear([(a - b, 'x')])} = {b * p - a * q}, so x = {x}.",
                ),
                simple(
                    f"Check: {a}/{x + p} and {b}/{x + q} are both equal to "
                    f"{Fraction(a, x + p)}."
                ),
            ],
            title="Cross-multiplying",
        )

    while True:
        n = r(2, 12)
        a, b = n * r(2, 9), n * r(2, 9)

        if a > b:
            break

    diff = (a - b) // n
    return Problem(
        f"When a number is divided into {a}, the result is {diff} more than when it is "
        f"divided into {b}. What is the number?",
        n,
        [
            simple(
                f"'A number divided into {a}' means {a} ÷ the number. Call the unknown "
                "number x."
            ),
            both(
                f"Step 1: Write the sentence as an equation: {a}/x - {b}/x = {diff}.",
                f"Let the number be x: {a}/x - {b}/x = {diff}.",
            ),
            simple(
                f"Step 2: The fractions have the same bottom, so take away the tops: "
                f"{a - b}/x = {diff}."
            ),
            both(
                f"Step 3: Multiply both sides by x, then divide by {diff}: "
                f"x = {a - b} ÷ {diff} = {n}.",
                f"{a - b}/x = {diff}, so x = {a - b} ÷ {diff} = {n}.",
            ),
            simple(
                f"Check: {a} ÷ {n} = {a // n} and {b} ÷ {n} = {b // n}. "
                f"{a // n} - {b // n} = {diff}."
            ),
        ],
        title="A word problem",
    )


# ---------------------------------------------------------- change of subject

REARRANGE = [
    (
        "P = a + b + c",
        "a",
        "a = P - b - c",
        ["a = P + b + c", "a = b + c - P", "a = P/(b + c)"],
    ),
    (
        "v = u + at",
        "t",
        "t = (v - u)/a",
        ["t = v - u - a", "t = (v + u)/a", "t = a(v - u)"],
    ),
    ("v = u + at", "u", "u = v - at", ["u = v + at", "u = at - v", "u = (v - t)/a"]),
    (
        "y = mx + c",
        "x",
        "x = (y - c)/m",
        ["x = y - c - m", "x = (y + c)/m", "x = m(y - c)"],
    ),
    (
        "y = mx + c",
        "m",
        "m = (y - c)/x",
        ["m = y - c - x", "m = (y + c)/x", "m = x(y - c)"],
    ),
    ("A = lb", "b", "b = A/l", ["b = A - l", "b = Al", "b = l/A"]),
    ("P = 2(l + b)", "l", "l = P/2 - b", ["l = P - 2b", "l = 2P - b", "l = P/2 + b"]),
    ("A = ½bh", "h", "h = 2A/b", ["h = A/(2b)", "h = 2b/A", "h = Ab/2"]),
    ("V = lbh", "h", "h = V/(lb)", ["h = Vlb", "h = V - lb", "h = lb/V"]),
    ("C = 2πr", "r", "r = C/(2π)", ["r = 2πC", "r = C - 2π", "r = 2π/C"]),
    ("A = πr²", "r", "r = √(A/π)", ["r = A/π", "r = √(Aπ)", "r = (A/π)²"]),
    ("V = πr²h", "h", "h = V/(πr²)", ["h = Vπr²", "h = V - πr²", "h = √(V/π)"]),
    (
        "I = PRT/100",
        "R",
        "R = 100I/(PT)",
        ["R = IPT/100", "R = 100PT/I", "R = I/(100PT)"],
    ),
    ("I = PRT/100", "P", "P = 100I/(RT)", ["P = IRT/100", "P = 100RT/I", "P = I - RT"]),
    (
        "F = 9C/5 + 32",
        "C",
        "C = 5(F - 32)/9",
        ["C = 9(F - 32)/5", "C = 5F/9 - 32", "C = (F + 32)5/9"],
    ),
    (
        "s = (u + v)t/2",
        "t",
        "t = 2s/(u + v)",
        ["t = s(u + v)/2", "t = 2s - u - v", "t = (u + v)/(2s)"],
    ),
    ("a = √(b + c)", "b", "b = a² - c", ["b = √a - c", "b = a² + c", "b = (a - c)²"]),
    ("E = mc²", "c", "c = √(E/m)", ["c = E/m", "c = √(Em)", "c = (E/m)²"]),
    ("y = k/x", "x", "x = k/y", ["x = ky", "x = y/k", "x = k - y"]),
    (
        "T = a + (n - 1)d",
        "n",
        "n = (T - a)/d + 1",
        ["n = (T - a)/d - 1", "n = T - a - d + 1", "n = (T + a)/d + 1"],
    ),
    ("V = ⅓πr²h", "h", "h = 3V/(πr²)", ["h = V/(3πr²)", "h = 3πr²/V", "h = 3Vπr²"]),
    (
        "A = P + PRT/100",
        "R",
        "R = 100(A - P)/(PT)",
        ["R = (A - P)/(100PT)", "R = 100(A + P)/(PT)", "R = 100A/(PT) - P"],
    ),
]


# How to rearrange each formula, one operation at a time (Simplified only).
REARRANGE_STEPS = {
    (
        "P = a + b + c",
        "a",
    ): "Take away b from both sides: P - b = a + c. Then take away "
    "c from both sides: P - b - c = a.",
    ("v = u + at", "t"): "Take away u from both sides: v - u = at. Then divide both "
    "sides by a: (v - u)/a = t.",
    ("v = u + at", "u"): "Take away at from both sides: v - at = u.",
    ("y = mx + c", "x"): "Take away c from both sides: y - c = mx. Then divide both "
    "sides by m: (y - c)/m = x.",
    ("y = mx + c", "m"): "Take away c from both sides: y - c = mx. Then divide both "
    "sides by x: (y - c)/x = m.",
    ("A = lb", "b"): "b is multiplied by l, so divide both sides by l: A/l = b.",
    ("P = 2(l + b)", "l"): "Divide both sides by 2: P/2 = l + b. Then take away b from "
    "both sides: P/2 - b = l.",
    ("A = ½bh", "h"): "Multiply both sides by 2: 2A = bh. Then divide both sides by b: "
    "2A/b = h.",
    ("V = lbh", "h"): "h is multiplied by lb, so divide both sides by lb: V/(lb) = h.",
    ("C = 2πr", "r"): "r is multiplied by 2π, so divide both sides by 2π: C/(2π) = r.",
    ("A = πr²", "r"): "Divide both sides by π: A/π = r². Then take the square root of "
    "both sides: √(A/π) = r.",
    ("V = πr²h", "h"): "h is multiplied by πr², so divide both sides by πr²: "
    "V/(πr²) = h.",
    ("I = PRT/100", "R"): "Multiply both sides by 100: 100I = PRT. Then divide both "
    "sides by PT: 100I/(PT) = R.",
    ("I = PRT/100", "P"): "Multiply both sides by 100: 100I = PRT. Then divide both "
    "sides by RT: 100I/(RT) = P.",
    (
        "F = 9C/5 + 32",
        "C",
    ): "Take away 32 from both sides: F - 32 = 9C/5. Multiply both "
    "sides by 5: 5(F - 32) = 9C. Then divide both sides by 9: 5(F - 32)/9 = C.",
    (
        "s = (u + v)t/2",
        "t",
    ): "Multiply both sides by 2: 2s = (u + v)t. Then divide both "
    "sides by (u + v): 2s/(u + v) = t.",
    (
        "a = √(b + c)",
        "b",
    ): "Square both sides to undo the square root: a² = b + c. Then "
    "take away c from both sides: a² - c = b.",
    ("E = mc²", "c"): "Divide both sides by m: E/m = c². Then take the square root of "
    "both sides: √(E/m) = c.",
    ("y = k/x", "x"): "Multiply both sides by x: xy = k. Then divide both sides by y: "
    "x = k/y.",
    ("T = a + (n - 1)d", "n"): "Take away a from both sides: T - a = (n - 1)d. Divide "
    "both sides by d: (T - a)/d = n - 1. Then add 1 to both sides: (T - a)/d + 1 = n.",
    (
        "V = ⅓πr²h",
        "h",
    ): "Multiply both sides by 3: 3V = πr²h. Then divide both sides by "
    "πr²: 3V/(πr²) = h.",
    ("A = P + PRT/100", "R"): "Take away P from both sides: A - P = PRT/100. Multiply "
    "both sides by 100: 100(A - P) = PRT. Then divide both sides by PT: "
    "100(A - P)/(PT) = R.",
}


def change_of_subject(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.6:
        pool = REARRANGE[: 6 + int(level * 27)]
        formula, letter, answer, wrong = rng.choice(pool)
        return Problem(
            f"Make {letter} the subject of {formula}.",
            answer,
            [
                simple(
                    f"The subject is the letter on its own on one side of the = sign. "
                    f"To make {letter} the subject, get {letter} on its own."
                ),
                both(
                    f"Step 1: Look at what is being done to {letter}. Undo each "
                    "operation in reverse order, last one first. Whatever you do to one "
                    "side, do to the other side too.",
                    f"Undo the operations around {letter} in reverse order, doing the "
                    "same to both sides.",
                ),
                simple(f"Step 2: {REARRANGE_STEPS[(formula, letter)]}"),
                both(f"Step 3: Write {letter} first: {answer}.", f"Result: {answer}."),
            ],
            distractors=wrong,
            title="Changing the subject",
        )

    kind = rng.choice(["vuat", "ymxc", "prt", "temp", "area"])

    if kind == "vuat":
        u, a, t = r(0, 20), r(2, 10), r(2, 12)
        v = u + a * t
        return Problem(
            f"Using v = u + at, find t when v = {v}, u = {u} and a = {a}.",
            t,
            [
                simple(
                    "First rearrange the formula so t is on its own, then put in "
                    "the numbers."
                ),
                both(
                    "Step 1: Take away u from both sides, then divide both sides by a: "
                    "t = (v - u)/a.",
                    "t = (v - u)/a.",
                ),
                both(
                    f"Step 2: Put in the numbers: t = ({v} - {u}) ÷ {a} = {v - u} ÷ {a} "
                    f"= {t}.",
                    f"t = ({v} - {u}) ÷ {a} = {v - u} ÷ {a} = {t}.",
                ),
                simple(f"Check: {u} + {a} × {t} = {u} + {a * t} = {v}."),
            ],
            title="Rearrange, then substitute",
        )

    if kind == "ymxc":
        m, x = r(2, 9), r(-6, 12)
        c = r(-20, 20)
        y = m * x + c
        return Problem(
            f"Using y = mx + c, find x when y = {y}, m = {m} and c = {c}.",
            x,
            [
                simple(
                    "First rearrange the formula so x is on its own, then put in "
                    "the numbers."
                ),
                both(
                    "Step 1: Take away c from both sides, then divide both sides by m: "
                    "x = (y - c)/m.",
                    "x = (y - c)/m.",
                ),
                both(
                    f"Step 2: Put in the numbers: x = ({y} - {_p(c)}) ÷ {m} = {y - c} ÷ "
                    f"{m} = {x}.",
                    f"x = ({y} - ({c})) ÷ {m} = {y - c} ÷ {m} = {x}.",
                ),
                simple(
                    f"Check: {m} × {_p(x)} {'+' if c >= 0 else '-'} {abs(c)} = {y}."
                ),
            ],
            title="Rearrange, then substitute",
        )

    if kind == "prt":
        p = r(2, 40) * 5000
        rate = r(2, 20)
        t = r(2, 6)
        interest = Fraction(p * rate * t, 100)
        return Problem(
            f"Using I = PRT/100, find R when I = {commas(int(interest))}, "
            f"P = {commas(p)} and T = {t}.",
            rate,
            [
                simple(
                    "First rearrange the formula so R is on its own, then put in "
                    "the numbers."
                ),
                both(
                    "Step 1: Multiply both sides by 100, then divide both sides by PT: "
                    "R = 100I/(PT).",
                    "R = 100I/(PT).",
                ),
                both(
                    f"Step 2: Put in the numbers: R = 100 × {commas(int(interest))} ÷ "
                    f"({commas(p)} × {t}) = {commas(100 * int(interest))} ÷ "
                    f"{commas(p * t)} = {rate}.",
                    f"R = 100 × {commas(int(interest))} ÷ ({commas(p)} × {t}) = {rate}.",
                ),
                simple(
                    f"Check: {commas(p)} × {rate} × {t} ÷ 100 = {commas(int(interest))}."
                ),
            ],
            title="Rearrange, then substitute",
        )

    if kind == "temp":
        c = r(-4, 20) * 5
        f = 9 * c // 5 + 32
        return Problem(
            f"Using F = 9C/5 + 32, find C when F = {f}.",
            c,
            [
                simple(
                    "First rearrange the formula so C is on its own, then put in "
                    "the numbers."
                ),
                both(
                    "Step 1: Take away 32 from both sides, multiply both sides by 5, "
                    "then divide both sides by 9: C = 5(F - 32)/9.",
                    "C = 5(F - 32)/9.",
                ),
                both(
                    f"Step 2: C = 5 × ({f} - 32) ÷ 9 = 5 × {_p(f - 32)} ÷ 9 = "
                    f"{5 * (f - 32)} ÷ 9 = {c}.",
                    f"C = 5 × ({f} - 32) ÷ 9 = 5 × {f - 32} ÷ 9 = {c}.",
                ),
                simple(f"Check: 9 × {_p(c)} ÷ 5 + 32 = {9 * c // 5} + 32 = {f}."),
            ],
            title="Rearrange, then substitute",
        )

    b, h = r(2, 20), r(2, 20)
    area = Fraction(b * h, 2)
    return Problem(
        f"Using A = ½bh, find h when A = {dstr(area)} and b = {b}.",
        h,
        [
            simple(
                "First rearrange the formula so h is on its own, then put in the "
                "numbers."
            ),
            both(
                "Step 1: Multiply both sides by 2, then divide both sides by b: h = 2A/b.",
                "h = 2A/b.",
            ),
            both(
                f"Step 2: h = 2 × {dstr(area)} ÷ {b} = {b * h} ÷ {b} = {h}.",
                f"h = 2 × {dstr(area)} ÷ {b} = {b * h} ÷ {b} = {h}.",
            ),
            simple(f"Check: ½ × {b} × {h} = {dstr(area)}."),
        ],
        title="Rearrange, then substitute",
    )


# ------------------------------------------------------ simultaneous equations


def _eq(a: int, b: int, c: int, x: str = "x", y: str = "y") -> str:
    return f"{linear([(a, x), (b, y)])} = {c}"


def simultaneous_elimination(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    x, y = r(-5, 10), r(-5, 10)
    kind = min(4, int(level * 5))

    while True:
        if kind == 0:
            a1, b1, a2, b2 = 1, 1, 1, -1
        elif kind == 1:
            a1, b1 = r(1, 5), r(1, 4)
            a2, b2 = r(1, 5), b1
        elif kind == 2:
            a1, b1 = r(1, 4), r(2, 4)
            a2, b2 = a1 * r(2, 3) - r(0, 1), r(-4, 4)
        else:
            a1, b1, a2, b2 = r(2, 6), r(-5, 5), r(2, 6), r(-5, 5)

        if a1 * b2 - a2 * b1 != 0 and 0 not in (b1, b2) and (a1, b1) != (a2, b2):
            break

    c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
    ask = rng.choice(["x", "y"])
    answer = x if ask == "x" else y

    if b1 == b2:
        why = (
            f"Both equations have {linear([(b1, 'y')])}. Taking one equation away from "
            "the other makes the y terms cancel."
        )
        first = f"Subtract the equations: {linear([(a1 - a2, 'x')])} = {c1 - c2}, so x = {x}."
    elif b1 == -b2:
        why = (
            f"One equation has {linear([(b1, 'y')])} and the other has "
            f"{linear([(b2, 'y')])}. Adding the equations makes the y terms cancel."
        )
        first = (
            f"Add the equations: {linear([(a1 + a2, 'x')])} = {c1 + c2}, so x = {x}."
        )
    else:
        m1, m2 = abs(b2), abs(b1)
        why = (
            f"The y terms are {linear([(b1, 'y')])} and {linear([(b2, 'y')])}. First "
            "multiply so they become the same size, then they can cancel."
        )
        same = b1 * m1 == b2 * m2
        coefficient = a1 * m1 - a2 * m2 if same else a1 * m1 + a2 * m2
        total = c1 * m1 - c2 * m2 if same else c1 * m1 + c2 * m2
        first = (
            f"Multiply the first equation by {m1} and the second by {m2}: "
            f"{_eq(a1 * m1, b1 * m1, c1 * m1)} and {_eq(a2 * m2, b2 * m2, c2 * m2)}. "
            f"{'Subtract' if same else 'Add'} them: {linear([(coefficient, 'x')])} = "
            f"{total}, so x = {x}."
        )

    check = f"{_times(a2, x)} {'+' if b2 > 0 else '-'} {_times(abs(b2), y)} = {c2}"

    return Problem(
        f"Solve {_eq(a1, b1, c1)} and {_eq(a2, b2, c2)}. What is {ask}?",
        answer,
        [
            simple(
                "Elimination means adding or taking away the two equations so that one "
                "letter disappears. Then you can solve for the other letter."
            ),
            simple(f"Step 1: {why}"),
            both(f"Step 2: {first}", first),
            both(
                f"Step 3: Put x = {x} into {_eq(a1, b1, c1)}: {_times(a1, x)} "
                f"{'+' if b1 > 0 else '-'} {linear([(abs(b1), 'y')])} = {c1}. So "
                f"{linear([(b1, 'y')])} = {c1 - a1 * x}"
                + ("." if b1 == 1 else f". Divide by {b1}: y = {y}."),
                f"Put x = {x} into {_eq(a1, b1, c1)}: {linear([(b1, 'y')])} = "
                f"{c1 - a1 * x}" + ("." if b1 == 1 else f", so y = {y}."),
            ),
            f"Check in the second: {check}. ✓",
        ],
        title="Solving by elimination",
    )


def simultaneous_substitution(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    x, y = r(-4, 10), r(-4, 10)
    kind = min(3, int(level * 4))

    if kind == 0:
        while y == x:
            y = r(-4, 10)

        c = y - x
        a, b = r(1, 4), r(1, 3)
        total = a * x + b * y
        sub = f"y = x {'+' if c >= 0 else '-'} {abs(c)}"
        return Problem(
            f"Solve {sub} and {_eq(a, b, total)}. What is x?",
            x,
            [
                simple(
                    "Substitution means putting what a letter equals in its place. Then "
                    "you have one equation with only one letter."
                ),
                both(
                    f"Step 1: The first equation says what y is. Put (x "
                    f"{'+' if c >= 0 else '-'} {abs(c)}) in place of y in the second: "
                    f"{linear([(a, 'x')])} + {b if b > 1 else ''}(x "
                    f"{'+' if c >= 0 else '-'} {abs(c)}) = {total}.",
                    f"Substitute: {linear([(a, 'x')])} + {b if b > 1 else ''}(x "
                    f"{'+' if c >= 0 else '-'} {abs(c)}) = {total}.",
                ),
                simple(
                    f"Step 2: Expand and collect the x terms: "
                    f"{linear([(a + b, 'x'), (b * c, '')])} = {total}."
                ),
                both(
                    f"Step 3: {'Take away' if b * c > 0 else 'Add'} {abs(b * c)} on both "
                    f"sides: {a + b}x = {total - b * c}. Divide by {a + b}: x = {x}.",
                    f"{a + b}x {'+' if b * c >= 0 else '-'} {abs(b * c)} = {total}, so "
                    f"{a + b}x = {total - b * c} and x = {x}.",
                ),
                simple(
                    f"Check: y = {_p(x)} {'+' if c >= 0 else '-'} {abs(c)} = {y}, and "
                    f"{_times(a, x)} + {_times(b, y)} = {total}."
                ),
            ],
            title="Substituting for y",
        )

    if kind == 1:
        m = r(2, 4)
        x = r(1, 8)
        y = m * x
        a, b = r(2, 5), rng.choice([-1, 1, 2])
        total = a * y + b * x
        return Problem(
            f"Solve m = {m}n and {linear([(a, 'm'), (b, 'n')])} = {total}. What is m?",
            y,
            [
                simple(
                    "Substitution means putting what a letter equals in its place. Then "
                    "you have one equation with only one letter."
                ),
                both(
                    f"Step 1: Put {m}n in place of m: {a}({m}n) {'+' if b > 0 else '-'} "
                    f"{abs(b) if abs(b) != 1 else ''}n = {total}.",
                    f"Substitute m = {m}n: {a}({m}n) {'+' if b > 0 else '-'} "
                    f"{abs(b) if abs(b) != 1 else ''}n = {total}.",
                ),
                simple(
                    f"Step 2: {a} × {m}n = {a * m}n. Collect the n terms: "
                    f"{a * m + b}n = {total}."
                ),
                both(
                    f"Step 3: Divide by {a * m + b}: n = {total} ÷ {a * m + b} = {x}. "
                    f"Then m = {m} × {x} = {y}.",
                    f"{a * m + b}n = {total}, so n = {x} and m = {m} × {x} = {y}.",
                ),
                simple(
                    f"Check: {a} × {y} {'+' if b > 0 else '-'} {_times(abs(b), x)} = "
                    f"{total}."
                ),
            ],
            title="Substituting a multiple",
        )

    if kind == 2:
        a1, b1 = 1, r(2, 4)
        a2, b2 = r(2, 4), r(-3, -1)
        c1, c2 = a1 * x + b1 * y, a2 * x + b2 * y
        ask = rng.choice(["x", "y"])
        return Problem(
            f"Solve {_eq(a1, b1, c1)} and {_eq(a2, b2, c2)}. What is {ask}?",
            x if ask == "x" else y,
            [
                simple(
                    "Make one letter the subject of one equation, then put that into "
                    "the other equation."
                ),
                both(
                    f"Step 1: Make x the subject of the first equation. Take away {b1}y "
                    f"from both sides: x = {c1} - {b1}y.",
                    f"From the first: x = {c1} - {b1}y.",
                ),
                both(
                    f"Step 2: Put ({c1} - {b1}y) in place of x in the second: "
                    f"{a2}({c1} - {b1}y) {'+' if b2 > 0 else '-'} "
                    f"{abs(b2) if abs(b2) != 1 else ''}y = {c2}.",
                    f"Substitute into the second: {a2}({c1} - {b1}y) "
                    f"{'+' if b2 > 0 else '-'} {abs(b2) if abs(b2) != 1 else ''}y = {c2}.",
                ),
                simple(
                    f"Step 3: Expand: "
                    f"{linear([(a2 * c1, ''), (-a2 * b1, 'y'), (b2, 'y')])} = {c2}. "
                    f"Collect the y terms: {linear([(a2 * c1, ''), (b2 - a2 * b1, 'y')])} "
                    f"= {c2}."
                ),
                both(
                    f"Step 4: Move {_p(a2 * c1)} to the other side: "
                    f"{linear([(b2 - a2 * b1, 'y')])} = {c2 - a2 * c1}. Divide by "
                    f"{b2 - a2 * b1}: y = {y}. Then x = {c1} - {b1} × {_p(y)} = {x}.",
                    f"{a2 * c1} - {a2 * b1 - b2}y = {c2}, so y = {y}; then x = {x}.",
                ),
                simple(
                    f"Check in the second: {_times(a2, x)} {'+' if b2 > 0 else '-'} "
                    f"{_times(abs(b2), y)} = {c2}."
                ),
            ],
            title="Making x the subject first",
        )

    m1, c1 = rng.choice([-3, -2, -1, 1, 2, 3]), r(-6, 6)
    m2 = rng.choice([-3, -2, -1, 1, 2, 3])

    while m2 == m1:
        m2 = rng.choice([-3, -2, -1, 1, 2, 3])

    x = r(-4, 6)
    y = m1 * x + c1
    c2 = y - m2 * x
    return Problem(
        f"Solve y = {linear([(m1, 'x'), (c1, '')])} and y = {linear([(m2, 'x'), (c2, '')])}. "
        "What is y?",
        y,
        [
            simple(
                "Both equations say what y equals, so the two right-hand sides must be "
                "equal to each other."
            ),
            both(
                f"Step 1: Set them equal: {linear([(m1, 'x'), (c1, '')])} = "
                f"{linear([(m2, 'x'), (c2, '')])}.",
                f"Set them equal: {linear([(m1, 'x'), (c1, '')])} = "
                f"{linear([(m2, 'x'), (c2, '')])}.",
            ),
            both(
                f"Step 2: Move the x terms to one side and the numbers to the other: "
                f"{linear([(m1 - m2, 'x')])} = {c2 - c1}."
                + (f" Divide by {m1 - m2}: x = {x}." if m1 - m2 != 1 else ""),
                f"{linear([(m1 - m2, 'x')])} = {c2 - c1}, so x = {x}.",
            ),
            both(
                f"Step 3: Put x = {x} into the first: y = {_times(m1, x)}"
                + (f" {'+' if c1 > 0 else '-'} {abs(c1)}" if c1 else "")
                + f" = {y}.",
                f"y = {_times(m1, x)}"
                + (f" {'+' if c1 > 0 else '-'} {abs(c1)}" if c1 else "")
                + f" = {y}.",
            ),
            simple(
                f"Check in the second: {_times(m2, x)}"
                + (f" {'+' if c2 > 0 else '-'} {abs(c2)}" if c2 else "")
                + f" = {y}."
            ),
        ],
        title="Two expressions for y",
    )


def simultaneous_graphical(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    x, y = r(-5, 6), r(-5, 8)
    m1 = rng.choice([-3, -2, -1, 1, 2, 3])
    m2 = rng.choice([-3, -2, -1, 1, 2, 3])

    while m2 == m1:
        m2 = rng.choice([-3, -2, -1, 1, 2, 3])

    c1, c2 = y - m1 * x, y - m2 * x
    l1 = f"y = {linear([(m1, 'x'), (c1, '')])}"
    l2 = f"y = {linear([(m2, 'x'), (c2, '')])}"

    if kind == 0:
        return Problem(
            f"Two straight lines cross at ({x}, {y}). What is the value of x in the "
            "solution of their two equations?",
            x,
            [
                simple(
                    "The solution of two equations is the pair of values that makes "
                    "both true. On a graph, that is where the two lines cross."
                ),
                "The crossing point lies on both lines, so it solves both equations.",
                both(
                    f"A point is written (x, y), so x is the first number: x = {x}.",
                    f"x = {x}.",
                ),
            ],
            title="Reading the crossing point",
        )

    if kind in (1, 2):
        wrong = _distinct(
            f"({x}, {y})",
            [
                f"({y}, {x})",
                f"({x}, {-y})",
                f"({-x}, {y})",
                f"({x + 1}, {y + 1})",
                f"(0, {c1})",
            ],
        )
        return Problem(
            f"The lines {l1} and {l2} cross at which point?",
            f"({x}, {y})",
            [
                simple(
                    "Two lines cross where they have the same y for the same x. So set "
                    "the two expressions for y equal."
                ),
                both(
                    f"Step 1: Where they cross, {linear([(m1, 'x'), (c1, '')])} = "
                    f"{linear([(m2, 'x'), (c2, '')])}.",
                    f"Where they cross, {linear([(m1, 'x'), (c1, '')])} = "
                    f"{linear([(m2, 'x'), (c2, '')])}.",
                ),
                both(
                    f"Step 2: Move the x terms to one side and the numbers to the "
                    f"other: {linear([(m1 - m2, 'x')])} = {c2 - c1}, so x = {x}.",
                    f"{linear([(m1 - m2, 'x')])} = {c2 - c1}, so x = {x} and y = {y}.",
                ),
                simple(
                    f"Step 3: Put x = {x} into {l1}: y = {y}. The lines cross at "
                    f"({x}, {y})."
                ),
            ],
            distractors=wrong,
            title="Where two lines cross",
        )

    parallel = rng.random() < 0.5
    other = c1 + r(1, 6) * rng.choice([1, -1])
    l3 = f"y = {linear([(m1 if parallel else m2, 'x'), (other, '')])}"
    return Problem(
        f"True or false: the equations {l1} and {l3} have no solution.",
        None,
        [
            simple(
                "The gradient is the number in front of x. It tells you how steep the "
                f"line is. In {l1} it is {m1}; in {l3} it is {m1 if parallel else m2}."
            ),
            "Lines with the same gradient and different intercepts are parallel and "
            "never meet."
            if parallel
            else "The gradients are different, so the lines must cross once.",
            "So there is no solution."
            if parallel
            else "So there is exactly one solution.",
        ],
        truth=parallel,
        title="Parallel lines",
    )


def simultaneous_word_problems(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a, b = r(10, 60), r(2, 40)

        while a == b:
            b = r(2, 40)

        big, small = max(a, b), min(a, b)
        ask = rng.choice(["larger", "smaller"])
        return Problem(
            f"The sum of two numbers is {big + small} and their difference is "
            f"{big - small}. What is the {ask} number?",
            big if ask == "larger" else small,
            [
                simple(
                    "Call the larger number x and the smaller number y. Write one "
                    "equation for the sum and one for the difference."
                ),
                both(
                    f"Step 1: x + y = {big + small} and x - y = {big - small}.",
                    f"x + y = {big + small} and x - y = {big - small}.",
                ),
                both(
                    f"Step 2: Add the two equations. The y terms cancel: "
                    f"2x = {2 * big}. Divide by 2: x = {big}.",
                    f"Add: 2x = {2 * big}, so x = {big}; then y = {small}.",
                ),
                simple(
                    f"Step 3: Put x = {big} into x + y = {big + small}: "
                    f"y = {big + small} - {big} = {small}."
                ),
                simple(f"Check: {big} - {small} = {big - small}."),
            ],
            title="Sum and difference",
        )

    if kind == 1:
        rice, beans = r(30, 90) * 1000, r(20, 80) * 1000
        n = r(2, 4)
        return Problem(
            f"{n} bags of rice and 1 bag of beans cost ₦{commas(n * rice + beans)}. 1 bag "
            f"of rice and 1 bag of beans cost ₦{commas(rice + beans)}. How much is a bag "
            "of rice, in naira?",
            rice,
            [
                simple(
                    "Both shopping lists have 1 bag of beans. Taking one total away "
                    "from the other removes the beans and leaves only rice."
                ),
                both(
                    f"Step 1: Take away: {n - 1} bag{'s' if n > 2 else ''} of rice cost "
                    f"₦{commas(n * rice + beans)} - ₦{commas(rice + beans)} = "
                    f"₦{commas((n - 1) * rice)}.",
                    f"Subtract: {n - 1} bag{'s' if n > 2 else ''} of rice cost "
                    f"{commas(n * rice + beans)} - {commas(rice + beans)} = "
                    f"{commas((n - 1) * rice)}.",
                ),
                both(
                    (
                        f"Step 2: Divide by {n - 1}: one bag of rice costs "
                        f"₦{commas(rice)}."
                        if n > 2
                        else f"Step 2: So one bag of rice costs ₦{commas(rice)}."
                    ),
                    f"One bag costs {commas(rice)}.",
                ),
                simple(
                    f"Check: beans cost ₦{commas(rice + beans)} - ₦{commas(rice)} = "
                    f"₦{commas(beans)}, and {n} × ₦{commas(rice)} + ₦{commas(beans)} = "
                    f"₦{commas(n * rice + beans)}."
                ),
            ],
            shown=f"₦{commas(rice)}",
            title="Two prices",
        )

    if kind == 2:
        adult, child = r(5, 20) * 100, r(1, 4) * 100

        while child >= adult:
            child = r(1, 4) * 100

        a, c = r(5, 60), r(5, 60)
        total = adult * a + child * c
        ask = rng.choice(["adult", "child"])
        return Problem(
            f"Adult tickets cost ₦{commas(adult)} and child tickets cost ₦{commas(child)}. "
            f"{a + c} tickets were sold for ₦{commas(total)}. How many {ask} tickets were "
            "sold?",
            a if ask == "adult" else c,
            [
                simple(
                    "Let a be the number of adult tickets and c the number of child "
                    "tickets. Write one equation for the number of tickets and one for "
                    "the money."
                ),
                both(
                    f"Step 1: a + c = {a + c} and {commas(adult)}a + {child}c = "
                    f"{commas(total)}.",
                    f"a + c = {a + c} and {commas(adult)}a + {child}c = {commas(total)}.",
                ),
                both(
                    f"Step 2: Multiply the first equation by {child} so the c terms "
                    f"match: {child}a + {child}c = {commas(child * (a + c))}.",
                    f"Multiply the first by {child}: {child}a + {child}c = "
                    f"{commas(child * (a + c))}.",
                ),
                both(
                    f"Step 3: Take this away from the money equation. The c terms "
                    f"cancel: {commas(adult - child)}a = "
                    f"{commas(total - child * (a + c))}. Divide by {commas(adult - child)}: "
                    f"a = {a}.",
                    f"Subtract: {adult - child}a = {commas(total - child * (a + c))}, so "
                    f"a = {a} and c = {c}.",
                ),
                simple(f"Step 4: c = {a + c} - {a} = {c}."),
                simple(
                    f"Check: {a} × ₦{commas(adult)} + {c} × ₦{commas(child)} = "
                    f"₦{commas(adult * a)} + ₦{commas(child * c)} = ₦{commas(total)}."
                ),
            ],
            title="Tickets",
        )

    if kind == 3:
        while True:
            son = r(4, 15)
            m = r(3, 5)
            years = r(2, 12)
            father = m * son
            later = Fraction(father + years, son + years)

            if later.denominator == 1 and later > 1:
                break

        k = int(later)
        return Problem(
            f"A father is {m} times as old as his son. In {years} years' time, he will be "
            f"{k} times as old. How old is the son now?",
            son,
            [
                simple(
                    "Let the son's age now be s. Write the father's age using s, then "
                    f"add {years} to both ages for the future."
                ),
                both(
                    f"Step 1: Son now = s, so father now = {m}s.",
                    f"Let the son be s, so the father is {m}s.",
                ),
                both(
                    f"Step 2: In {years} years the son will be s + {years} and the father "
                    f"{m}s + {years}. Then the father is {k} times as old: "
                    f"{m}s + {years} = {k}(s + {years}).",
                    f"{m}s + {years} = {k}(s + {years}), so {m}s + {years} = "
                    f"{k}s + {k * years}.",
                ),
                both(
                    f"Step 3: Expand: {m}s + {years} = {k}s + {k * years}. Take {k}s and "
                    f"{years} from both sides: {linear([(m - k, 's')])} = "
                    f"{k * years - years}."
                    + (f" Divide by {m - k}: s = {son}." if m - k != 1 else ""),
                    f"{linear([(m - k, 's')])} = {k * years - years}, so s = {son}.",
                ),
                simple(
                    f"Check: the father is {father} now. In {years} years the son is "
                    f"{son + years} and the father is {father + years}, and "
                    f"{k} × {son + years} = {father + years}."
                ),
            ],
            title="Ages",
        )

    while True:
        tens, units = r(1, 9), r(1, 9)

        if tens > units:
            break

    number = 10 * tens + units
    return Problem(
        f"The digits of a two-digit number add up to {tens + units}. When the digits are "
        f"reversed, the number decreases by {number - (10 * units + tens)}. What is the "
        "number?",
        number,
        [
            simple(
                "A two-digit number with tens digit t and units digit u is worth "
                "10t + u. For example, 52 = 10 × 5 + 2."
            ),
            both(
                f"Step 1: Let the tens digit be t and the units digit be u: "
                f"t + u = {tens + units}.",
                f"Let the digits be t and u: t + u = {tens + units}.",
            ),
            both(
                f"Step 2: Reversed, the number is 10u + t. So (10t + u) - (10u + t) = "
                f"{number - (10 * units + tens)}. That is 9t - 9u = 9(t - u) = "
                f"{number - (10 * units + tens)}, so t - u = "
                f"{number - (10 * units + tens)} ÷ 9 = {tens - units}.",
                f"(10t + u) - (10u + t) = {number - (10 * units + tens)}, so 9(t - u) = "
                f"{number - (10 * units + tens)} and t - u = {tens - units}.",
            ),
            both(
                f"Step 3: Add t + u = {tens + units} and t - u = {tens - units}: "
                f"2t = {2 * tens}, so t = {tens}. Then u = {tens + units} - {tens} = "
                f"{units}. The number is {number}.",
                f"So t = {tens}, u = {units}, and the number is {number}.",
            ),
            simple(
                f"Check: {number} reversed is {10 * units + tens}, and {number} - "
                f"{10 * units + tens} = {number - (10 * units + tens)}."
            ),
        ],
        title="Digits",
    )


GENERATORS = {
    "jss3_factorising_grouping": _wrap(factorising_grouping, "Factorising by grouping"),
    "jss3_difference_of_two_squares": _wrap(difference_of_two_squares, "Two squares"),
    "jss3_perfect_squares": _wrap(perfect_squares, "Perfect squares"),
    "jss3_factorising_general_quadratics": _wrap(
        factorising_general_quadratics, "Factorising quadratics"
    ),
    "jss3_equations_unknown_denominator": _wrap(
        equations_unknown_denominator, "Fractional equations"
    ),
    "jss3_change_of_subject": _wrap(change_of_subject, "Change of subject"),
    "jss3_simultaneous_elimination": _wrap(simultaneous_elimination, "Elimination"),
    "jss3_simultaneous_substitution": _wrap(simultaneous_substitution, "Substitution"),
    "jss3_simultaneous_graphical": _wrap(simultaneous_graphical, "Graphs"),
    "jss3_simultaneous_word_problems": _wrap(
        simultaneous_word_problems, "Word problems"
    ),
}
