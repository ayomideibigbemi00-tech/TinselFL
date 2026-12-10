"""Generated examples and questions: SS2 logical arguments, inequalities,
linear programming, algebraic fractions and surds."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, build, frac, linear, simple


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _p(value) -> str:
    text = frac(value) if isinstance(value, Fraction) else str(value)
    return f"({text})" if text.startswith("-") else text


def _f(a: int) -> str:
    """The factor (x + a) or (x - a)."""

    return "x" if a == 0 else f"x + {a}" if a > 0 else f"x - {-a}"


def _quad(b: int, c: int) -> str:
    return linear([(1, "x²"), (b, "x"), (c, "")])


# --------------------------------------------------------- logical arguments

IMPLICATIONS = [
    (
        "it rains",
        "the match is cancelled",
        "it does not rain",
        "the match is not cancelled",
    ),
    (
        "Tolu scores {n}% or more",
        "Tolu gets a prize",
        "Tolu scores less than {n}%",
        "Tolu does not get a prize",
    ),
    (
        "the light is red",
        "the cars stop",
        "the light is not red",
        "the cars do not stop",
    ),
    ("Ade studies", "Ade passes", "Ade does not study", "Ade does not pass"),
    (
        "n is a multiple of {m}",
        "n is even",
        "n is not a multiple of {m}",
        "n is not even",
    ),
    (
        "the tank holds {n} litres",
        "it is full",
        "the tank does not hold {n} litres",
        "it is not full",
    ),
    ("x = {n}", "x² = {sq}", "x ≠ {n}", "x² ≠ {sq}"),
    (
        "the shop is open",
        "the lights are on",
        "the shop is not open",
        "the lights are not on",
    ),
]
SYLLOGISMS = [
    (
        "All {kind} in the basket are ripe.",
        "This fruit is {a_kind} from the basket.",
        "This fruit is ripe.",
    ),
    (
        "Every pupil in JSS{k} wears a blue uniform.",
        "Bisi is a pupil in JSS{k}.",
        "Bisi wears a blue uniform.",
    ),
    ("All multiples of {m} are even.", "{v} is a multiple of {m}.", "{v} is even."),
    (
        "Every square has four equal sides.",
        "Shape {s} is a square.",
        "Shape {s} has four equal sides.",
    ),
    (
        "All the {n} buses on route {k} are yellow.",
        "Bus {b} runs on route {k}.",
        "Bus {b} is yellow.",
    ),
]


def _cap(text: str) -> str:
    """Capitalise a sentence, but leave a variable such as n or x alone."""

    if len(text) > 1 and text[0] in "nx" and text[1] in " ²≠=":
        return text
    return text[0].upper() + text[1:]


def _implication(rng: random.Random) -> tuple[str, str, str, str]:
    template = rng.choice(IMPLICATIONS)
    n = rng.randint(2, 12)
    values = {
        "n": rng.randint(40, 90) if "%" in template[0] else n,
        "sq": n * n,
        "m": rng.choice([2, 4, 6, 8, 10]),
    }
    if "litres" in template[0]:
        values["n"] = rng.randint(2, 40) * 50
    return tuple(part.format(**values) for part in template)


def logical_arguments(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))
    p, q, not_p, not_q = _implication(rng)
    original = f"If {p}, then {q}."
    forms = {
        "converse": f"If {q}, then {p}.",
        "inverse": f"If {not_p}, then {not_q}.",
        "contrapositive": f"If {not_q}, then {not_p}.",
    }

    if kind in (0, 1):
        ask = rng.choice(
            ["converse", "inverse"] if kind == 0 else ["contrapositive", "inverse"]
        )
        return Problem(
            f"What is the {ask} of '{original}'?",
            forms[ask],
            [
                simple(
                    "From 'if p then q': the converse swaps the parts, the inverse puts 'not' on both, and the contrapositive does both."
                ),
                "For p ⇒ q: converse q ⇒ p, inverse ~p ⇒ ~q, contrapositive ~q ⇒ ~p.",
                f"The {ask} is '{forms[ask]}'",
            ],
            distractors=[text for key, text in forms.items() if key != ask]
            + [f"{_cap(p)} and {q}."],
            title="Converse, inverse and contrapositive",
        )

    if kind == 2:
        shape = rng.choice(["ponens", "tollens", "affirm", "deny"])
        if shape == "ponens":
            premise, conclusion, valid = (
                f"{_cap(p)}.",
                f"{_cap(q)}.",
                True,
            )
        elif shape == "tollens":
            premise, conclusion, valid = (
                f"{_cap(not_q)}.",
                f"{_cap(not_p)}.",
                True,
            )
        elif shape == "affirm":
            premise, conclusion, valid = (
                f"{_cap(q)}.",
                f"{_cap(p)}.",
                False,
            )
        else:
            premise, conclusion, valid = (
                f"{_cap(not_p)}.",
                f"{_cap(not_q)}.",
                False,
            )
        why = {
            "ponens": "p ⇒ q and p are true, so q must be true.",
            "tollens": "p ⇒ q and ~q are true, so ~p must be true (the contrapositive).",
            "affirm": "Knowing q does not tell us p: q could be true for another reason.",
            "deny": "Knowing ~p does not tell us ~q: q could still be true for another reason.",
        }[shape]
        return Problem(
            f"Premises: '{original}' '{premise}' Conclusion: '{conclusion}' This argument is valid.",
            None,
            [
                simple(
                    "An argument is valid only if the conclusion MUST be true whenever the premises are true."
                ),
                why,
                "So the argument is " + ("valid." if valid else "not valid."),
            ],
            truth=valid,
            title="Valid arguments",
        )

    first, second, conclusion = rng.choice(SYLLOGISMS)
    values = {
        "kind": rng.choice(["mangoes", "oranges", "pawpaws", "bananas"]),
        "k": rng.randint(1, 3),
        "m": rng.choice([2, 4, 6, 8, 10, 12]),
        "s": rng.choice("ABCDEFGH"),
        "n": rng.randint(5, 30),
        "b": rng.randint(10, 99),
    }
    values["a_kind"] = {
        "mangoes": "a mango",
        "oranges": "an orange",
        "pawpaws": "a pawpaw",
        "bananas": "a banana",
    }[values["kind"]]
    values["v"] = values["m"] * rng.randint(2, 15)
    first, second, conclusion = (
        part.format(**values) for part in (first, second, conclusion)
    )
    negated = (
        conclusion.replace(" is ", " is not ", 1)
        .replace(" wears ", " does not wear ", 1)
        .replace(" has ", " does not have ", 1)
    )
    return Problem(
        f"Premises: '{first}' '{second}' Which conclusion is valid?",
        conclusion,
        [
            simple(
                "Read the first premise as a rule about a group, then see whether the second premise puts this case in that group."
            ),
            "The second premise puts this case inside the group in the first premise.",
            f"So: {conclusion}",
        ],
        distractors=[
            negated,
            "No conclusion can be drawn.",
            "The first premise must be false.",
        ],
        title="Drawing a valid conclusion",
    )


# ------------------------------------------------------------- inequalities


def _ineq(sign: str, flip: bool) -> str:
    return {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}[sign] if flip else sign


def combined_inequalities(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a = rng.choice([r(2, 6), -r(2, 6)])
        x0 = r(-6, 8)
        b = r(-10, 10)
        sign = rng.choice(["<", ">", "≤", "≥"])
        c = a * x0 + b
        answer = f"x {_ineq(sign, a < 0)} {x0}"
        return Problem(
            f"Solve {linear([(b, ''), (a, 'x')]) if b else linear([(a, 'x')])} {sign} {c}.",
            answer,
            [
                simple(
                    "Solve it like an equation. Only if you multiply or divide by a negative number, turn the sign round."
                ),
                f"{linear([(a, 'x')])} {sign} {c} - {_p(b)} = {c - b}."
                if b
                else f"{linear([(a, 'x')])} {sign} {c}.",
                f"Divide by {a}"
                + (", which reverses the sign" if a < 0 else "")
                + f": {answer}.",
            ],
            distractors=[
                f"x {_ineq(sign, a > 0)} {x0}",
                f"x {_ineq(sign, a < 0)} {-x0}" if x0 else f"x {_ineq(sign, a < 0)} 1",
                f"x {_ineq(sign, a > 0)} {-x0}" if x0 else f"x {_ineq(sign, a > 0)} 1",
            ],
            title="Solving an inequality",
        )

    if kind == 1:
        a, c = r(2, 7), r(1, 5)
        while a == c:
            c = r(1, 5)
        x0 = Fraction(r(-20, 30), a - c) if a != c else Fraction(1)
        b = rng.choice([v for v in range(-12, 13) if v])
        d = (a - c) * x0 + b
        if d.denominator != 1:
            d = Fraction(math.ceil(d))
        bound = (d - b) / (a - c)
        strict = rng.random() < 0.5
        sign = "<" if strict else "≤"
        if a > c:
            largest = math.ceil(bound) - 1 if strict else math.floor(bound)
            ask, value = "largest", largest
        else:
            smallest = math.floor(bound) + 1 if strict else math.ceil(bound)
            ask, value = "smallest", smallest
        left = linear([(a, "x"), (b, "")])
        right = linear([(c, "x"), (int(d), "")])
        return Problem(
            f"What is the {ask} integer x for which {left} {sign} {right}?",
            value,
            [
                simple(
                    "Solve it like an equation: get the x terms on one side and the numbers on the other."
                ),
                (
                    f"Collect x terms on the left: {linear([(a, 'x')])} - {_p(linear([(c, 'x')])) if c < 0 else linear([(c, 'x')])} {sign} {int(d)} - {_p(b)}, "
                    f"so {linear([(a - c, 'x')])} {sign} {int(d) - b}."
                ),
            ]
            + (
                []
                if a - c == 1
                else [
                    f"Divide by {a - c}"
                    + (" (negative, so reverse the sign)" if a < c else "")
                    + f": x {_ineq(sign, a < c)} {frac(bound)}."
                ]
            )
            + [f"The {ask} integer is {value}."],
            title="Integer solutions",
        )

    a = r(1, 4)
    b = r(-6, 6)
    lo, hi = r(-8, 2), r(3, 12)
    low_sign, high_sign = rng.choice(["<", "≤"]), rng.choice(["<", "≤"])
    if kind == 2:
        left_x = Fraction(lo - b, a)
        right_x = Fraction(hi - b, a)
        ints = [
            n
            for n in range(-40, 41)
            if (left_x < n if low_sign == "<" else left_x <= n)
            and (n < right_x if high_sign == "<" else n <= right_x)
        ]
        middle = linear([(a, "x"), (b, "")])
        return Problem(
            f"How many integers satisfy {lo} {low_sign} {middle} {high_sign} {hi}?",
            len(ints),
            [
                simple(
                    "Do the same thing to all three parts until x is alone in the middle, then count the whole numbers in between."
                ),
                f"Subtract {b} and divide by {a}: {frac(left_x)} {low_sign} x {high_sign} {frac(right_x)}."
                if b
                else f"Divide by {a}: {frac(left_x)} {low_sign} x {high_sign} {frac(right_x)}.",
                f"The integers are {', '.join(map(str, ints))}: there are {len(ints)}.",
            ],
            title="Counting integer solutions",
        )

    k = rng.choice([2, 3, 4, 5])
    shift = rng.choice([v for v in range(-5, 6) if v])
    lo, hi = r(-4, 1), r(2, 6)
    answer = f"{k * lo + shift} {low_sign} x {high_sign} {k * hi + shift}"
    return Problem(
        f"Solve {lo} {low_sign} (x {'-' if shift >= 0 else '+'} {abs(shift)})/{k} {high_sign} {hi}.",
        answer,
        [
            simple(
                "A double inequality is two inequalities at once. Do the same thing to all three parts."
            ),
            f"Multiply through by {k}: {k * lo} {low_sign} x {'-' if shift >= 0 else '+'} {abs(shift)} {high_sign} {k * hi}.",
            f"{'Add' if shift >= 0 else 'Subtract'} {abs(shift)}: {answer}.",
        ],
        distractors=[
            f"{lo * k - shift} {low_sign} x {high_sign} {hi * k - shift}",
            f"{lo + shift} {low_sign} x {high_sign} {hi + shift}",
            f"{k * lo + shift} {_ineq(low_sign, False) if low_sign == '≤' else '≤'} x {'<' if high_sign == '≤' else '≤'} {k * hi + shift}",
        ],
        title="Double inequalities",
    )


def inequalities_two_variables(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b, c = r(1, 5), rng.choice([1, 2, 3, -1, -2]), r(-5, 12)
        x, y = r(-3, 5), r(-3, 5)
        sign = rng.choice(["<", "≤", ">", "≥"])
        value = a * x + b * y
        truth = {"<": value < c, "≤": value <= c, ">": value > c, "≥": value >= c}[sign]
        return Problem(
            f"The point ({x}, {y}) satisfies {linear([(a, 'x'), (b, 'y')])} {sign} {c}.",
            None,
            [
                simple(
                    "Put the point's x and y into the left side, then see whether the inequality is true."
                ),
                f"{a} × {_p(x)} {'+' if b > 0 else '-'} {abs(b)} × {_p(y)} = {value}.",
                f"{value} {sign} {c} is {'true' if truth else 'false'}.",
            ],
            truth=truth,
            title="Testing a point",
        )

    if kind == 1:
        m, c = r(-4, 4), r(-6, 6)
        sign = rng.choice(["<", "≤", ">", "≥"])
        line = linear([(m, "x"), (c, "")])
        answer = "Solid" if sign in ("≤", "≥") else "Broken (dashed)"
        return Problem(
            f"When showing y {sign} {line}, how should the boundary line y = {line} be drawn?",
            answer,
            [
                simple(
                    "The line is solid when points on it are included, and broken (dashed) when they are not."
                ),
                "≤ and ≥ include the line, so it is solid; < and > do not, so it is broken.",
                f"Here the sign is {sign}: {answer.lower()}.",
            ],
            distractors=["Solid", "Broken (dashed)", "It is not drawn"],
            title="Boundary lines",
        )

    total = r(4, 12)
    good = (r(0, total // 2), 0)
    good = (good[0], r(0, total - good[0]))
    bad = [
        (r(1, total), total - r(-3, -1) * -1 + r(1, 3)),
        (-r(1, 3), r(0, 3)),
        (r(0, 3), -r(1, 3)),
    ]
    bad[0] = (bad[0][0], total - bad[0][0] + r(1, 3))
    if kind == 2:
        return Problem(
            f"Which point lies in the region x ≥ 0, y ≥ 0, x + y ≤ {total}?",
            f"({good[0]}, {good[1]})",
            [
                simple(
                    "A point is in the region only if it makes EVERY inequality true. Test each one."
                ),
                f"({good[0]}, {good[1]}): both coordinates are at least 0, and {good[0]} + {good[1]} = {sum(good)} ≤ {total}.",
                "It meets all three conditions, so it lies in the region; a point with a negative coordinate or a larger sum does not.",
            ],
            distractors=[f"({x}, {y})" for x, y in bad],
            title="Points in a region",
        )

    k = r(1, 6)
    upper_solid = rng.random() < 0.5
    m = rng.choice([1, 2, -1])
    upper = "≤" if upper_solid else "<"
    lower = "≥" if not upper_solid else ">"
    line = linear([(m, "x")])
    answer = f"y {upper} {k} and y {lower} {line}"
    return Problem(
        f"A region lies below the {'solid' if upper_solid else 'broken'} line y = {k} and above the "
        f"{'broken' if upper_solid else 'solid'} line y = {line}. Which pair of inequalities describes it?",
        answer,
        [
            simple(
                "Each boundary line gives one inequality. Decide which side is wanted and whether the line is included."
            ),
            f"Below y = {k} means y {'≤' if upper_solid else '<'} {k} ({'solid' if upper_solid else 'broken'} line).",
            f"Above y = {line} means y {lower} {line}.",
        ],
        distractors=[
            f"y {'<' if upper_solid else '≤'} {k} and y {'≥' if upper_solid else '>'} {line}",
            f"y {'≥' if upper_solid else '>'} {k} and y {'<' if upper_solid else '≤'} {line}",
            f"y {upper} {k} and y {'≤' if not upper_solid else '<'} {line}",
        ],
        title="Describing a region",
    )


def linear_programming(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        cap = r(20, 80)
        thing, a, b = rng.choice(
            [
                (
                    "A school bus can carry at most {cap} pupils. There are x boys and y girls on it.",
                    "x + y ≤ {cap}",
                    ["x + y < {cap}", "x + y ≥ {cap}", "xy ≤ {cap}"],
                ),
                (
                    "A hall must hold at least {cap} guests: x adults and y children.",
                    "x + y ≥ {cap}",
                    ["x + y > {cap}", "x + y ≤ {cap}", "xy ≥ {cap}"],
                ),
                (
                    "A trader has ₦{cap}00 to spend on x pens at ₦100 each and y books at ₦300 each.",
                    "x + 3y ≤ {cap}",
                    ["3x + y ≤ {cap}", "x + 3y ≥ {cap}", "x + y ≤ {cap}"],
                ),
            ]
        )
        return Problem(
            f"{thing.format(cap=cap)} Which inequality shows this?",
            a.format(cap=cap),
            [
                simple(
                    "Turn the words into an inequality: give each amount its letter, then pick the right sign."
                ),
                "'At most' means ≤ and 'at least' means ≥.",
            ]
            + (
                [f"Cost: 100x + 300y ≤ {cap}00. Divide by 100: {a.format(cap=cap)}."]
                if "₦" in thing
                else [f"So: {a.format(cap=cap)}."]
            ),
            distractors=[item.format(cap=cap) for item in b],
            title="Forming inequalities",
        )

    while True:
        corners = [(0, 0), (r(3, 9), 0), (r(2, 6), r(2, 6)), (0, r(3, 9))]
        (x1, _), (x2, y2), (_, y3) = corners[1:]
        if x2 < x1 and (x2 - x1) * (y3 - y2) + x2 * y2 > 0:
            break
    p, q = r(1, 9), r(1, 9)
    values = [p * x + q * y for x, y in corners]

    if kind == 1:
        best = max(values)
        where = corners[values.index(best)]
        return Problem(
            f"The feasible region has vertices {', '.join(f'({x}, {y})' for x, y in corners[:-1])} and ({corners[-1][0]}, {corners[-1][1]}). "
            f"What is the maximum value of {linear([(p, 'x'), (q, 'y')])}?",
            best,
            [
                simple(
                    "The feasible region is where all the rules are true. The biggest value is always at a corner, so check every corner."
                ),
                "The maximum of a linear expression over the region occurs at a vertex.",
                "Values: "
                + ", ".join(
                    f"({x}, {y}) → {v}"
                    for (x, y), v in zip(corners, values, strict=True)
                )
                + ".",
                f"The maximum is {best}, at ({where[0]}, {where[1]}).",
            ],
            title="Maximum at a vertex",
        )

    if kind == 2:
        tri = [(r(1, 4), r(1, 4))]
        tri.append((tri[0][0] + r(2, 6), tri[0][1]))
        tri.append((tri[0][0], tri[0][1] + r(2, 6)))
        vals = [p * x + q * y for x, y in tri]
        best = min(vals)
        return Problem(
            f"The feasible region has vertices ({tri[0][0]}, {tri[0][1]}), ({tri[1][0]}, {tri[1][1]}) and ({tri[2][0]}, {tri[2][1]}). "
            f"What is the minimum value of C = {linear([(p, 'x'), (q, 'y')])}?",
            best,
            [
                simple(
                    "The smallest value is always at a corner of the region, so work it out at every corner."
                ),
                "Check C at each vertex.",
                "Values: "
                + ", ".join(
                    f"({x}, {y}) → {v}" for (x, y), v in zip(tri, vals, strict=True)
                )
                + ".",
                f"The minimum is {best}.",
            ],
            title="Minimum at a vertex",
        )

    p, q = r(2, 9) * 10, r(2, 9) * 10
    values = [p * x + q * y for x, y in corners]
    best = max(values)
    return Problem(
        f"A factory makes x chairs and y tables a day. The feasible region has vertices "
        f"{', '.join(f'({x}, {y})' for x, y in corners[:-1])} and ({corners[-1][0]}, {corners[-1][1]}). "
        f"Profit P = {p}x + {q}y naira. What is the maximum profit, in naira?",
        best,
        [
            simple(
                "The best profit is always at a corner of the region, so work out the profit at every corner."
            ),
            "Work out P at each vertex.",
            ", ".join(
                f"({x}, {y}) → {v}" for (x, y), v in zip(corners, values, strict=True)
            )
            + ".",
            f"The maximum profit is ₦{best}.",
        ],
        title="Maximum profit",
    )


# ------------------------------------------------------- algebraic fractions


def _over(top: str, bottom: str) -> str:
    top = top if top.lstrip("-").isalnum() else f"({top})"
    return f"{top}/({bottom})"


def algebraic_fraction_operations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b, c = rng.sample([v for v in range(-7, 8) if v], 3)

    if kind == 0:
        top = _quad(a + b, a * b)
        bottom = _quad(a + c, a * c)
        answer = _over(_f(b), _f(c))
        return Problem(
            f"Simplify ({top})/({bottom}).",
            answer,
            [
                simple(
                    "Factorise the top and the bottom first. Then cancel any bracket that is on both."
                ),
                f"Factorise: (({_f(a)})({_f(b)}))/(({_f(a)})({_f(c)})).",
                f"Cancel ({_f(a)}): {answer}.",
            ],
            distractors=[
                _over(_f(a), _f(c)),
                _over(_f(-b), _f(-c)),
                _over(_f(b), _f(a)),
            ],
            title="Simplifying by factorising",
        )

    if kind == 1:
        k = r(2, 7)
        top = (
            linear([(1, "x²"), (a, "x")])
            if rng.random() < 0.5
            else linear([(k, "x"), (k * a, "")])
        )
        if "x²" in top:
            answer = _over("x", _f(-a))
            wrong = [_over("x", _f(a)), _over(f"{k}x", _f(-a)), _over("1", _f(-a))]
            first = f"x({_f(a)})"
        else:
            answer = f"{k}/({_f(-a)})"
            wrong = [f"{k}/({_f(a)})", f"1/({_f(-a)})", f"{k}x/({_f(-a)})"]
            first = f"{k}({_f(a)})"
        bottom = _quad(0, -a * a)
        return Problem(
            f"Simplify ({top})/({bottom}).",
            answer,
            [
                simple(
                    "a² - b² = (a - b)(a + b). Use it to factorise, then cancel the common bracket."
                ),
                f"Numerator: {first}. Denominator: ({_f(a)})({_f(-a)}).",
                f"Cancel ({_f(a)}): {answer}.",
            ],
            distractors=wrong,
            title="Using the difference of two squares",
        )

    if kind == 2:
        p, q = r(1, 5), r(1, 5)
        op = rng.choice(["+", "-"])
        sign = 1 if op == "+" else -1
        top = linear([(p + sign * q, "x"), (p * b + sign * q * a, "")])
        bottom = _quad(a + b, a * b)
        answer = _over(top, bottom)
        wrong_top = linear([(p + sign * q, "x"), (p * a + sign * q * b, "")])
        return Problem(
            f"Simplify {p}/({_f(a)}) {op} {q}/({_f(b)}).",
            answer,
            [
                simple(
                    "To add or take away fractions, first give them the same bottom (denominator)."
                ),
                f"Common denominator ({_f(a)})({_f(b)}) = {bottom}.",
                f"Numerator: {p}({_f(b)}) {op} {q}({_f(a)}) = {top}.",
            ],
            distractors=[
                _over(wrong_top, bottom)
                if wrong_top != top
                else _over(top, _quad(a + b, -a * b)),
                f"{p + sign * q}/({_quad(a + b, a * b)})" if p + sign * q else "0",
                _over(top, linear([(2, "x"), (a + b, "")])),
            ],
            title="Adding and subtracting fractions",
        )

    k = r(2, 6)
    answer = f"{k}/({_f(-a)})"
    return Problem(
        f"Simplify ({linear([(k, 'x'), (k * b, '')])})/({_quad(0, -a * a)}) ÷ ({_f(b)})/({_f(a)}).",
        answer,
        [
            simple(
                "Dividing by a fraction is the same as multiplying by it turned upside down."
            ),
            f"Turn the division into multiplication by ({_f(a)})/({_f(b)}).",
            f"{k}({_f(b)})/(({_f(a)})({_f(-a)})) × ({_f(a)})/({_f(b)}) = {answer}.",
        ],
        distractors=[f"{k}/({_f(a)})", f"{k}({_f(b)})/({_f(-a)})", f"({_f(-a)})/{k}"],
        title="Dividing fractions",
    )


def algebraic_fraction_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b = rng.sample([v for v in range(-9, 10) if v], 2)
        while b == -a:
            b = rng.choice([v for v in range(-9, 10) if v and v != a])
        if rng.random() < 0.5:
            k = abs(a)
            answer = f"x = {k} or x = -{k}"
            return Problem(
                f"For which values of x is ({_f(b)})/({_quad(0, -k * k)}) undefined?",
                answer,
                [
                    simple(
                        "You cannot divide by 0, so a fraction has no value when its bottom is 0."
                    ),
                    f"A fraction is undefined when its denominator is 0: x² - {k * k} = 0.",
                    f"x² = {k * k}, so {answer}.",
                ],
                distractors=[f"x = {-b}", f"x = {k * k}", f"x = {k} only"],
                title="When a fraction is undefined",
            )
        answer = f"x = {-a} or x = {-b}" if -a < -b else f"x = {-b} or x = {-a}"
        return Problem(
            f"For which values of x is 5/({_quad(a + b, a * b)}) undefined?",
            answer,
            [
                simple(
                    "You cannot divide by 0, so a fraction has no value when its bottom is 0."
                ),
                f"Set the denominator to 0: ({_f(a)})({_f(b)}) = 0.",
                f"So {answer}.",
            ],
            distractors=[
                f"x = {min(a, b)} or x = {max(a, b)}",
                f"x = {a * b}",
                "x = 5",
            ],
            title="When a fraction is undefined",
        )

    if kind == 1:
        a, b = (
            rng.choice([v for v in range(-5, 6) if v]),
            rng.choice([v for v in range(-6, 7) if v]),
        )
        x = r(-4, 5)
        while x + b == 0:
            x += 1
        value = Fraction(x * x + a, x + b)
        return Problem(
            f"Find the value of ({_quad(0, a)})/({_f(b)}) when x = {x}. Give a fraction or whole number.",
            frac(value),
            [
                simple(
                    "Put the number in place of x, using brackets, in the top and in the bottom. Then divide."
                ),
                f"Numerator: {_p(x)}² {'+' if a >= 0 else '-'} {abs(a)} = {x * x + a}. Denominator: {x} {'+' if b >= 0 else '-'} {abs(b)} = {x + b}.",
                f"{x * x + a} ÷ {_p(x + b)} = {frac(value)}.",
            ],
            title="Substituting into a fraction",
        )

    if kind == 2:
        while True:
            p, q = r(1, 6), r(1, 6)
            a, b = rng.sample([v for v in range(-6, 7) if v], 2)
            if p != q and (q * a - p * b) % (p - q) == 0:
                x = (q * a - p * b) // (p - q)
                if x + a and x + b:
                    break
        return Problem(
            f"Solve {p}/({_f(a)}) = {q}/({_f(b)}).",
            x,
            [
                simple(
                    "When one fraction equals another, cross-multiply to clear the fractions, then solve."
                ),
                f"Cross-multiply: {p}({_f(b)}) = {q}({_f(a)}).",
                f"{linear([(p, 'x'), (p * b, '')])} = {linear([(q, 'x'), (q * a, '')])}, so "
                + (
                    f"x = {x}."
                    if p - q == 1
                    else f"{linear([(p - q, 'x')])} = {q * a - p * b} and x = {x}."
                ),
            ],
            title="Equations with fractions",
        )

    m, n = rng.choice([2, 3, 4]), rng.choice([2, 3, 5])
    while m == n:
        n = rng.choice([2, 3, 5])
    x, y = m * r(1, 5), n * r(1, 5)
    s, d = Fraction(x, m) + Fraction(y, n), Fraction(x, m) - Fraction(y, n)
    ask = rng.choice(["x", "y"])
    return Problem(
        f"Solve x/{m} + y/{n} = {frac(s)} and x/{m} - y/{n} = {frac(d)}. What is {ask}?",
        x if ask == "x" else y,
        [
            simple(
                "The fractions match, so adding (or subtracting) the equations gets rid of one letter."
            ),
            f"Add the equations: 2x/{m} = {frac(s + d)}, so x = {x}."
            if ask == "x"
            else f"Subtract the equations: 2y/{n} = {frac(s - d)}, so y = {y}.",
        ],
        title="Simultaneous equations with fractions",
    )


# ------------------------------------------------------------------- surds


SQUAREFREE = [2, 3, 5, 6, 7, 10, 11, 13]


def _surd(k: int, m: int) -> str:
    if k == 0:
        return "0"
    if m == 1:
        return str(k)
    lead = "" if k == 1 else "-" if k == -1 else str(k)
    return f"{lead}√{m}"


def surds_simplify(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    m = rng.choice(SQUAREFREE)

    if kind in (0, 1):
        k = r(2, 9 if kind == 0 else 12)
        n = k * k * m
        answer = _surd(k, m)
        return Problem(
            f"Write √{n} in its simplest form.",
            answer,
            [
                simple(
                    "Find the biggest perfect square (4, 9, 16, 25, ...) that divides the number, and take its root out."
                ),
                f"{n} = {k * k} × {m}, and {k * k} is a perfect square.",
                f"√{n} = √{k * k} × √{m} = {answer}.",
            ],
            distractors=[
                f"{m}√{k * k}",
                _surd(k * k, m),
                _surd(k + 1, m) if k + 1 != m else _surd(k - 1, m),
            ],
            title="Simplest form",
        )

    signs = [1] + [rng.choice([1, -1]) for _ in range(1 if kind == 2 else 2)]
    # Each term c√(j²m) equals cj√m.
    pieces, notes, total, radicands = [], [], 0, 0
    js = rng.sample(range(1, 6), len(signs))
    for i, (sign, j) in enumerate(zip(signs, js, strict=True)):
        c = rng.choice([1, 1, 2, 3])
        total += sign * c * j
        radicands += sign * j * j * m
        lead = "" if c == 1 else str(c)
        text = f"{lead}√{j * j * m}"
        pieces.append((" - " if sign < 0 else (" + " if i else "")) + text)
        if j > 1:
            notes.append(
                f"{text} = {lead} × {j}√{m} = {_surd(c * j, m)}"
                if lead
                else f"{text} = {j}√{m}"
            )
    if total <= 0 or not notes:
        return surds_simplify(rng, level)
    expression = "".join(pieces)
    answer = _surd(total, m)
    wrong_root = f"√{radicands}" if radicands > 0 else _surd(total + 3, m)
    return Problem(
        f"Simplify {expression}.",
        answer,
        [
            simple(
                "You can only add or take away like surds (the same number under the root). Simplify each one first."
            ),
            "Write each term as a multiple of √" + f"{m}: " + "; ".join(notes) + ".",
            f"Collect like surds: {answer}.",
        ],
        distractors=[_surd(total + 1, m), _surd(total + 2, m), wrong_root],
        title="Adding and subtracting surds",
    )


def surds_rationalise(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    m = rng.choice(SQUAREFREE)

    if kind == 0:
        while True:
            u, v = r(1, 4), r(1, 4)
            if u != v:
                break
        x, y, product = m * u * u, m * v * v, m * u * v
        return Problem(
            f"What is √{x} × √{y}?",
            product,
            [
                simple("√a × √b = √(a × b). Multiply the numbers under the roots."),
                f"√{x} × √{y} = √{x * y}.",
                f"{x * y} = {product}², so √{x * y} = {product}.",
            ],
            title="Multiplying surds",
        )

    if kind == 1:
        k = r(1, 6) * m
        answer = _surd(k // m, m)
        return Problem(
            f"Rationalise {k}/√{m}.",
            answer,
            [
                simple(
                    "To get the root out of the bottom, multiply the top and the bottom by that root."
                ),
                f"Multiply top and bottom by √{m}: {k}√{m}/{m}.",
                f"= {answer}.",
            ],
            distractors=[
                _surd(k, m),
                f"√{m}/{k // m}" if k // m > 1 else f"√{m}/{m}",
                _surd(k // m + 1, m),
            ],
            title="Rationalising a simple denominator",
        )

    if kind == 2:
        a = r(1, 9)
        if rng.random() < 0.5:
            return Problem(
                f"What is (√{m} + {a})(√{m} - {a})?",
                m - a * a,
                [
                    simple(
                        "(p + q)(p - q) = p² - q². The middle terms cancel, so the surd disappears."
                    ),
                    "(p + q)(p - q) = p² - q².",
                    f"{m} - {a * a} = {m - a * a}.",
                ],
                title="Conjugate pairs",
            )
        b = r(1, 4)
        return Problem(
            f"What is ({_surd(b, m)} + {a})({_surd(b, m)} - {a})?",
            b * b * m - a * a,
            [
                simple(
                    "(p + q)(p - q) = p² - q². The middle terms cancel, so the surd disappears."
                ),
                "(p + q)(p - q) = p² - q².",
                f"({_surd(b, m)})² - {a}² = {b * b * m} - {a * a} = {b * b * m - a * a}.",
            ],
            title="Conjugate pairs",
        )

    if kind == 3:
        a = r(1, 6)
        answer = f"{a * a + m} + {_surd(2 * a, m)}"
        return Problem(
            f"Expand ({a} + √{m})².",
            answer,
            [
                simple(
                    "Square the bracket like (a + b)² = a² + 2ab + b², remembering √m × √m = m."
                ),
                f"({a} + √{m})² = {a}² + 2 × {a} × √{m} + (√{m})².",
                f"= {a * a} + {_surd(2 * a, m)} + {m} = {answer}.",
            ],
            distractors=[
                f"{a * a + m} + {_surd(a, m)}",
                str(a * a + m),
                f"{a * a + m - 2 if a * a + m > 2 else a * a + m + 2} + {_surd(2 * a, m)}",
            ],
            title="Expanding with surds",
        )

    while True:
        a = r(2, 8)
        mm = rng.choice(SQUAREFREE)
        if a * a - mm in (1, -1) or (a * a - mm) and r(0, 1):
            break
    diff = a * a - mm
    sign = rng.choice(["-", "+"])
    conj = "+" if sign == "-" else "-"
    if abs(diff) == 1:
        top = f"{a} {conj} √{mm}"
        answer = top if diff == 1 else f"-{a} {'-' if conj == '+' else '+'} √{mm}"
    else:
        if diff > 0:
            answer = f"({a} {conj} √{mm})/{diff}"
        elif conj == "-":
            answer = f"(√{mm} - {a})/{-diff}"
        else:
            answer = f"-({a} + √{mm})/{-diff}"
    return Problem(
        f"Rationalise 1/({a} {sign} √{mm}).",
        answer,
        [
            simple(
                "Multiply the top and the bottom by the conjugate (the same two numbers with the opposite sign in the middle)."
            ),
            f"Multiply top and bottom by the conjugate {a} {conj} √{mm}.",
            f"Denominator: {a}² - {mm} = {diff}. So the result is {answer}.",
        ],
        distractors=[
            f"{a} {sign} √{mm}"
            if abs(diff) == 1
            else f"({a} {sign} √{mm})/{abs(diff)}",
            f"({a} {conj} √{mm})/{a * a + mm}",
            f"-{a} {conj} √{mm}"
            if abs(diff) == 1
            else f"({a} {conj} √{mm})/{-diff}"
            if diff < 0
            else f"{a} {conj} √{mm}",
        ],
        title="Rationalising with a conjugate",
    )


GENERATORS = {
    "sss2_logical_arguments": _wrap(logical_arguments, "Logical arguments"),
    "sss2_combined_inequalities": _wrap(combined_inequalities, "Inequalities"),
    "sss2_inequalities_two_variables": _wrap(
        inequalities_two_variables, "Inequalities in two variables"
    ),
    "sss2_linear_programming": _wrap(linear_programming, "Linear programming"),
    "sss2_algebraic_fraction_operations": _wrap(
        algebraic_fraction_operations, "Algebraic fractions"
    ),
    "sss2_algebraic_fraction_equations": _wrap(
        algebraic_fraction_equations, "Equations with fractions"
    ),
    "sss2_surds_simplify": _wrap(surds_simplify, "Simplifying surds"),
    "sss2_surds_rationalise": _wrap(surds_rationalise, "Rationalising surds"),
}
