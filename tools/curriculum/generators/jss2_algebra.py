"""Generated examples and questions: JSS2 algebra, inequalities and graphs."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, both, build, commas, dstr, linear, simple


def _num(value: Fraction) -> str:
    """A decimal when it ends, otherwise a fraction: 7/2 -> 3.5, 7/3 -> 7/3."""

    d = value.denominator

    while d % 2 == 0:
        d //= 2

    while d % 5 == 0:
        d //= 5

    return dstr(value) if d == 1 else f"{value.numerator}/{value.denominator}"


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _nonzero(rng: random.Random, low: int, high: int) -> int:
    value = 0

    while value == 0:
        value = rng.randint(low, high)

    return value


def _p(value: int) -> str:
    return f"({value})" if value < 0 else str(value)


def _bracket(p: int, a: int, letter: str) -> str:
    return f"({linear([(p, letter), (a, '')])})"


# ----------------------------------------------------------- two brackets


def expanding_binomials(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xyakmnpt")

    if level < 0.3:
        p, q, a, b = 1, 1, r(1, 9), r(1, 9)
    elif level < 0.55:
        p, q = 1, 1
        a, b = r(1, 9) * rng.choice([1, -1]), -r(1, 9)
    elif level < 0.75:
        p, a = 1, _nonzero(rng, -9, 9)
        q, b = p, a
    else:
        p, q = r(2, 4), r(1, 3)
        a, b = _nonzero(rng, -7, 7), _nonzero(rng, -7, 7)

    square = (p, a) == (q, b)
    middle = p * b + q * a
    answer = linear([(p * q, f"{v}²"), (middle, v), (a * b, "")])
    wrong = [
        linear([(p * q, f"{v}²"), (-middle, v), (a * b, "")]),
        linear([(p * q, f"{v}²"), (a * b, "")]),
        linear([(p * q, f"{v}²"), (middle, v), (-a * b, "")]),
        linear([(p * q, f"{v}²"), (a + b if p * q > 1 else a * b, v), (a + b, "")]),
    ]
    shown = (
        f"{_bracket(p, a, v)}²" if square else f"{_bracket(p, a, v)}{_bracket(q, b, v)}"
    )
    steps = [
        (
            both(
                f"Squaring means multiplying the bracket by itself, so write it as "
                f"{_bracket(p, a, v)}{_bracket(p, a, v)}.",
                f"Write it as {_bracket(p, a, v)}{_bracket(p, a, v)}.",
            )
            if square
            else "Multiply each term in the first bracket by each term in the second."
        ),
        simple(
            "Use FOIL: First, Outer, Inner, Last. Keep each sign with the number "
            "after it."
        ),
        both(
            f"First: {linear([(p, v)])} × {linear([(q, v)])} = "
            f"{linear([(p * q, f'{v}²')])}.",
            f"{linear([(p, v)])} × {linear([(q, v)])} = {linear([(p * q, f'{v}²')])}; "
            f"outer and inner terms: {linear([(p * b, v)])} and {linear([(q * a, v)])}, "
            f"which add to {linear([(middle, v)])}; last terms: {a} × {b} = {a * b}.",
        ),
        simple(
            f"Outer: {linear([(p, v)])} × {_p(b)} = {linear([(p * b, v)])}. "
            f"Inner: {_p(a)} × {linear([(q, v)])} = {linear([(q * a, v)])}."
        ),
        simple(
            f"These are like terms, so collect them: {linear([(p * b, v)])} and "
            f"{linear([(q * a, v)])} make "
            + (linear([(middle, v)]) if middle else "0, so they cancel out")
            + "."
        ),
        simple(f"Last: {_p(a)} × {_p(b)} = {a * b}."),
        f"So the answer is {answer}.",
    ]

    if square:
        wrong[1] = linear([(p * q, f"{v}²"), (a * a, "")])

    return Problem(
        f"Expand {shown}.",
        answer,
        steps,
        distractors=wrong,
        title="Expanding two brackets",
    )


def factorising_common_factor(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xyakmnp")
    w = rng.choice([c for c in "bcdqrst" if c != v])

    if level < 0.3:
        k, a, b = r(2, 9), r(1, 5), r(1, 12)
        sign = rng.choice([1, -1])
        while math.gcd(a, b) != 1:
            a, b = r(1, 5), r(1, 12)
        inner = linear([(a, v), (sign * b, "")])
        answer = f"{k}({inner})"
        expr = linear([(k * a, v), (k * sign * b, "")])
        wrong = [
            f"{k}({linear([(a, v), (sign * b * k, '')])})",
            f"{k}({linear([(a, v), (-sign * b, '')])})",
            f"{k * a}({linear([(1, v), (sign * b, '')])})",
            f"{k * b}({linear([(a, v), (sign, '')])})",
        ]
        steps = [
            simple(
                "Factorising is expanding backwards. Find what every term shares and "
                "put it outside a bracket."
            ),
            f"The HCF of {k * a} and {k * b} is {k}.",
            both(
                f"Divide each term by {k}: {linear([(k * a, v)])} ÷ {k} = "
                f"{linear([(a, v)])} and {_p(k * sign * b)} ÷ {k} = {sign * b}. So {expr} = "
                f"{answer}.",
                f"Divide each term by {k}: {answer}.",
            ),
            simple(f"Check by expanding: {answer} = {expr}. ✓"),
        ]
        prompt = f"Factorise {expr}."
    elif level < 0.6:
        k, a, b = r(2, 6), r(1, 5), r(1, 9)
        while math.gcd(a, b) != 1:
            a, b = r(1, 5), r(1, 9)
        sign = rng.choice([1, -1])
        inner = linear([(a, v), (sign * b, "")])
        answer = f"{k}{v}({inner})"
        expr = linear([(k * a, f"{v}²"), (k * sign * b, v)])
        wrong = [
            f"{k}({linear([(a, f'{v}²'), (sign * b, v)])})",
            f"{v}({linear([(k * a, v), (k * sign * b, '')])})",
            f"{k}{v}({linear([(a, v), (-sign * b, '')])})",
        ]
        steps = [
            both(
                f"Numbers: the HCF of {k * a} and {k * b} is {k}. Letters: {v}² = {v} × "
                f"{v}, so both terms contain {v}. The common factor is {k}{v}.",
                f"Both terms share the number {k} and the letter {v}.",
            ),
            both(
                f"Divide each term by {k}{v}: {linear([(k * a, f'{v}²')])} ÷ {k}{v} = "
                f"{linear([(a, v)])} and {linear([(k * sign * b, v)])} ÷ {k}{v} = {sign * b}. So "
                f"{expr} = {answer}.",
                f"Take out {k}{v}: {expr} = {answer}.",
            ),
            simple(f"Check by expanding: {answer} = {expr}. ✓"),
        ]
        prompt = f"Factorise fully {expr}."
    elif level < 0.8:
        k, a, b = r(2, 6), r(1, 5), r(1, 7)
        while math.gcd(a, b) != 1 or a == b:
            a, b = r(1, 5), r(1, 7)
        answer = f"{k}{w}({linear([(a, v), (b, w)])})"
        expr = linear([(k * a, f"{v}{w}"), (k * b, f"{w}²")])
        wrong = [
            f"{k}({linear([(a, f'{v}{w}'), (b, f'{w}²')])})",
            f"{w}({linear([(k * a, v), (k * b, w)])})",
            f"{k}{w}({linear([(a, v), (b, '')])})",
        ]
        steps = [
            both(
                f"Numbers: the HCF of {k * a} and {k * b} is {k}. Letters: {w} is in "
                f"both terms, but {v} is only in the first. The common factor is "
                f"{k}{w}.",
                f"Both terms contain {k} and {w}.",
            ),
            both(
                f"Divide each term by {k}{w}: "
                f"{linear([(k * a, f'{v}{w}')])} ÷ {k}{w} = {linear([(a, v)])} and "
                f"{linear([(k * b, f'{w}²')])} ÷ {k}{w} = {linear([(b, w)])}. So "
                f"{answer}.",
                f"Take out {k}{w}: {answer}.",
            ),
            simple(f"Check by expanding: {answer} = {expr}. ✓"),
        ]
        prompt = f"Factorise fully {expr}."
    else:
        k = r(2, 5)
        a, b, c = r(1, 4), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
        while math.gcd(math.gcd(a, abs(b)), abs(c)) != 1:
            a, b, c = r(1, 4), _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
        inner = linear([(a, f"{v}²"), (b, v), (c, "")])
        answer = f"{k}{v}({inner})"
        expr = linear([(k * a, f"{v}³"), (k * b, f"{v}²"), (k * c, v)])
        wrong = [
            f"{k}({linear([(a, f'{v}³'), (b, f'{v}²'), (c, v)])})",
            f"{v}({linear([(k * a, f'{v}²'), (k * b, v), (k * c, '')])})",
            f"{k}{v}({linear([(a, f'{v}²'), (-b, v), (c, '')])})",
        ]
        steps = [
            both(
                f"Numbers: {k} divides every number, and what is left has no common "
                f"factor. Letters: every term has at least one {v}. The lowest power "
                f"is {v}, so the common factor is {k}{v}.",
                f"Every term has the number {k} and at least one {v}.",
            ),
            both(
                f"Divide each term by {k}{v}. Dividing by {v} lowers each power by 1: "
                f"{v}³ becomes {v}², {v}² becomes {v}, and {v} becomes 1. So "
                f"{answer}.",
                f"Take out {k}{v}: {answer}.",
            ),
            simple("Check by expanding the bracket: you get back the question. ✓"),
        ]
        prompt = f"Factorise fully {expr}."

    return Problem(
        prompt, answer, steps, distractors=wrong, title="Taking out a common factor"
    )


def _factor_pair(a: int, letter: str) -> str:
    return f"({linear([(1, letter), (a, '')])})"


def factorising_quadratics(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xyapmn")

    if level < 0.25:
        a, b = sorted(rng.sample(range(1, 10), 2))
    elif level < 0.5:
        a, b = sorted(rng.sample(range(1, 10), 2))
        a, b = -b, -a
    elif level < 0.7:
        a, b = r(1, 12), -r(1, 12)
        while a == -b:
            b = -r(1, 12)
    elif level < 0.85:
        k = r(2, 12)
        return Problem(
            f"Factorise {v}² - {k * k}.",
            f"{_factor_pair(k, v)}{_factor_pair(-k, v)}",
            [
                both(
                    f"{k * k} = {k} × {k} = {k}². So {v}² - {k * k} is one square take "
                    f"away another: a difference of two squares, {v}² - {k}².",
                    f"{v}² - {k * k} is a difference of two squares: {v}² - {k}².",
                ),
                (
                    f"a² - b² = (a + b)(a - b), so {v}² - {k}² = "
                    f"{_factor_pair(k, v)}{_factor_pair(-k, v)}."
                ),
                simple(
                    f"Check by expanding: {v}² - {k}{v} + {k}{v} - {k * k}. The middle "
                    f"terms cancel, leaving {v}² - {k * k}. ✓"
                ),
            ],
            distractors=[
                f"{_factor_pair(-k, v)}{_factor_pair(-k, v)}",
                f"{_factor_pair(k, v)}{_factor_pair(k, v)}",
                f"{_factor_pair(k * k, v)}{_factor_pair(-1, v)}",
            ],
            title="Difference of two squares",
        )
    else:
        a, b = r(2, 12), -r(2, 12)
        while a == -b:
            b = -r(2, 12)
        expr = linear([(1, f"{v}²"), (a + b, v), (a * b, "")])
        return Problem(
            f"{expr} = {_factor_pair(a, v)}({v} + k). What is k?",
            b,
            [
                both(
                    f"In ({v} + p)({v} + q), the two numbers p and q multiply to give "
                    f"the number on its own and add to give the number in front of "
                    f"{v}. Here they multiply to {a * b} and add to {a + b}.",
                    f"The two numbers multiply to {a * b} and add to {a + b}.",
                ),
                both(
                    f"One number is {a}. So {a} × k = {a * b}, and k = {a * b} ÷ {a} = "
                    f"{b}. Check: {a} + ({b}) = {a + b}. ✓",
                    f"{a} × k = {a * b}, so k = {b}. Check: {a} + ({b}) = {a + b}.",
                ),
            ],
            title="A missing number in a factorisation",
        )

    expr = linear([(1, f"{v}²"), (a + b, v), (a * b, "")])
    answer = f"{_factor_pair(a, v)}{_factor_pair(b, v)}"
    wrong = [
        f"{_factor_pair(-a, v)}{_factor_pair(-b, v)}",
        f"{_factor_pair(a, v)}{_factor_pair(-b, v)}",
        f"{_factor_pair(-a, v)}{_factor_pair(b, v)}",
    ]
    return Problem(
        f"Factorise {expr}.",
        answer,
        [
            both(
                f"Find two numbers that multiply to {a * b} (the number on its own) "
                f"and add to {a + b} (the number in front of {v}).",
                f"Find two numbers that multiply to {a * b} and add to {a + b}.",
            ),
            simple(
                (
                    "The product is positive, so both numbers have the same sign: "
                    + ("both positive." if a > 0 else "both negative.")
                )
                if a * b > 0
                else "The product is negative, so one number is positive and the "
                "other negative."
            ),
            both(
                f"They are {a} and {b}: {a} × {_p(b)} = {a * b} and {a} + {_p(b)} = "
                f"{a + b}. So {expr} = {answer}.",
                f"They are {a} and {b}, so {expr} = {answer}.",
            ),
            simple(f"Check by expanding {answer}: you get {expr}. ✓"),
        ],
        distractors=wrong,
        title="Factorising a quadratic",
    )


def _over(coefficient: Fraction, letter: str) -> str:
    n, d = coefficient.numerator, coefficient.denominator
    top = linear([(n, letter)])
    return top if d == 1 else f"{top}/{d}"


def algebraic_fractions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xympk")

    if level < 0.5:
        while True:
            a, b = rng.sample([2, 3, 4, 5, 6, 8, 9, 10, 12], 2)
            m = 1 if level < 0.25 else r(2, 5)
            sign = 1 if level < 0.25 else -1
            result = Fraction(m, a) + sign * Fraction(1, b)

            if (
                result > 0
                and result.denominator != 1
                and (m == 1 or math.gcd(m, a) == 1)
            ):
                break

        first = f"{v}/{a}" if m == 1 else f"{m}{v}/{a}"
        op = "+" if sign > 0 else "-"
        L = math.lcm(a, b)
        answer = _over(result, v)
        wrong = [
            _over(Fraction(m + sign, a + b), v),
            _over(Fraction(m * b + sign * a, a * b * 2), v),
            f"{v}/{L}",
        ]
        return Problem(
            f"Simplify {first} {op} {v}/{b}.",
            answer,
            [
                both(
                    f"To {'add' if sign > 0 else 'subtract'} fractions, the bottoms "
                    f"must be the same. Use the LCM of {a} and {b}, which is {L}.",
                    f"The LCM of {a} and {b} is {L}.",
                ),
                both(
                    f"Change each fraction so it has {L} at the bottom. "
                    + (
                        f"Multiply top and bottom of {first} by {L // a}: "
                        f"{linear([(m * L // a, v)])}/{L}. "
                        if L != a
                        else f"{first} already has {L} at the bottom. "
                    )
                    + (
                        f"Multiply top and bottom of {v}/{b} by {L // b}: "
                        f"{linear([(L // b, v)])}/{L}."
                        if L != b
                        else f"{v}/{b} already has {L} at the bottom."
                    ),
                    f"{first} = {linear([(m * L // a, v)])}/{L} and {v}/{b} = "
                    f"{linear([(L // b, v)])}/{L}.",
                ),
                both(
                    f"Now {'add' if sign > 0 else 'subtract'} the tops and keep the "
                    f"bottom: ({m * L // a} {op} {L // b}){v}/{L} = {answer}.",
                    f"({m * L // a} {op} {L // b}){v}/{L} = {answer}.",
                ),
            ],
            distractors=wrong,
            title="Adding algebraic fractions",
        )

    while True:
        a, b = rng.sample([2, 3, 4, 5, 6], 2)
        p, q = _nonzero(rng, -5, 5), _nonzero(rng, -5, 5)
        k = r(1, 2)
        sign = 1 if level < 0.75 else -1
        L = math.lcm(a, b)
        x_coeff = L // a * k + sign * (L // b)
        const = L // a * p + sign * (L // b) * q
        g = math.gcd(math.gcd(abs(x_coeff), abs(const)), L)

        if x_coeff > 0 and g == 1 and const != 0:
            break

    first = f"({linear([(k, v), (p, '')])})/{a}"
    second = f"({linear([(1, v), (q, '')])})/{b}"
    op = "+" if sign > 0 else "-"
    answer = f"({linear([(x_coeff, v), (const, '')])})/{L}"
    wrong = [
        f"({linear([(x_coeff, v), (L // a * p - sign * (L // b) * q, '')])})/{L}",
        f"({linear([(k + sign, v), (p + sign * q, '')])})/{a + b}"
        if k + sign
        else f"({linear([(x_coeff, v), (const + L, '')])})/{L}",
        f"({linear([(x_coeff, v), (p + sign * q, '')])})/{L}",
    ]
    return Problem(
        f"Simplify {first} {op} {second}.",
        answer,
        [
            both(
                f"The common denominator is the LCM of {a} and {b}, which is {L}.",
                f"The common denominator is {L}.",
            ),
            (
                f"Multiply the first numerator by {L // a} and the second by {L // b}: "
                f"{L // a}({linear([(k, v), (p, '')])}) {op} {L // b}"
                f"({linear([(1, v), (q, '')])})."
            ),
            simple(
                f"Expand the brackets: {linear([(L // a * k, v), (L // a * p, '')])} "
                f"and {linear([(L // b, v), (L // b * q, '')])}."
                + (
                    " The minus sign in front changes the sign of every term in the "
                    "second bracket."
                    if sign < 0
                    else ""
                )
            ),
            (
                f"Collect like terms (watch the sign in front of the second bracket): "
                f"{linear([(x_coeff, v), (const, '')])}, over {L}."
            ),
        ],
        distractors=wrong,
        title="Fractions with brackets on top",
    )


def equations_with_fractions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xympk")

    if level < 0.25:
        a, x = r(2, 9), r(-12, 15)
        while x == 0:
            x = r(-12, 15)
        x *= a
        return Problem(
            f"Solve {v}/{a} = {x // a}. Give the value of {v}.",
            x,
            [
                simple(
                    f"{v}/{a} means {v} divided by {a}. To undo dividing by {a}, "
                    f"multiply by {a}."
                ),
                f"Multiply both sides by {a}: {v} = {x // a} × {a} = {x}.",
                simple(f"Check: {x} ÷ {a} = {x // a}. ✓"),
            ],
            shown=f"{v} = {x}",
            title="An equation with a fraction",
        )

    if level < 0.5:
        a, b, c = r(2, 6), r(1, 9), r(1, 4)
        while c >= a:
            a, c = r(3, 6), r(1, 2)
        x = r(-6, 12)
        d = a * (x - b) - c * x
        return Problem(
            f"Solve {a}({v} - {b}) = {linear([(c, v), (d, '')])}. Give the value of {v}.",
            x,
            [
                both(
                    f"Expand the bracket: multiply {v} and {b} by {a}. "
                    f"{a}{v} - {a * b} = {linear([(c, v), (d, '')])}.",
                    f"Remove the bracket: {a}{v} - {a * b} = {linear([(c, v), (d, '')])}.",
                ),
                both(
                    f"Collect the {v} terms on the left and the numbers on the right. "
                    f"Take {linear([(c, v)])} from both sides and add {a * b} to both "
                    f"sides: {linear([(a - c, v)])} = {d + a * b}.",
                    f"Collect terms: {linear([(a - c, v)])} = {d + a * b}.",
                ),
                simple(
                    f"Check: {a} × ({x} - {b}) = {a * (x - b)}, and the right side "
                    f"also gives {c * x + d}. ✓"
                )
                if a - c == 1
                else both(
                    f"Divide both sides by {a - c}: {v} = {d + a * b} ÷ {a - c} = {x}.",
                    f"{v} = {x}.",
                ),
            ],
            shown=f"{v} = {x}",
            title="An equation with brackets",
        )

    if level < 0.75:
        a, b = rng.sample([2, 3, 4, 5, 6], 2)
        if a > b:
            a, b = b, a
        L = math.lcm(a, b)
        x = L * r(1, 6)
        c = Fraction(x, a) - Fraction(x, b)
        return Problem(
            f"Solve {v}/{a} - {v}/{b} = {dstr(c)}. Give the value of {v}.",
            x,
            [
                simple(
                    f"Clear the fractions first. The LCM of {a} and {b} is {L}, so "
                    f"multiply every term by {L}."
                ),
                (
                    f"Multiply every term by the LCM, {L}: {linear([(L // a, v)])} - "
                    f"{linear([(L // b, v)])} = {dstr(c * L)}."
                ),
                both(
                    f"Collect: {linear([(L // a, v)])} - {linear([(L // b, v)])} = "
                    f"{linear([(L // a - L // b, v)])}. So "
                    + (
                        f"{linear([(L // a - L // b, v)])} = {dstr(c * L)}, and "
                        f"dividing by {L // a - L // b} gives {v} = {x}."
                        if L // a - L // b != 1
                        else f"{v} = {x}."
                    ),
                    f"{linear([(L // a - L // b, v)])} = {dstr(c * L)}, so {v} = {x}.",
                ),
                simple(
                    f"Check: {x}/{a} - {x}/{b} = {x // a} - {x // b} = {dstr(c)}. ✓"
                ),
            ],
            shown=f"{v} = {x}",
            title="Clearing fractions",
        )

    while True:
        a, b = rng.sample([2, 3, 4, 5], 2)
        p, q, s = r(1, 4), r(1, 9), r(1, 9)
        t = r(1, 3)
        # (p v + q)/a = (t v + s)/b  ->  b(p v + q) = a(t v + s)
        coeff = b * p - a * t
        if coeff == 0:
            continue
        rhs = a * s - b * q
        if rhs % coeff:
            continue
        x = rhs // coeff
        if -10 <= x <= 20 and x != 0:
            break

    return Problem(
        f"Solve ({linear([(p, v), (q, '')])})/{a} = ({linear([(t, v), (s, '')])})/{b}. "
        f"Give the value of {v}.",
        x,
        [
            both(
                f"Cross-multiply: multiply both sides by {a} and by {b}. The left top "
                f"is multiplied by {b} and the right top by {a}: "
                f"{b}({linear([(p, v), (q, '')])}) = "
                f"{a}({linear([(t, v), (s, '')])}).",
                f"Cross-multiply: {b}({linear([(p, v), (q, '')])}) = "
                f"{a}({linear([(t, v), (s, '')])}).",
            ),
            both(
                f"Expand the brackets: {linear([(b * p, v), (b * q, '')])} = "
                f"{linear([(a * t, v), (a * s, '')])}.",
                f"{linear([(b * p, v), (b * q, '')])} = {linear([(a * t, v), (a * s, '')])}.",
            ),
            both(
                f"Move the {v} terms to the left and the numbers to the right: "
                f"{linear([(coeff, v)])} = {rhs}, so {v} = {x}.",
                f"{linear([(coeff, v)])} = {rhs}, so {v} = {x}.",
            ),
            simple(
                "Check by putting your answer back into both sides of the "
                "original equation: they should be equal."
            ),
        ],
        shown=f"{v} = {x}",
        title="Fractions on both sides",
    )


# ---------------------------------------------------------- inequalities


def linear_inequalities(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = rng.choice("xynk")
    op = rng.choice([">", "<", "≥", "≤"])
    flip = {">": "<", "<": ">", "≥": "≤", "≤": "≥"}
    strict = {">": "≥", "<": "≤", "≥": ">", "≤": "<"}

    if level < 0.25:
        a, b = r(1, 20), r(-10, 30)
        answer = f"{v} {op} {b - a}"
        return Problem(
            f"Solve {v} + {a} {op} {b}.",
            answer,
            [
                simple("Solve it like an equation: do the same thing to both sides."),
                f"Subtract {a} from both sides: {v} {op} {b} - {a} = {b - a}.",
            ],
            distractors=[
                f"{v} {op} {b + a}",
                f"{v} {flip[op]} {b - a}",
                f"{v} {strict[op]} {b - a}",
            ],
            title="Solving an inequality",
        )

    if level < 0.5:
        a, x, b = r(2, 9), r(-5, 12), r(1, 20)
        c = a * x - b
        answer = f"{v} {op} {x}"
        return Problem(
            f"Solve {a}{v} - {b} {op} {c}.",
            answer,
            [
                both(
                    f"Get the {v} term alone first. Add {b} to both sides: "
                    f"{a}{v} {op} {c + b}.",
                    f"Add {b} to both sides: {a}{v} {op} {c + b}.",
                ),
                both(
                    f"Divide both sides by {a}. {a} is positive, so the sign stays "
                    f"the same: {v} {op} {x}.",
                    f"Divide by {a} (positive, so the sign stays): {v} {op} {x}.",
                ),
            ],
            distractors=[
                f"{v} {flip[op]} {x}",
                f"{v} {op} {_num(Fraction(c - b, a))}",
                f"{v} {strict[op]} {x}",
            ],
            title="Solving an inequality",
        )

    if level < 0.75:
        a, x = r(2, 9), _nonzero(rng, -8, 8)
        c = -a * x
        answer = f"{v} {flip[op]} {x}"
        return Problem(
            f"Solve -{a}{v} {op} {c}.",
            answer,
            [
                both(
                    f"To get {v} alone, divide both sides by -{a}: {c} ÷ (-{a}) = {x}.",
                    f"Divide both sides by -{a}.",
                ),
                f"Dividing by a negative number reverses the sign: {v} {flip[op]} {x}.",
                simple(f"So {op} turns round to become {flip[op]}."),
            ],
            distractors=[f"{v} {op} {x}", f"{v} {flip[op]} {-x}", f"{v} {op} {-x}"],
            title="Dividing by a negative",
        )

    a, b = r(2, 7), r(1, 15)
    limit = r(10, 60)
    largest = math.floor(Fraction(limit - b, a))
    return Problem(
        f"What is the largest whole number {v} for which {a}{v} + {b} ≤ {limit} is true?",
        largest,
        [
            both(
                f"Solve the inequality first. Take {b} from both sides: {a}{v} ≤ "
                f"{limit - b}. Divide by {a}: {v} ≤ {_num(Fraction(limit - b, a))}.",
                f"{a}{v} ≤ {limit - b}, so {v} ≤ {_num(Fraction(limit - b, a))}.",
            ),
            f"The largest whole number that fits is {largest}.",
            simple(
                f"Check: {a} × {largest} + {b} = {a * largest + b}, which is ≤ "
                f"{limit}. ✓"
            ),
        ],
        title="Whole-number solutions",
    )


def inequalities_number_line(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.3:
        n = r(-9, 9)
        closed = rng.random() < 0.5
        right = rng.random() < 0.5
        op = (">" if right else "<") if not closed else ("≥" if right else "≤")
        circle = "filled" if closed else "open"
        options = [f"x > {n}", f"x ≥ {n}", f"x < {n}", f"x ≤ {n}"]
        return Problem(
            f"On a number line, which inequality is shown by {'a' if closed else 'an'} "
            f"{circle} circle at {n} with an arrow to the {'right' if right else 'left'}?",
            f"x {op} {n}",
            [
                (
                    "A filled circle means the number is included (≥ or ≤); an open "
                    "circle means it is not (> or <)."
                ),
                (
                    f"An arrow to the {'right' if right else 'left'} means "
                    f"{'greater' if right else 'less'} than."
                ),
                simple(
                    f"Here the circle is {circle}, so {n} "
                    f"{'is' if closed else 'is not'} included, and the arrow points "
                    f"{'right' if right else 'left'}. Together: x {op} {n}."
                ),
            ],
            distractors=[o for o in options if o != f"x {op} {n}"],
            title="Reading a number line",
        )

    if level < 0.6:
        low, high = r(-8, 3), r(1, 10)
        while high <= low + 1:
            high = r(1, 10)
        left = rng.choice(["<", "≤"])
        right = rng.choice(["<", "≤"])
        values = [
            n
            for n in range(low, high + 1)
            if (n > low if left == "<" else n >= low)
            and (n < high if right == "<" else n <= high)
        ]
        return Problem(
            f"How many integers satisfy {low} {left} x {right} {high}?",
            len(values),
            [
                simple(
                    "Integers are whole numbers: they can be negative, zero or "
                    "positive."
                ),
                both(
                    f"The sign < leaves its number out and ≤ lets it in. So {low} is "
                    f"{'not ' if left == '<' else ''}included and {high} is "
                    f"{'not ' if right == '<' else ''}included.",
                    f"{low} is {'not ' if left == '<' else ''}included and {high} is "
                    f"{'not ' if right == '<' else ''}included.",
                ),
                both(
                    f"List them, counting up: {', '.join(map(str, values))}. That is "
                    f"{len(values)} integers.",
                    f"The integers are {', '.join(map(str, values))}: {len(values)} of them.",
                ),
            ],
            title="Counting integers",
        )

    if level < 0.8:
        a, b, c = r(2, 6), r(1, 9), r(1, 25)
        bound = Fraction(c + b, a)
        smallest = math.floor(bound) + 1
        return Problem(
            f"What is the smallest integer that satisfies {a}x - {b} > {c}?",
            smallest,
            [
                both(
                    f"Solve it like an equation. Add {b} to both sides: {a}x > {c + b}. "
                    f"Divide by {a}: x > {_num(bound)}.",
                    f"{a}x > {c + b}, so x > {_num(bound)}.",
                ),
                both(
                    f"x must be more than {_num(bound)}"
                    + (
                        f", and > does not include {_num(bound)} itself"
                        if bound.denominator == 1
                        else ""
                    )
                    + f". The first integer above it is {smallest}.",
                    f"x must be more than that, so the smallest integer is {smallest}.",
                ),
                simple(
                    f"Check: {a} × {smallest} - {b} = {a * smallest - b}, which is "
                    f"more than {c}. ✓"
                ),
            ],
            title="The smallest integer",
        )

    a, b = r(2, 4), r(-5, 5)
    low, high = r(-15, 0), r(5, 25)
    values = [n for n in range(-50, 50) if low < a * n + b <= high]
    return Problem(
        f"How many integers x satisfy {low} < {linear([(a, 'x'), (b, '')])} ≤ {high}?",
        len(values),
        [
            simple(
                "A double inequality has three parts. Whatever you do, do it to all "
                "three parts."
            ),
            (
                f"Take {b} from each part, then divide by {a}: "
                f"{_num(Fraction(low - b, a))}"
                f" < x ≤ {_num(Fraction(high - b, a))}."
            ),
            both(
                f"List the whole numbers in that range: {', '.join(map(str, values))}. "
                f"That is {len(values)} integers.",
                f"The integers are {', '.join(map(str, values))}: {len(values)} of them.",
            ),
        ],
        title="A double inequality",
    )


# ---------------------------------------------------------------- graphs

QUADRANTS = {
    (1, 1): "Top right",
    (-1, 1): "Top left",
    (-1, -1): "Bottom left",
    (1, -1): "Bottom right",
}


def cartesian_plane(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.25:
        x, y = _nonzero(rng, -9, 9), _nonzero(rng, -9, 9)
        which = rng.choice(["x", "y"])
        return Problem(
            f"What is the {which}-coordinate of the point ({x}, {y})?",
            x if which == "x" else y,
            [
                "A point is written (x, y): across first, then up or down.",
                simple(
                    f"So in ({x}, {y}), the x-coordinate is {x} and the y-coordinate "
                    f"is {y}."
                ),
            ],
            title="Reading coordinates",
        )

    if level < 0.5:
        x, y = _nonzero(rng, -12, 12), _nonzero(rng, -12, 12)
        answer = QUADRANTS[(1 if x > 0 else -1, 1 if y > 0 else -1)]
        return Problem(
            f"In which quadrant is the point ({x}, {y})?",
            answer,
            [
                simple(
                    "The axes cut the grid into four quadrants. Positive x is right, "
                    "negative x is left; positive y is up, negative y is down."
                ),
                (
                    f"x = {x} is {'right' if x > 0 else 'left'} of the y-axis and y = {y} "
                    f"is {'above' if y > 0 else 'below'} the x-axis."
                ),
                simple(f"So the point is in the {answer.lower()} quadrant."),
            ],
            distractors=[q for q in QUADRANTS.values() if q != answer],
            title="Quadrants",
        )

    if level < 0.75:
        a, b, c = r(-9, 9), r(-9, 9), r(-9, 9)
        while b == c:
            c = r(-9, 9)
        if rng.random() < 0.5:
            p1, p2 = (a, b), (a, c)
        else:
            p1, p2 = (b, a), (c, a)
        return Problem(
            f"How many units apart are the points ({p1[0]}, {p1[1]}) and "
            f"({p2[0]}, {p2[1]})?",
            abs(b - c),
            [
                both(
                    "The points share a coordinate, so they lie on a straight line "
                    "parallel to an axis. The distance is just the difference of the "
                    "other coordinates.",
                    "The points share a coordinate, so they lie on a straight line "
                    "parallel to an axis.",
                ),
                (
                    f"Distance = {max(b, c)} - {f'({min(b, c)})' if min(b, c) < 0 else min(b, c)} "
                    f"= {abs(b - c)}."
                ),
            ],
            title="Distance along a grid line",
        )

    x1, y1 = r(-6, 3), r(-6, 3)
    w, h = r(2, 8), r(2, 8)
    corners = [(x1, y1), (x1 + w, y1), (x1 + w, y1 + h), (x1, y1 + h)]
    missing = rng.randrange(4)
    given = [corners[i] for i in range(4) if i != missing]
    answer = f"({corners[missing][0]}, {corners[missing][1]})"
    wrong = (
        {
            f"({corners[missing][1]}, {corners[missing][0]})",
            f"({corners[missing][0] + w}, {corners[missing][1]})",
            f"({corners[missing][0]}, {corners[missing][1] - h})",
            f"({-corners[missing][0]}, {corners[missing][1]})",
        }
        - {answer}
        - {f"({x}, {y})" for x, y in given}
    )

    if rng.random() < 0.5:
        return Problem(
            "Three corners of a rectangle are "
            + ", ".join(f"({x}, {y})" for x, y in given)
            + ". What is the fourth corner?",
            answer,
            [
                (
                    "The sides of this rectangle run along grid lines, so each corner "
                    "shares its x with one neighbour and its y with the other."
                ),
                simple(
                    "Look at the x-coordinates: there are only two different ones, and "
                    "each is used twice. The same is true of the y-coordinates. The "
                    "missing corner uses the x and the y that appear only once."
                ),
                f"The missing corner is {answer}.",
            ],
            distractors=sorted(wrong),
            title="Completing a rectangle",
        )

    return Problem(
        "A rectangle has corners "
        + ", ".join(f"({x}, {y})" for x, y in corners)
        + ". What is its area, in square units?",
        w * h,
        [
            both(
                f"Width: the x-coordinates go from {x1} to {x1 + w}, so the width is "
                f"{w} units. Height: the y-coordinates go from {y1} to {y1 + h}, so "
                f"the height is {h} units.",
                f"Width = {w} units and height = {h} units.",
            ),
            both(
                f"Area of a rectangle = width × height = {w} × {h} = {w * h}.",
                f"Area = {w} × {h} = {w * h}.",
            ),
        ],
        title="Area on a grid",
    )


def linear_graphs(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    m, c = _nonzero(rng, -5, 6), r(-9, 9)
    line = f"y = {linear([(m, 'x'), (c, '')])}"

    if level < 0.25:
        x = r(-4, 6)
        return Problem(
            f"For {line}, what is y when x = {x}?",
            m * x + c,
            [
                simple(f"Replace x with {x} in the equation."),
                f"y = {m} × {f'({x})' if x < 0 else x} + ({c}) = {m * x + c}.",
            ],
            title="Finding y from x",
        )

    if level < 0.5:
        return Problem(
            f"Where does the line {line} cross the y-axis?",
            f"(0, {c})",
            [
                both(
                    "Every point on the y-axis has x = 0, so put x = 0.",
                    "On the y-axis, x = 0.",
                ),
                f"y = {m} × 0 + ({c}) = {c}, so the point is (0, {c}).",
            ],
            distractors=[
                f"({c}, 0)",
                f"(0, {m})",
                f"({m}, 0)",
                f"(0, {-c})",
                f"(0, {c + m})",
            ],
            title="The y-intercept",
        )

    if level < 0.75:
        x = r(-3, 4)
        good = (x, m * x + c)
        bad = [(x + 1, m * x + c), (x, m * x + c + 1), (x - 1, m * x + c + m + 2)]
        return Problem(
            f"Which point lies on the line {line}?",
            f"({good[0]}, {good[1]})",
            [
                "Put each x into the equation and see if the y matches.",
                both(
                    f"For x = {good[0]}: y = {m} × {_p(good[0])} + ({c}) = "
                    f"{m * good[0] + c}, which matches the point ({good[0]}, "
                    f"{good[1]}).",
                    f"For x = {good[0]}: y = {m * good[0] + c}, which matches.",
                ),
            ],
            distractors=[f"({p}, {q})" for p, q in bad],
            title="Points on a line",
        )

    if rng.random() < 0.5:
        return Problem(
            f"On the line {line}, by how much does y change when x increases by 1?",
            m,
            [
                (
                    "The number in front of x is the gradient: y changes by it for each "
                    "step of 1 in x."
                ),
                both(
                    f"In {line} the number in front of x is {m}, so y changes by {m}.",
                    f"So y changes by {m}.",
                ),
            ],
            title="Gradient",
        )

    k = _nonzero(rng, -6, 6)
    c = -m * k
    line = f"y = {linear([(m, 'x'), (c, '')])}"
    return Problem(
        f"Where does the line {line} cross the x-axis?",
        f"({k}, 0)",
        [
            both(
                "Every point on the x-axis has y = 0, so put y = 0.",
                "On the x-axis, y = 0.",
            ),
            both(
                f"0 = {linear([(m, 'x'), (c, '')])}. Move the number over: "
                f"{linear([(m, 'x')])} = {-c}. Divide by {m}: x = {k}.",
                f"0 = {linear([(m, 'x'), (c, '')])}, so x = {k}.",
            ),
        ],
        distractors=[f"(0, {k})", f"(0, {c})", f"({c}, 0)"],
        title="The x-intercept",
    )


GRAPH_FACTS = [
    (
        "On a distance–time graph, what does a horizontal (flat) section mean?",
        "Not moving",
        ["Moving at a steady speed", "Speeding up", "Going back to the start"],
    ),
    (
        "On a distance–time graph, what does a steeper straight line show?",
        "A faster steady speed",
        ["A slower speed", "Not moving", "Going backwards"],
    ),
    (
        "On a distance–time graph, what does a line sloping back down to the time axis show?",
        "Returning to the start",
        ["Speeding up", "Stopping", "Going further away"],
    ),
    (
        (
            "A taxi fare graph is a straight line that starts at ₦500 on the cost axis. "
            "What does the ₦500 stand for?"
        ),
        "A fixed charge before any distance",
        ["The cost per kilometre", "The total for 10 km", "The fare for 1 km"],
    ),
    (
        "On a conversion graph between naira and another currency, which kind of line is it?",
        "A straight line through (0, 0)",
        ["A curve", "A horizontal line", "A vertical line"],
    ),
    (
        "On a distance–time graph, what does the gradient of a straight section give?",
        "The speed",
        ["The distance travelled", "The time taken", "The starting point"],
    ),
    (
        "On a cost graph, the line rises ₦200 for every extra kilogram. What does ₦200 stand for?",
        "The cost per kilogram",
        ["The fixed charge", "The total cost", "The number of kilograms"],
    ),
    (
        "On a distance–time graph, which axis usually shows time?",
        "The horizontal axis",
        ["The vertical axis", "Neither axis", "Both axes"],
    ),
    (
        "A water tank is being emptied at a steady rate. What does its volume–time graph look like?",
        "A straight line sloping down",
        ["A straight line sloping up", "A horizontal line", "A vertical line"],
    ),
    (
        "On a conversion graph from kilograms to pounds, how do you change 10 kg to pounds?",
        "Go up from 10 on the kg axis to the line, then across to the pounds axis",
        [
            "Go across from 10 on the pounds axis to the line, then down",
            "Multiply 10 by the gradient of the time axis",
            "Read the value where the line meets the kg axis",
        ],
    ),
]


def real_life_graphs(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.25:
        prompt, answer, wrong = rng.choice(GRAPH_FACTS)
        return Problem(
            prompt,
            answer,
            ["Read what each axis shows, then what the shape of the line means."],
            distractors=wrong,
            title="Reading real-life graphs",
        )

    if level < 0.5:
        speed = r(4, 20) * 5
        time = Fraction(r(2, 10), 2)
        return Problem(
            f"A bus travels {dstr(speed * time)} km in {dstr(time)} hours at a steady "
            "speed. What is its speed, in km/h?",
            speed,
            [
                simple(
                    "Speed is how far you go in one hour. Find it by dividing the "
                    "distance by the time."
                ),
                f"Speed = distance ÷ time = {dstr(speed * time)} ÷ {dstr(time)} = {speed} km/h.",
                simple(
                    f"Check: {speed} km/h for {dstr(time)} hours is {speed} × "
                    f"{dstr(time)} = {dstr(speed * time)} km. ✓"
                ),
            ],
            shown=f"{speed} km/h",
            title="Speed from a distance–time graph",
        )

    if level < 0.75:
        fixed, rate, hours = r(2, 10) * 500, r(2, 8) * 500, r(2, 8)
        total = fixed + rate * hours
        return Problem(
            f"A plumber charges a ₦{commas(fixed)} call-out fee plus ₦{commas(rate)} "
            f"per hour. Using y = {rate}x + {fixed}, what does a {hours}-hour job "
            "cost, in naira?",
            total,
            [
                simple(
                    f"In y = {rate}x + {fixed}, x is the number of hours and y is the "
                    f"cost. {fixed} is the call-out fee and {rate} is the price per "
                    "hour."
                ),
                f"Put x = {hours}: y = {rate} × {hours} + {fixed}.",
                both(
                    f"y = {commas(rate * hours)} + {commas(fixed)} = {commas(total)}. So "
                    f"the job costs ₦{commas(total)}.",
                    f"y = {rate * hours} + {fixed} = {total}.",
                ),
            ],
            shown=f"₦{commas(total)}",
            title="A cost graph",
        )

    a = r(2, 10) * 5
    unit = rng.choice([Fraction(11, 5), Fraction(8, 5), Fraction(5, 2)])
    b = a * unit
    x = rng.choice(
        [v for v in range(5, 4 * a, 5) if (v * unit).denominator == 1 and v != a]
    )
    names = {
        Fraction(11, 5): ("kilograms", "pounds"),
        Fraction(8, 5): ("miles", "kilometres"),
        Fraction(5, 2): ("inches", "centimetres"),
    }
    small, big = names[unit]
    return Problem(
        f"A conversion graph is a straight line through (0, 0) and ({a}, {dstr(b)}), "
        f"changing {small} to {big}. How many {big} is {x} {small}?",
        dstr(x * unit),
        [
            both(
                f"The point ({a}, {dstr(b)}) tells you {a} {small} = {dstr(b)} {big}. "
                f"So each {small.removesuffix('s')} is {dstr(b)} ÷ {a} = "
                f"{dstr(unit)} {big}.",
                f"Each {small.removesuffix('s')} is "
                f"{dstr(b)} ÷ {a} = {dstr(unit)} {big}.",
            ),
            both(
                f"For {x} {small}, multiply: {x} × {dstr(unit)} = {dstr(x * unit)} {big}.",
                f"{x} × {dstr(unit)} = {dstr(x * unit)}.",
            ),
        ],
        title="A conversion graph",
    )


GENERATORS = {
    "jss2_expanding_binomials": _wrap(expanding_binomials, "Expanding brackets"),
    "jss2_factorising_common_factor": _wrap(factorising_common_factor, "Factorising"),
    "jss2_factorising_quadratics": _wrap(factorising_quadratics, "Factorising"),
    "jss2_algebraic_fractions": _wrap(algebraic_fractions, "Algebraic fractions"),
    "jss2_equations_with_fractions": _wrap(equations_with_fractions, "Equations"),
    "jss2_linear_inequalities": _wrap(linear_inequalities, "Inequalities"),
    "jss2_inequalities_number_line": _wrap(inequalities_number_line, "Inequalities"),
    "jss2_cartesian_plane": _wrap(cartesian_plane, "Coordinates"),
    "jss2_linear_graphs": _wrap(linear_graphs, "Straight-line graphs"),
    "jss2_real_life_graphs": _wrap(real_life_graphs, "Real-life graphs"),
}
