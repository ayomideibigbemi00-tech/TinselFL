"""Generated examples and questions: JSS3 factorisation, formulae and
simultaneous equations."""

from __future__ import annotations

import random
import re
from fractions import Fraction
from math import gcd

from ..qlib import Problem, build, commas, dstr, linear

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
            f"Group the terms in pairs: ({first}) + ({second}).",
            (
                f"Take out common factors: {linear([(a, x)])}{_bracket(c, y, q)} "
                f"{'+' if p > 0 else '-'} {abs(p)}{_bracket(c, y, q)}."
            ),
            f"The bracket {_bracket(c, y, q)} is common, so the answer is {answer}.",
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
                f"{a * a} = {a}², so this is {x}² - {a}².",
                f"a² - b² = (a + b)(a - b): {answer}.",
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
                f"{p * p}{x}² = ({first})² and {q * q if q > 1 else ''}{y}² = ({second})².",
                f"So the answer is {answer}.",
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
                f"{big}² - {small}² = ({big} + {small})({big} - {small}).",
                f"= {big + small} × {big - small} = {commas(product)}.",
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
                f"Take out the common factor {k}: {k}({x}² - {a * a}).",
                f"Then {x}² - {a * a} = ({x} + {a})({x} - {a}).",
                f"Answer: {answer}.",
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
            f"{x}² - {n * n} = ({x} + {n})({x} - {n}) = 0.",
            f"So {x} = {n} or {x} = -{n}. The positive value is {n}.",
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
                f"{a * a} = {abs(a)}² and {2 * abs(a)}{x} = 2 × {x} × {abs(a)}.",
                f"So it is a perfect square: {answer}.",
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
                f"Halve the coefficient of {x}: {2 * a} ÷ 2 = {a}.",
                (
                    f"Square it: {a}² = {a * a}. Then {x}² {sign} {2 * a}{x} + {a * a} = "
                    f"({x} {sign} {a})²."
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
                f"For a perfect square, the number term must be (half of {2 * a})² = {a * a}.",
                f"Here it is {b}, so it is {'' if square else 'not '}a perfect square.",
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
                f"{p * p}{x}² = ({p}{x})² and {q * q} = {abs(q)}².",
                f"2 × {p}{x} × {abs(q)} = {2 * p * abs(q)}{x}, which matches the middle term.",
                f"Answer: {answer}.",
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
            f"{a * a} = {a}², so the square is (x + {a})².",
            f"(x + {a})² = x² + {2 * a}x + {a * a}, so k = {2 * a}.",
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
                f"The number terms multiply to {c2}: {_p(q)} × k = {c2}.",
                f"So k = {c2} ÷ {_p(q)} = {s}.",
                f"Check the middle: {p} × {_p(s)} + {_p(q)} × {c} = {b2}.",
            ],
            title="Finding the missing number",
        )

    if kind == 1 and rng.random() < 0.5:
        return Problem(
            f"For {expression}, what is a × c (the first coefficient times the number "
            "term)?",
            a2 * c2,
            [
                f"a = {a2} and c = {c2}.",
                (
                    f"a × c = {a2 * c2}. Then find two numbers that multiply to {a2 * c2} "
                    f"and add to {b2}: {p * s} and {q * c}."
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
            (
                f"a × c = {a2} × {_p(c2)} = {a2 * c2}. Two numbers that multiply to {a2 * c2} and "
                f"add to {b2} are {p * s} and {q * c}."
            ),
            f"Split the middle term and group: {answer}.",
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
            [f"Multiply both sides by x: {x * k} = {k}x.", f"x = {x * k} ÷ {k} = {x}."],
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
                f"Multiply both sides by ({bracket}): {num} = {k}({bracket}).",
                (
                    f"{num} = {k}x {'+' if k * p > 0 else '-'} {abs(k * p)}, so {k}x = {k * x} "
                    f"and x = {x}."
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
                f"Cross-multiply: {a}({right}) = {b}({left}).",
                f"{a}x + {a * q} = {b}x + {b * p}.",
                f"{linear([(a - b, 'x')])} = {b * p - a * q}, so x = {x}.",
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
            f"Let the number be x: {a}/x - {b}/x = {diff}.",
            f"{a - b}/x = {diff}, so x = {a - b} ÷ {diff} = {n}.",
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


def change_of_subject(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.6:
        pool = REARRANGE[: 6 + int(level * 27)]
        formula, letter, answer, wrong = rng.choice(pool)
        return Problem(
            f"Make {letter} the subject of {formula}.",
            answer,
            [
                (
                    f"Undo the operations around {letter} in reverse order, doing the same to "
                    "both sides."
                ),
                f"Result: {answer}.",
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
            ["t = (v - u)/a.", f"t = ({v} - {u}) ÷ {a} = {v - u} ÷ {a} = {t}."],
            title="Rearrange, then substitute",
        )

    if kind == "ymxc":
        m, x = r(2, 9), r(-6, 12)
        c = r(-20, 20)
        y = m * x + c
        return Problem(
            f"Using y = mx + c, find x when y = {y}, m = {m} and c = {c}.",
            x,
            ["x = (y - c)/m.", f"x = ({y} - ({c})) ÷ {m} = {y - c} ÷ {m} = {x}."],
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
                "R = 100I/(PT).",
                f"R = 100 × {commas(int(interest))} ÷ ({commas(p)} × {t}) = {rate}.",
            ],
            title="Rearrange, then substitute",
        )

    if kind == "temp":
        c = r(-4, 20) * 5
        f = 9 * c // 5 + 32
        return Problem(
            f"Using F = 9C/5 + 32, find C when F = {f}.",
            c,
            ["C = 5(F - 32)/9.", f"C = 5 × ({f} - 32) ÷ 9 = 5 × {f - 32} ÷ 9 = {c}."],
            title="Rearrange, then substitute",
        )

    b, h = r(2, 20), r(2, 20)
    area = Fraction(b * h, 2)
    return Problem(
        f"Using A = ½bh, find h when A = {dstr(area)} and b = {b}.",
        h,
        ["h = 2A/b.", f"h = 2 × {dstr(area)} ÷ {b} = {b * h} ÷ {b} = {h}."],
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
        first = f"Subtract the equations: {linear([(a1 - a2, 'x')])} = {c1 - c2}, so x = {x}."
    elif b1 == -b2:
        first = (
            f"Add the equations: {linear([(a1 + a2, 'x')])} = {c1 + c2}, so x = {x}."
        )
    else:
        m1, m2 = abs(b2), abs(b1)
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
            first,
            (
                f"Put x = {x} into {_eq(a1, b1, c1)}: {linear([(b1, 'y')])} = "
                f"{c1 - a1 * x}" + ("." if b1 == 1 else f", so y = {y}.")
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
                (
                    f"Substitute: {linear([(a, 'x')])} + {b if b > 1 else ''}(x {'+' if c >= 0 else '-'} "
                    f"{abs(c)}) = {total}."
                ),
                (
                    f"{a + b}x {'+' if b * c >= 0 else '-'} {abs(b * c)} = {total}, so "
                    f"{a + b}x = {total - b * c} and x = {x}."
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
                (
                    f"Substitute m = {m}n: {a}({m}n) {'+' if b > 0 else '-'} "
                    f"{abs(b) if abs(b) != 1 else ''}n = {total}."
                ),
                f"{a * m + b}n = {total}, so n = {x} and m = {m} × {x} = {y}.",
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
                f"From the first: x = {c1} - {b1}y.",
                (
                    f"Substitute into the second: {a2}({c1} - {b1}y) "
                    f"{'+' if b2 > 0 else '-'} {abs(b2) if abs(b2) != 1 else ''}y = {c2}."
                ),
                f"{a2 * c1} - {a2 * b1 - b2}y = {c2}, so y = {y}; then x = {x}.",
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
            f"Set them equal: {linear([(m1, 'x'), (c1, '')])} = {linear([(m2, 'x'), (c2, '')])}.",
            f"{linear([(m1 - m2, 'x')])} = {c2 - c1}, so x = {x}.",
            f"y = {_times(m1, x)}"
            + (f" {'+' if c1 > 0 else '-'} {abs(c1)}" if c1 else "")
            + f" = {y}.",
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
                "The crossing point lies on both lines, so it solves both equations.",
                f"x = {x}.",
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
                (
                    f"Where they cross, {linear([(m1, 'x'), (c1, '')])} = "
                    f"{linear([(m2, 'x'), (c2, '')])}."
                ),
                f"{linear([(m1 - m2, 'x')])} = {c2 - c1}, so x = {x} and y = {y}.",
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
                f"x + y = {big + small} and x - y = {big - small}.",
                f"Add: 2x = {2 * big}, so x = {big}; then y = {small}.",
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
                (
                    f"Subtract: {n - 1} bag{'s' if n > 2 else ''} of rice cost "
                    f"{commas(n * rice + beans)} - {commas(rice + beans)} = {commas((n - 1) * rice)}."
                ),
                f"One bag costs {commas(rice)}.",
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
                f"a + c = {a + c} and {commas(adult)}a + {child}c = {commas(total)}.",
                f"Multiply the first by {child}: {child}a + {child}c = {commas(child * (a + c))}.",
                (
                    f"Subtract: {adult - child}a = {commas(total - child * (a + c))}, so a = {a} and "
                    f"c = {c}."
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
                f"Let the son be s, so the father is {m}s.",
                f"{m}s + {years} = {k}(s + {years}), so {m}s + {years} = {k}s + {k * years}.",
                f"{linear([(m - k, 's')])} = {k * years - years}, so s = {son}.",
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
            f"Let the digits be t and u: t + u = {tens + units}.",
            (
                f"(10t + u) - (10u + t) = {number - (10 * units + tens)}, so 9(t - u) = "
                f"{number - (10 * units + tens)} and t - u = {tens - units}."
            ),
            f"So t = {tens}, u = {units}, and the number is {number}.",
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
