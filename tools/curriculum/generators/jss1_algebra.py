"""Generated examples and questions: JSS1 algebraic expressions and simple
equations."""

from __future__ import annotations

import random

from ..qlib import Problem, both, build, commas, linear, signed, simple

LETTERS = "abcdkmnpqrtxy"


def _letter(rng: random.Random, *avoid: str) -> str:
    return rng.choice([c for c in LETTERS if c not in avoid])


def _paren(value: int) -> str:
    return f"({value})" if value < 0 else str(value)


# ------------------------------------------------------- letters for numbers


def algebraic_symbols(rng: random.Random, level: float) -> Problem:
    v = _letter(rng)
    w = _letter(rng, v)
    k = rng.randint(2, 9)
    m = rng.randint(2, 12)

    while m == k:
        m = rng.randint(2, 12)

    # (phrase, answer, distractors, explanation), easiest first.
    bank = [
        (
            f"{m} more than {v}",
            f"{v} + {m}",
            [f"{m}{v}", f"{v} - {m}", f"{m} - {v}"],
            "'More than' means add.",
        ),
        (
            f"{m} less than {v}",
            f"{v} - {m}",
            [f"{m} - {v}", f"{v} + {m}", f"{m}{v}"],
            f"'{m} less than {v}' starts with {v} and takes {m} away.",
        ),
        (
            f"{v} multiplied by {k}",
            f"{k}{v}",
            [f"{v} + {k}", f"{v}/{k}", f"{v}{k}"],
            "A number times a letter is written number first, with no × sign.",
        ),
        (
            f"{v} shared equally among {k} people",
            f"{v}/{k}",
            [f"{k}/{v}", f"{k}{v}", f"{v} - {k}"],
            "Sharing equally means dividing.",
        ),
        (
            f"the product of {v} and {w}",
            f"{v}{w}",
            [f"{v} + {w}", f"{v}/{w}", f"{v} - {w}"],
            "The product is the result of multiplying.",
        ),
        (
            f"{k} times {v}, then add {m}",
            f"{k}{v} + {m}",
            [f"{k}({v} + {m})", f"{k} + {v} + {m}", f"{m}{v} + {k}"],
            f"Multiply {v} by {k} first, then add {m}.",
        ),
        (
            f"{m} subtracted from {k} times {v}",
            f"{k}{v} - {m}",
            [f"{m} - {k}{v}", f"{k}({v} - {m})", f"{k}{v} + {m}"],
            f"Start with {k}{v}, then take {m} away.",
        ),
        (
            f"{k} times the sum of {v} and {m}",
            f"{k}({v} + {m})",
            [f"{k}{v} + {m}", f"{k} + {v} + {m}", f"{k}{v}{m}"],
            "Brackets show the sum is worked out first, then multiplied.",
        ),
        (
            f"half of {v}, minus {m}",
            f"{v}/2 - {m}",
            [f"({v} - {m})/2", f"2{v} - {m}", f"{m} - {v}/2"],
            f"Halve {v} first, then subtract {m}.",
        ),
        (
            f"the square of {v}, plus {k}",
            f"{v}² + {k}",
            [f"({v} + {k})²", f"2{v} + {k}", f"{v}{k}²"],
            f"The square of {v} is {v}².",
        ),
    ]
    contexts = [
        (
            (
                f"A pen costs {v} naira. Which expression gives the cost of {k} pens, "
                "in naira?"
            ),
            f"{k}{v}",
            [f"{v} + {k}", f"{v}/{k}", f"{k} - {v}"],
            f"{k} pens cost {k} lots of {v}.",
        ),
        (
            (
                f"Tunde is {v} years old. Which expression gives his age in {m} years' "
                "time?"
            ),
            f"{v} + {m}",
            [f"{v} - {m}", f"{m}{v}", f"{v}/{m}"],
            f"In {m} years he will be {m} years older.",
        ),
        (
            (
                f"A rope {v} m long is cut into {k} equal pieces. Which expression gives "
                "the length of each piece, in m?"
            ),
            f"{v}/{k}",
            [f"{k}{v}", f"{v} - {k}", f"{k}/{v}"],
            "Cutting into equal pieces is division.",
        ),
        (
            (
                f"A bus has {v} rows of {k} seats and {m} extra seats at the back. Which "
                "expression gives the number of seats?"
            ),
            f"{k}{v} + {m}",
            [f"{k}({v} + {m})", f"{v} + {k} + {m}", f"{m}{v} + {k}"],
            f"{v} rows of {k} make {k}{v} seats; add the {m} extra seats.",
        ),
        (
            (
                f"Ngozi had {v} naira. She bought {k} oranges at {m} naira each. Which "
                "expression gives the money she has left, in naira?"
            ),
            f"{v} - {k * m}",
            [f"{v} - {k} - {m}", f"{k * m} - {v}", f"{v} + {k * m}"],
            f"The oranges cost {k} × {m} = {k * m} naira, taken from {v}.",
        ),
    ]

    if rng.random() < 0.3:
        prompt, answer, wrong, reason = contexts[
            min(len(contexts) - 1, int(level * len(contexts)))
        ]
    else:
        position = min(len(bank) - 1, int(level * len(bank)))
        phrase, answer, wrong, reason = bank[
            rng.randint(max(0, position - 1), position)
        ]
        prompt = f"Which expression means '{phrase}'?"

    return Problem(
        prompt,
        answer,
        [
            simple("Read the words slowly and turn each part into maths."),
            reason,
            f"So the expression is {answer}.",
        ],
        distractors=wrong,
        title="Writing an expression",
    )


# ---------------------------------------------------------------- substitution


def substitution(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = _letter(rng, "x")
    w = _letter(rng, v, "x")

    if level < 0.2:
        a, b, n = r(2, 9), r(1, 20), r(2, 12)
        text, value = f"{a}{v} + {b}", a * n + b
        given = f"{v} = {n}"
        steps = [
            f"{a}{v} means {a} × {v}. Replace {v} with {n}: {a} × {n} + {b}.",
            f"Multiply before adding: {a} × {n} = {a * n}.",
            f"Then add: {a * n} + {b} = {value}.",
        ]
    elif level < 0.4:
        a, b, n, m = r(2, 9), r(2, 9), r(2, 12), r(1, 9)
        text, value = f"{a}{v} - {b}{w}", a * n - b * m
        given = f"{v} = {n} and {w} = {m}"
        steps = [
            (
                f"{a}{v} means {a} × {v}, and {b}{w} means {b} × {w}. Replace "
                f"each letter with its number: {a} × {n} - {b} × {m}."
            ),
            f"Do both multiplications first: {a} × {n} = {a * n} and {b} × {m} = {b * m}.",
            f"Then take away: {a * n} - {b * m} = {value}.",
        ]
    elif level < 0.6:
        a, b, n = r(2, 9), r(1, 20), -r(1, 9)
        text, value = f"{a}{v} + {b}", a * n + b
        given = f"{v} = {n}"
        steps = [
            both(
                f"Replace {v} with {n}. Put the negative number in brackets so "
                f"the signs do not get mixed up: {a} × ({n}) + {b}.",
                f"Substitute {v} = {n}: {a} × ({n}) + {b}.",
            ),
            both(
                f"Multiply first. A positive times a negative is negative: "
                f"{a} × ({n}) = {a * n}.",
                f"Multiply first: {a} × ({n}) = {a * n}.",
            ),
            f"Then add: {a * n} + {b} = {value}.",
        ]
    elif level < 0.8:
        a, n, b = r(2, 5), r(-6, 6), r(1, 9)

        while n == 0:
            n = r(-6, 6)

        text, value = f"{a}{v}² - {b}", a * n * n - b
        given = f"{v} = {n}"
        steps = [
            (f"{a}{v}² means {a} × {v} × {v}. Only {v} is squared, not the {a}."),
            (
                f"Square first (powers come before ×): {v}² = {_paren(n)} × "
                f"{_paren(n)} = {n * n}."
                + (" A negative times a negative is positive." if n < 0 else "")
            ),
            f"Then multiply: {a} × {n * n} = {a * n * n}.",
            f"Then take away: {a * n * n} - {b} = {value}.",
        ]
    else:
        fixed = r(2, 8) * 100
        rate = r(1, 6) * 50
        k = r(3, 15)
        value = fixed + rate * k
        return Problem(
            f"A taxi charges ₦{fixed} plus ₦{rate} for each kilometre, so the fare "
            f"for {v} km is {fixed} + {rate}{v} naira. What is the fare, in naira, "
            f"for {k} km?",
            value,
            [
                f"The letter {v} stands for the number of kilometres. Here {v} = {k}.",
                f"Replace {v} with {k}: {fixed} + {rate} × {k}.",
                f"Multiply first: {rate} × {k} = {commas(rate * k)}.",
                (
                    f"Then add the fixed charge: {fixed} + {commas(rate * k)} = "
                    f"{commas(value)}."
                ),
            ],
            shown=f"₦{commas(value)}",
            title="Using a formula",
        )

    return Problem(
        f"Find the value of {text} when {given}.",
        value,
        steps,
        title="Substituting values",
    )


# ------------------------------------------------------------- like terms


def like_terms(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = _letter(rng)
    w = _letter(rng, v)

    def nonzero(low: int, high: int) -> int:
        value = 0

        while value == 0:
            value = r(low, high)

        return value

    if level < 0.25:
        a, b, c = r(2, 12), r(2, 12), r(1, 9)
        total = a + b - c

        if total <= 1:
            a += 5
            total = a + b - c

        prompt = f"Simplify {a}{v} + {b}{v} - {c}{v}."
        answer = linear([(total, v)])
        wrong = [linear([(a + b + c, v)]), str(total), f"{total}{v}²"]
        steps = [
            both(
                f"All the terms have the same letter, {v}, so they are like terms. "
                f"Think of {v} as one mango: {a} mangoes + {b} mangoes - {c} "
                "mangoes.",
                f"All the terms are like terms (they all have {v}).",
            ),
            (
                f"Work with the numbers in front and keep the letter: {a} + {b} - "
                f"{c} = {total}."
            ),
            f"So the answer is {answer}.",
        ]
    elif level < 0.75:
        hard = level >= 0.5

        while True:
            a, c = nonzero(-9, 12) if hard else r(2, 12), r(2, 9)
            b, d = nonzero(-9, 9) if hard else r(1, 9), r(1, 9) * rng.choice([1, -1])

            if a + c != 0 and b + d != 0:
                break

        prompt = (
            f"Simplify {linear([(a, v), (b, w)])}"
            f"{' + ' if c > 0 else ' - '}{linear([(abs(c), v)])}"
            f"{' + ' if d > 0 else ' - '}{linear([(abs(d), w)])}."
        )
        answer = linear([(a + c, v), (b + d, w)])
        wrong = [
            linear([(a + c, v), (b - d, w)]),
            linear([(a - c, v), (b + d, w)]),
            linear([(a + b + c + d, v + w)]),
        ]
        steps = [
            simple(
                "Like terms have the same letter. Each term takes the sign in "
                f"front of it. Group the {v} terms together and the {w} terms "
                "together."
            ),
            (
                f"Collect the {v} terms: {a} + {_paren(c)} = {a + c}, giving "
                f"{linear([(a + c, v)])}."
            ),
            (
                f"Collect the {w} terms: {b} + {_paren(d)} = {b + d}, giving "
                f"{linear([(b + d, w)])}."
            ),
            (
                f"{v} and {w} are different letters (like mangoes and oranges), "
                f"so they cannot be joined. The answer is {answer}."
            ),
        ]
    else:
        while True:
            a, b = nonzero(-6, 9), nonzero(-9, 9)
            c, d = nonzero(-6, 6), nonzero(-9, 9)

            if a + c != 0 and b + d != 0:
                break

        e = nonzero(-9, 9)
        terms = [(a, f"{v}²"), (b, v), (c, f"{v}²"), (d, v), (e, "")]
        prompt = "Simplify " + linear(terms) + "."

        answer = linear([(a + c, f"{v}²"), (b + d, v), (e, "")])
        wrong = [
            linear([(a + b + c + d, f"{v}²"), (e, "")]),
            linear([(a + c, f"{v}²"), (b - d, v), (e, "")]),
            linear([(a + c + b + d + e, v)]),
        ]
        steps = [
            (
                f"{v}² and {v} are not like terms. {v}² means {v} × {v}, which "
                f"is a different thing from {v}. So collect them separately."
            ),
            f"The {v}² terms: {a} + {_paren(c)} = {a + c}.",
            f"The {v} terms: {b} + {_paren(d)} = {b + d}.",
            (
                f"The plain number {e} has no like term, so it stays as it is. "
                f"Write the {v}² term first, then the {v} term, then the number: "
                f"{answer}."
            ),
        ]

    return Problem(
        prompt, answer, steps, distractors=wrong, title="Collecting like terms"
    )


# ------------------------------------------------------------- brackets


def expanding_brackets(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = _letter(rng)

    if level < 0.3:
        k, a, b = r(2, 9), r(1, 6), r(1, 12)
        sign = rng.choice([1, -1])
        inside = linear([(a, v), (sign * b, "")])
        prompt = f"Expand {k}({inside})."
        answer = linear([(k * a, v), (k * sign * b, "")])
        wrong = [
            linear([(k * a, v), (sign * b, "")]),
            linear([(a, v), (k * sign * b, "")]),
            linear([(k * a, v), (-k * sign * b, "")]),
        ]
        steps = [
            simple(
                f"{k}({inside}) means {k} times everything inside the bracket. "
                f"Think of {k} bags, each holding {inside}."
            ),
            (
                f"Multiply the first term by {k}: {k} × {linear([(a, v)])} = "
                f"{linear([(k * a, v)])}."
            ),
            (
                f"Multiply the second term by {k}, keeping its sign: {k} × "
                f"{_paren(sign * b)} = {k * sign * b}."
            ),
            f"Put them together: {answer}.",
        ]
    elif level < 0.55:
        k, a, b = r(2, 9), r(1, 6), r(1, 12)
        sign = rng.choice([1, -1])
        inside = linear([(a, v), (sign * b, "")])
        prompt = f"Expand -{k}({inside})."
        answer = linear([(-k * a, v), (-k * sign * b, "")])
        wrong = [
            linear([(-k * a, v), (k * sign * b, "")]),
            linear([(k * a, v), (-k * sign * b, "")]),
            linear([(-k * a, v), (sign * b, "")]),
        ]
        steps = [
            both(
                f"Multiply every term inside by -{k}. Remember the sign rules: "
                "negative × positive = negative, and negative × negative = "
                "positive.",
                f"Multiply every term by -{k}, minding the signs.",
            ),
            f"First term: -{k} × {linear([(a, v)])} = {linear([(-k * a, v)])}.",
            (
                f"Second term: -{k} × {_paren(sign * b)} = {-k * sign * b}."
                + (
                    " Two negatives make a positive."
                    if sign < 0
                    else " A negative times a positive is negative."
                )
            ),
            f"Put them together: {answer}.",
        ]
    else:
        k1, a1, b1 = r(2, 6), r(1, 5), r(-9, 9)
        k2, a2, b2 = r(2, 6), r(1, 5), r(-9, 9)
        k2 *= -1 if level >= 0.8 else 1

        if b1 == 0:
            b1 = 3

        if b2 == 0:
            b2 = -2

        x_total = k1 * a1 + k2 * a2
        n_total = k1 * b1 + k2 * b2

        if x_total == 0:
            a1 += 1
            x_total = k1 * a1 + k2 * a2

        joiner = " + " if k2 > 0 else " - "
        prompt = (
            f"Simplify {k1}({linear([(a1, v), (b1, '')])}){joiner}"
            f"{abs(k2)}({linear([(a2, v), (b2, '')])})."
        )
        answer = linear([(x_total, v), (n_total, "")])
        wrong = [
            linear([(x_total, v), (k1 * b1 - k2 * b2, "")]),
            linear([(k1 * a1 - k2 * a2, v), (n_total, "")]),
            linear([(a1 + a2, v), (b1 + b2, "")]),
        ]
        steps = [
            simple(
                "Remove each bracket by multiplying everything inside by the "
                "number in front of it."
            ),
            (
                f"First bracket: {k1} × {linear([(a1, v)])} = "
                f"{linear([(k1 * a1, v)])} and {k1} × {_paren(b1)} = {k1 * b1}, "
                f"giving {linear([(k1 * a1, v), (k1 * b1, '')])}."
            ),
            (
                f"Second bracket: the number in front is {k2}"
                + (" (the minus sign belongs to it)" if k2 < 0 else "")
                + f". {k2} × {linear([(a2, v)])} = {linear([(k2 * a2, v)])} and "
                f"{k2} × {_paren(b2)} = {k2 * b2}, giving "
                f"{linear([(k2 * a2, v), (k2 * b2, '')])}."
            ),
            (
                f"Collect like terms. The {v} terms: {k1 * a1} + {_paren(k2 * a2)}"
                f" = {x_total}. The numbers: {k1 * b1} + {_paren(k2 * b2)} = "
                f"{n_total}."
            ),
            f"So the answer is {answer}.",
        ]

    return Problem(prompt, answer, steps, distractors=wrong, title="Removing brackets")


# ---------------------------------------------------------------- open sentences


def open_sentences(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    x = r(2, 12 + int(30 * level))

    if level < 0.2:
        a = r(5, 60)
        return Problem(
            f"Find the missing number: □ + {a} = {x + a}.",
            x,
            [
                simple(f"Ask: what number, added to {a}, makes {x + a}?"),
                both(
                    f"Taking away undoes adding. So take {a} away from "
                    f"{x + a}: {x + a} - {a} = {x}.",
                    f"{x + a} - {a} = {x}.",
                ),
                f"Check: {x} + {a} = {x + a}. ✓",
            ],
            title="Finding the missing number",
        )

    if level < 0.4:
        a = r(3, 12)
        if rng.random() < 0.5:
            return Problem(
                f"Find the missing number: {a} × □ = {a * x}.",
                x,
                [
                    simple(f"Ask: {a} times what number makes {a * x}?"),
                    both(
                        (
                            f"Dividing undoes multiplying. So divide: {a * x} ÷ {a} = {x}."
                        ),
                        f"{a * x} ÷ {a} = {x}.",
                    ),
                    f"Check: {a} × {x} = {a * x}. ✓",
                ],
                title="Finding the missing number",
            )
        return Problem(
            f"Find the missing number: {a * x} ÷ □ = {a}.",
            x,
            [
                simple(f"Ask: {a * x} divided by what number gives {a}?"),
                both(
                    f"If {a * x} shared into some groups gives {a} in each, the "
                    f"number of groups is {a * x} ÷ {a} = {x}.",
                    f"{a * x} ÷ {a} = {x}.",
                ),
                f"Check: {a * x} ÷ {x} = {a}. ✓",
            ],
            title="Finding the missing number",
        )

    if level < 0.7:
        a, b = r(2, 9), r(1, 20)
        return Problem(
            f"Find the missing number: {a} × □ + {b} = {a * x + b}.",
            x,
            [
                both(
                    f"Two things happened to the box: it was multiplied by {a}, "
                    f"then {b} was added. Undo them in reverse order.",
                    "Undo the steps in reverse order.",
                ),
                (
                    f"Undo the + {b} by taking away {b}: {a * x + b} - {b} = "
                    f"{a * x}. So {a} × □ = {a * x}."
                ),
                f"Undo the × {a} by dividing: {a * x} ÷ {a} = {x}.",
                f"Check: {a} × {x} + {b} = {a * x} + {b} = {a * x + b}. ✓",
            ],
            title="An open sentence with two steps",
        )

    a, b = r(2, 6), r(1, 9)
    big = a * x
    return Problem(
        f"Find the missing number: □ ÷ {a} - {b} = {x - b}.",
        big,
        [
            both(
                f"Two things happened to the box: it was divided by {a}, then {b} "
                "was taken away. Undo them in reverse order.",
                "Undo the steps in reverse order.",
            ),
            (f"Undo the - {b} by adding {b}: {x - b} + {b} = {x}. So □ ÷ {a} = {x}."),
            f"Undo the ÷ {a} by multiplying: {x} × {a} = {big}.",
            f"Check: {big} ÷ {a} = {x}, and {x} - {b} = {x - b}. ✓",
        ],
        title="An open sentence with two steps",
    )


# ---------------------------------------------------------------- equations


def one_step_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = _letter(rng)
    kind = min(3, int(level * 4))
    x = r(-15, 30) if level >= 0.4 else r(2, 30)

    if x == 0:
        x = 7

    if kind == 0:
        a = r(3, 40)
        prompt, steps = (
            f"Solve {v} + {a} = {x + a}.",
            [
                both(
                    f"{a} was added to {v}. To undo adding, take away. Take {a} "
                    f"from both sides to keep the balance: {v} = {x + a} - {a} = "
                    f"{x}.",
                    f"Take {a} from both sides: {v} = {x + a} - {a} = {x}.",
                ),
                f"Check: {_paren(x)} + {a} = {x + a}. ✓",
            ],
        )
    elif kind == 1:
        a = r(3, 25)
        prompt, steps = (
            f"Solve {v} - {a} = {x - a}.",
            [
                both(
                    f"{a} was taken away from {v}. To undo taking away, add. Add "
                    f"{a} to both sides to keep the balance: {v} = {_paren(x - a)} "
                    f"+ {a} = {x}.",
                    f"Add {a} to both sides: {v} = {_paren(x - a)} + {a} = {x}.",
                ),
                f"Check: {_paren(x)} - {a} = {x - a}. ✓",
            ],
        )
    elif kind == 2:
        a = r(2, 12) * rng.choice([1, 1, -1])
        prompt, steps = (
            f"Solve {a}{v} = {a * x}.",
            [
                both(
                    f"{a}{v} means {a} × {v}. To undo multiplying, divide. Divide "
                    f"both sides by {a}: {v} = {a * x} ÷ {_paren(a)} = {x}.",
                    f"Divide both sides by {a}: {v} = {a * x} ÷ {_paren(a)} = {x}.",
                ),
                f"Check: {a} × {_paren(x)} = {a * x}. ✓",
            ],
        )
    else:
        a = r(2, 9)
        prompt, steps = (
            f"Solve {v}/{a} = {x}.",
            [
                both(
                    f"{v}/{a} means {v} ÷ {a}. To undo dividing, multiply. "
                    f"Multiply both sides by {a}: {v} = {_paren(x)} × {a} = "
                    f"{x * a}.",
                    f"Multiply both sides by {a}: {v} = {_paren(x)} × {a} = {x * a}.",
                ),
                f"Check: {x * a} ÷ {a} = {x}. ✓",
            ],
        )
        x = x * a

    return Problem(
        f"{prompt} Give the value of {v}.",
        x,
        steps,
        shown=f"{v} = {x}",
        title="Solving a one-step equation",
    )


def two_step_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    v = _letter(rng)
    x = r(1, 15) if level < 0.5 else r(-9, 15)

    if level < 0.25:
        a, b = r(2, 9), r(1, 20)
        c = a * x + b
        prompt = f"Solve {a}{v} + {b} = {c}."
        steps = [
            simple(
                f"Look at what was done to {v}: it was multiplied by {a}, then {b} "
                "was added. We undo these in reverse order, so we deal "
                f"with the + {b} first."
            ),
            both(
                f"The opposite of adding {b} is taking away {b}. Take {b} from "
                f"both sides: {a}{v} = {c} - {b} = {c - b}.",
                f"Take {b} from both sides: {a}{v} = {c} - {b} = {c - b}.",
            ),
            both(
                f"The opposite of multiplying by {a} is dividing by {a}. Divide "
                f"both sides by {a}: {v} = {c - b} ÷ {a} = {x}.",
                f"Divide both sides by {a}: {v} = {c - b} ÷ {a} = {x}.",
            ),
            f"Check: {a} × {_paren(x)} + {b} = {a * x} + {b} = {c}. ✓",
        ]
    elif level < 0.5:
        a, b = r(2, 9), r(1, 20)
        c = a * x - b
        prompt = f"Solve {a}{v} - {b} = {c}."
        steps = [
            simple(
                f"Look at what was done to {v}: it was multiplied by {a}, then {b} "
                "was taken away. We undo these in reverse order, so we "
                f"deal with the - {b} first."
            ),
            both(
                f"The opposite of taking away {b} is adding {b}. Add {b} to both "
                f"sides: {a}{v} = {c} + {b} = {c + b}.",
                f"Add {b} to both sides: {a}{v} = {c} + {b} = {c + b}.",
            ),
            both(
                f"The opposite of multiplying by {a} is dividing by {a}. Divide "
                f"both sides by {a}: {v} = {c + b} ÷ {a} = {x}.",
                f"Divide both sides by {a}: {v} = {c + b} ÷ {a} = {x}.",
            ),
            f"Check: {a} × {_paren(x)} - {b} = {a * x} - {b} = {c}. ✓",
        ]
    elif level < 0.7:
        a, b = r(2, 6), r(-9, 9)

        if b == 0:
            b = 4

        c = a * (x + b)
        inside = linear([(1, v), (b, "")])
        undo = (
            f"The opposite of adding {b} is taking away {b}. Take {b} from both "
            f"sides: {v} = {c // a} - {b} = {x}."
            if b > 0
            else f"The opposite of taking away {-b} is adding {-b}. Add {-b} to "
            f"both sides: {v} = {_paren(c // a)} + {-b} = {x}."
        )
        prompt = f"Solve {a}({inside}) = {c}."
        steps = [
            simple(
                f"{a}({inside}) means {a} times the whole of ({inside}). The last "
                f"thing done was multiplying by {a}, so undo that first."
            ),
            (
                f"Divide both sides by {a}: {inside} = {c} ÷ {a} = {c // a}. "
                "Now it is a one-step equation."
            ),
            undo,
            (
                f"Check: {_paren(x)} {'+' if b > 0 else '-'} {abs(b)} = "
                f"{x + b}, and {a} × {_paren(x + b)} = {c}. ✓"
            ),
        ]
    else:
        a, c = r(3, 9), r(1, 8)

        if a == c:
            a += 1

        if a < c:
            a, c = c, a

        b = r(-15, 15)
        d = (a - c) * x + b
        left = linear([(a, v), (b, "")])
        right = linear([(c, v), (d, "")])
        small = linear([(c, v)])
        rest = linear([(a - c, v)])
        prompt = f"Solve {left} = {right}."
        steps = [
            both(
                f"{v} is on both sides. We want it on one side only. {small} is "
                f"the smaller {v} term, so take {small} away from both sides. "
                f"{left} - {small} = {right} - {small}, which leaves "
                f"{linear([(a - c, v), (b, '')])} = {d}.",
                f"Take {small} from both sides: {linear([(a - c, v), (b, '')])} = {d}.",
            ),
        ]

        if b > 0:
            steps.append(
                f"Now take {b} from both sides, to leave the {v} term alone: "
                f"{rest} = {d} - {b} = {d - b}."
            )
        elif b < 0:
            steps.append(
                f"Now add {-b} to both sides, to leave the {v} term alone: "
                f"{rest} = {_paren(d)} + {-b} = {d - b}."
            )

        if a - c > 1:
            steps.append(
                f"Divide both sides by {a - c}: {v} = {d - b} ÷ {a - c} = {x}."
            )

        steps.append(
            f"Check both sides with {v} = {x}. Left: {a} × {_paren(x)}"
            f"{signed(b) if b else ''} = {a * x + b}. Right: "
            f"{_coefficient(c)}{_paren(x)}{signed(d) if d else ''} = {c * x + d}. "
            "They are equal. ✓"
        )

    return Problem(
        f"{prompt} Give the value of {v}.",
        x,
        steps,
        shown=f"{v} = {x}",
        title="Solving a two-step equation",
    )


def _coefficient(value: int) -> str:
    """'3 × ' before a bracketed value, or nothing when the coefficient is 1."""

    return "" if value == 1 else f"{value} × "


def equation_word_problems(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        n, a, b = r(3, 20), r(2, 9), r(1, 30)
        result = a * n + b
        return Problem(
            f"I think of a number, multiply it by {a} and add {b}. The answer is "
            f"{result}. What is the number?",
            n,
            [
                "We do not know the number, so call it n.",
                (
                    f"Turn the words into an equation. 'Multiply it by {a}' gives "
                    f"{a}n. 'Add {b}' gives {a}n + {b}. 'The answer is {result}' "
                    f"gives {a}n + {b} = {result}."
                ),
                f"Undo the + {b}: take {b} from both sides. {a}n = {result - b}.",
                f"Undo the × {a}: divide both sides by {a}. n = {result - b} ÷ {a} = {n}.",
                f"Check with the story: {n} × {a} = {a * n}, and {a * n} + {b} = {result}. ✓",
            ],
            title="Think of a number",
        )

    if kind == 1:
        n, k = r(5, 60), rng.choice([3, 4, 5])
        total = k * n + k * (k - 1) // 2
        return Problem(
            f"The sum of {k} consecutive whole numbers is {total}. What is the "
            "smallest of them?",
            n,
            [
                simple(
                    "Consecutive means one after the other, like 7, 8, 9. Each "
                    "number is 1 more than the one before."
                ),
                (
                    "Call the smallest number n. Then the numbers are "
                    + ", ".join(["n"] + [f"n + {i}" for i in range(1, k)])
                    + "."
                ),
                (
                    f"Add them: there are {k} n's and the plain numbers add to "
                    f"{k * (k - 1) // 2}. So the sum is {k}n + {k * (k - 1) // 2}."
                ),
                (
                    f"The sum is {total}, so {k}n + {k * (k - 1) // 2} = {total}. "
                    f"Take {k * (k - 1) // 2} from both sides: {k}n = "
                    f"{total - k * (k - 1) // 2}. Divide by {k}: n = {n}."
                ),
                (
                    "Check: "
                    + " + ".join(str(n + i) for i in range(k))
                    + f" = {total}. ✓"
                ),
            ],
            title="Consecutive numbers",
        )

    if kind == 2:
        age, times = r(4, 15), r(2, 5)
        total = age * (times + 1)
        return Problem(
            f"Chidi's father is {times} times as old as Chidi. Their ages add up "
            f"to {total} years. How old is Chidi, in years?",
            age,
            [
                (
                    f"We do not know Chidi's age, so call it c. His father is "
                    f"{times} times as old, so the father's age is {times}c."
                ),
                f"Their ages add up to {total}: c + {times}c = {total}.",
                (
                    f"c is the same as 1c. So c + {times}c = {times + 1}c, and "
                    f"{times + 1}c = {total}."
                ),
                f"Divide both sides by {times + 1}: c = {total} ÷ {times + 1} = {age}.",
                (
                    f"Check: the father is {times} × {age} = {times * age}, and "
                    f"{age} + {times * age} = {total}. ✓"
                ),
            ],
            title="Ages",
        )

    if kind == 3:
        width, extra = r(3, 20), r(2, 15)
        perimeter = 2 * (2 * width + extra)
        return Problem(
            f"A rectangle is {extra} cm longer than it is wide. Its perimeter is "
            f"{perimeter} cm. What is its width, in cm?",
            width,
            [
                (
                    f"Call the width w cm. The length is {extra} cm more, so the "
                    f"length is w + {extra}."
                ),
                (
                    "The perimeter is the distance all the way round: width + "
                    "length + width + length. So "
                    f"w + (w + {extra}) + w + (w + {extra}) = {perimeter}."
                ),
                f"Collect like terms: 4w + {2 * extra} = {perimeter}.",
                (
                    f"Take {2 * extra} from both sides: 4w = "
                    f"{perimeter - 2 * extra}. Divide by 4: w = {width}."
                ),
                (
                    f"Check: the length is {width + extra} cm, and {width} + "
                    f"{width + extra} + {width} + {width + extra} = {perimeter}. ✓"
                ),
            ],
            title="Perimeter",
        )

    pencil = r(2, 20) * 10
    more = r(5, 30) * 10
    pens, pencils = r(2, 4), r(2, 5)
    total = pens * (pencil + more) + pencils * pencil
    return Problem(
        f"A pen costs ₦{more} more than a pencil. {pens} pens and {pencils} pencils "
        f"cost ₦{commas(total)} altogether. How much does one pencil cost, in "
        "naira?",
        pencil,
        [
            (
                f"Call the cost of one pencil p naira. A pen costs ₦{more} more, "
                f"so one pen costs p + {more}."
            ),
            (
                f"{pens} pens cost {pens}(p + {more}) = {pens}p + {pens * more}. "
                f"{pencils} pencils cost {pencils}p."
            ),
            (
                f"Altogether: {pens}p + {pens * more} + {pencils}p = {total}. "
                f"Collect the p terms: {pens + pencils}p + {pens * more} = {total}."
            ),
            (
                f"Take {pens * more} from both sides: {pens + pencils}p = "
                f"{total - pens * more}. Divide by {pens + pencils}: p = {pencil}."
            ),
            (
                f"Check: a pen costs {pencil} + {more} = {pencil + more}. "
                f"{pens} × {pencil + more} + {pencils} × {pencil} = "
                f"{pens * (pencil + more)} + {pencils * pencil} = {commas(total)}. ✓"
            ),
        ],
        shown=f"₦{pencil}",
        title="Shopping",
    )


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


GENERATORS = {
    "jss1_algebraic_symbols": _wrap(algebraic_symbols, "Writing an expression"),
    "jss1_substitution": _wrap(substitution, "Substituting values"),
    "jss1_like_terms": _wrap(like_terms, "Collecting like terms"),
    "jss1_expanding_brackets": _wrap(expanding_brackets, "Removing brackets"),
    "jss1_open_sentences": _wrap(open_sentences, "Open sentences"),
    "jss1_one_step_equations": _wrap(one_step_equations, "One-step equations"),
    "jss1_two_step_equations": _wrap(two_step_equations, "Two-step equations"),
    "jss1_equation_word_problems": _wrap(equation_word_problems, "Word problems"),
}
