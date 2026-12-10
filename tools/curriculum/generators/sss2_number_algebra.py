"""Generated examples and questions: SS2 logarithms of small numbers,
percentage error, sequences and series, simultaneous linear and quadratic
equations, and gradients."""

from __future__ import annotations

import random
from dataclasses import replace
from fractions import Fraction

from ..qlib import Problem, build, commas, dec, dstr, frac, linear, simple

BAR = "̄"
LOGS = {
    "1.5": "0.1761",
    "2": "0.3010",
    "2.5": "0.3979",
    "3": "0.4771",
    "3.5": "0.5441",
    "4": "0.6021",
    "4.5": "0.6532",
    "5": "0.6990",
    "6": "0.7782",
    "7": "0.8451",
    "8": "0.9031",
    "9": "0.9542",
}


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, _tidy(maker), title=title, avoid=avoid)

    return generate


def _tidy(maker):
    """Write exact fractional answers as decimals, and re-roll a problem
    whose rounded answer ends in '.0'."""

    def make(rng: random.Random, level: float) -> Problem:
        while True:
            problem = maker(rng, level)

            if (
                isinstance(problem.answer, Fraction)
                and (problem.answer * 10**4).denominator == 1
            ):
                problem = replace(problem, answer=dstr(problem.answer))

            if not str(problem.answer).endswith(".0"):
                return problem

    return make


def _n(value: Fraction | int) -> str:
    value = Fraction(value)
    whole = int(value)
    return commas(whole) + dstr(value - whole)[1:] if value != whole else commas(whole)


def _bar(value: Fraction) -> str:
    """A logarithm in bar notation: -1.5229 -> 2̄.4771."""

    char = value.numerator // value.denominator
    mantissa = value - char
    digits = f"{int(mantissa * 10000):04d}"
    return f"{-char}{BAR}.{digits}" if char < 0 else f"{char}.{digits}"


def _th(n: int) -> str:
    """Ordinal: 1st, 2nd, 3rd, 4th, 11th, 22nd."""

    suffix = (
        "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    )
    return f"{n}{suffix}"


def _p(value) -> str:
    text = frac(value) if isinstance(value, Fraction) else str(value)
    return f"({text})" if text.startswith("-") else text


# --------------------------------------------------- logs of small numbers


def logs_less_than_one(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        zeros = r(0, 4)
        digits = str(r(1, 9)) + "".join(str(r(0, 9)) for _ in range(r(0, 1)))
        digits += str(r(1, 9)) if rng.random() < 0.5 else ""
        text = "0." + "0" * zeros + digits
        char = -(zeros + 1)
        return Problem(
            f"What is the characteristic of log {text}? Write it as a negative whole number, for example -2.",
            char,
            [
                simple(
                    "The characteristic is the power of 10 when the number is written as (a number from 1 to 10) × 10 to a power."
                ),
                f"{text} = {digits[0]}{'.' + digits[1:] if len(digits) > 1 else ''} ÷ {_n(10**-char)}, which is between 10^{char} and 10^{char + 1}.",
                f"The characteristic is the power of ten: {char}.",
            ],
            title="Characteristic of a small number",
        )

    if kind == 1:
        number, mantissa = rng.choice(list(LOGS.items()))
        power = r(1, 4)
        value = Fraction(number) / 10**power
        log = Fraction(mantissa) - power
        text = dstr(value)
        return Problem(
            f"log {number} = {mantissa}. Which is log {text}?",
            _bar(log),
            [
                simple(
                    "The log of a small number = a negative whole number (the bar part) + the log of its digits (the decimal part)."
                ),
                f"{text} = {number} ÷ {_n(10**power)}.",
                f"log {text} = -{power} + {mantissa} = {_bar(log)}.",
            ],
            distractors=[
                _bar(log - 1),
                f"-{power}.{mantissa[2:]}",
                _bar(log + 1) if log + 1 < 0 else f"{power}.{mantissa[2:]}",
            ],
            title="Bar notation",
        )

    if kind == 2:
        a = Fraction(-r(1, 4)) + Fraction(r(1000, 9999), 10000)
        b = Fraction(-r(1, 4)) + Fraction(r(1000, 9999), 10000)
        if rng.random() < 0.5:
            total = a + b
            return Problem(
                f"Work out {_bar(a)} + {_bar(b)} in bar notation.",
                _bar(total),
                [
                    simple(
                        "The bar part is negative and the decimal part is positive. Add the decimal parts first, then the bar parts, with any carry."
                    ),
                    f"Add the decimal parts: 0.{_bar(a)[-4:]} + 0.{_bar(b)[-4:]} = {dstr((a - (a.numerator // a.denominator)) + (b - (b.numerator // b.denominator)))}.",
                    f"Add the characteristics, including any carry: the total is {_bar(total)}.",
                ],
                distractors=[
                    _bar(total - 1),
                    _bar(total + 1),
                    _bar(a - b) if _bar(a - b) != _bar(total) else _bar(total - 2),
                ],
                title="Adding in bar notation",
            )
        total = a - b
        return Problem(
            f"Work out {_bar(a)} - {_bar(b)}.",
            _bar(total),
            [
                simple(
                    "The easiest way: change each bar number to an ordinary signed number, subtract, then change back."
                ),
                f"As signed numbers: {dstr(a)} - ({dstr(b)}) = {dstr(total)}.",
                f"In bar notation: {_bar(total)}.",
            ],
            distractors=[_bar(total - 1), _bar(total + 1), _bar(a + b)],
            title="Subtracting in bar notation",
        )

    if rng.random() < 0.5:
        n = rng.choice([2, 4, 5])
        char = -r(1, 5)
        mantissa = Fraction(r(1, 99), 100)
        value = char + mantissa
        result = value / n
        return Problem(
            f"Work out {_bar(value)} ÷ {n} in bar notation.",
            _bar(result),
            [
                simple(
                    "Change the bar number to an ordinary signed number, divide, then change back to bar form."
                ),
                f"As a signed number, {_bar(value)} = {dstr(value)}.",
                f"{dstr(value)} ÷ {n} = {dstr(result)}, which is {_bar(result)}.",
            ],
            distractors=[_bar(result - 1), _bar(result + 1), _bar(value)],
            title="Dividing in bar notation",
        )
    number, mantissa = rng.choice(list(LOGS.items()))
    power = r(1, 4)
    log = Fraction(mantissa) - power
    value = Fraction(number) / 10**power
    return Problem(
        f"log {number} = {mantissa}. Which number has logarithm {_bar(log)}?",
        dstr(value),
        [
            simple(
                "An antilog goes backwards: from the log to the number. The decimal part gives the digits; the bar part says where the point goes."
            ),
            f"The decimal part {mantissa} gives the digits {number}.",
            f"The characteristic -{power} means × 10^-{power}: {dstr(value)}.",
        ],
        title="Antilogarithms",
    )


# -------------------------------------------------------- percentage error


UNITS = ["cm", "m", "kg", "g", "litres", "s"]
THINGS = [
    ("the length of a table", "cm"),
    ("the mass of a bag of rice", "kg"),
    ("the volume of water in a tank", "litres"),
    ("a pupil's height", "cm"),
    ("the time for a 400 m race", "s"),
    ("the width of a classroom", "m"),
    ("the mass of a parcel", "g"),
]


def percentage_error(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    unit = rng.choice(UNITS)

    if kind in (0, 1):
        step = rng.choice(
            [
                Fraction(1, 10),
                Fraction(1, 2),
                Fraction(1),
                Fraction(1, 100),
                Fraction(5),
                Fraction(10),
            ]
        )
        value = step * (r(int(2 / step), int(60 / step)) if step < 1 else r(2, 60))
        half = step / 2
        what = f"to the nearest {dstr(step)} {'litre' if unit == 'litres' and step == 1 else unit}"
        if kind == 0:
            return Problem(
                f"A quantity is measured as {_n(value)} {unit} {what}. What is the greatest possible error, in {unit}?",
                half,
                [
                    simple(
                        "A measurement rounded to a unit could be wrong by up to half of that unit, either way."
                    ),
                    "The greatest possible error is half the unit of measurement.",
                    f"{dstr(step)} ÷ 2 = {dstr(half)} {unit}.",
                ],
                title="Greatest possible error",
            )
        low, high = value - half, value + half
        return Problem(
            f"A quantity is given as {_n(value)} {unit} {what}. Which are its lower and upper limits?",
            f"{_n(low)} {unit} and {_n(high)} {unit}",
            [
                simple(
                    "The true value could be up to half a unit below or above the measurement. Those are the lower and upper limits."
                ),
                f"Half of {dstr(step)} is {dstr(half)}.",
                f"Limits: {_n(value)} - {dstr(half)} = {_n(low)} and {_n(value)} + {dstr(half)} = {_n(high)}.",
            ],
            distractors=[
                f"{_n(value - step)} {unit} and {_n(value + step)} {unit}",
                f"{_n(value)} {unit} and {_n(value + step)} {unit}",
                f"{_n(value - half / 10)} {unit} and {_n(value + half / 10)} {unit}",
            ],
            title="Limits of accuracy",
        )

    if kind == 2:
        actual = r(5, 200)
        error = rng.choice([r(1, max(1, actual // 5)), r(1, 4)])
        measured = actual + rng.choice([-1, 1]) * error
        pct = Fraction(100 * error, actual)
        exact = (pct * 100).denominator == 1
        answer = dstr(pct) if exact else dec(pct, 2)
        note = "" if exact else " correct to 2 decimal places"
        thing, unit = rng.choice(THINGS)
        return Problem(
            f"Someone estimates {thing} as {measured} {unit}. The true value is {actual} {unit}. "
            f"What is the percentage error{note}? Give the number only.",
            answer,
            [
                simple(
                    "Error = how far the measured value is from the true value. Percentage error = error ÷ true value × 100%."
                ),
                f"Error = |{measured} - {actual}| = {error} {'litre' if unit == 'litres' and error == 1 else unit}.",
                f"Percentage error = {error} ÷ {actual} × 100 = {answer if exact else frac(pct) + ' ≈ ' + answer}%.",
            ],
            title="Percentage error",
        )

    step = rng.choice([Fraction(1, 10), Fraction(1), Fraction(1, 2)])
    value = step * r(10, 200)
    half = step / 2
    pct = half / value * 100
    exact = (pct * 100).denominator == 1
    answer = dstr(pct) if exact else dec(pct, 2)
    return Problem(
        f"A quantity is measured as {_n(value)} {unit} to the nearest {dstr(step)} {'litre' if unit == 'litres' and step == 1 else unit}. "
        f"What is the percentage error{'' if exact else ' correct to 2 decimal places'}? Give the number only.",
        answer,
        [
            simple(
                "We do not know the true value, so use the greatest possible error and divide by the measured value."
            ),
            f"Greatest possible error = {dstr(step)} ÷ 2 = {dstr(half)} {unit}.",
            f"Percentage error = {dstr(half)} ÷ {_n(value)} × 100 = {answer if exact else frac(pct) + ' ≈ ' + answer}%.",
        ],
        title="Percentage error of a measurement",
    )


# ---------------------------------------------------- arithmetic progressions


def _ap(first: int, d: int, count: int = 3) -> str:
    return ", ".join(str(first + i * d) for i in range(count)) + ", ..."


def arithmetic_sequences(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a = r(-15, 40)
    d = rng.choice([r(2, 12), -r(2, 9)])

    if kind == 0:
        n = r(8, 40)
        return Problem(
            f"What is the {_th(n)} term of the AP {_ap(a, d)}?",
            a + (n - 1) * d,
            [
                simple(
                    "In an AP you add d each time. To reach the nth term you add d (n - 1) times: Tₙ = a + (n - 1)d."
                ),
                f"a = {a}, d = {d}.",
                f"T{n} = a + ({n} - 1)d = {a} + {n - 1} × {_p(d)} = {a + (n - 1) * d}.",
            ],
            title="nth term",
        )

    if kind == 1:
        c = a - d
        answer = linear([(d, "n"), (c, "")])
        return Problem(
            f"Which expression gives the nth term of {_ap(a, d, 4)}?",
            answer,
            [
                simple(
                    "The nth term of an AP is a + (n - 1)d. Put in a and d, then tidy the expression."
                ),
                f"a = {a}, d = {d}.",
                f"Tn = {a} + (n - 1) × {_p(d)} = {answer}.",
            ],
            distractors=[
                linear([(d, "n"), (a, "")]),
                linear([(a, "n"), (d, "")]),
                linear([(d, "n"), (-c, "")]) if c else linear([(d, "n"), (d, "")]),
            ],
            title="Formula for the nth term",
        )

    if kind == 2:
        n = r(10, 50)
        target = a + (n - 1) * d
        return Problem(
            f"Which term of the AP {_ap(a, d)} is {target}?",
            n,
            [
                simple(
                    "Set the nth term equal to the number and solve for n. n must be a positive whole number."
                ),
                f"{a} + (n - 1) × {_p(d)} = {target}.",
                f"n - 1 = ({target} - {_p(a)}) ÷ {_p(d)} = {n - 1}, so n = {n}.",
            ],
            title="Which term?",
        )

    p, q = sorted(rng.sample(range(2, 12), 2))
    tp, tq = a + (p - 1) * d, a + (q - 1) * d
    ask = rng.choice(["first term", "common difference"])
    return Problem(
        f"The {_th(p)} term of an AP is {tp} and the {_th(q)} term is {tq}. What is the {ask}?",
        a if ask == "first term" else d,
        [
            simple(
                "Write each term as a + (term number - 1)d. Subtracting one from the other gets rid of a and leaves d."
            ),
            f"({q} - {p})d = {tq} - {_p(tp)}, so d = {tq - tp} ÷ {q - p} = {d}.",
            f"a = {tp} - {p - 1} × {_p(d)} = {a}."
            if ask == "first term"
            else f"The common difference is {d}.",
        ],
        title="Finding a and d",
    )


def arithmetic_series(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a = r(-10, 30)
    d = rng.choice([r(1, 9), -r(1, 5)])

    if kind == 0:
        n = r(8, 40)
        total = n * (2 * a + (n - 1) * d) // 2
        return Problem(
            f"What is the sum of the first {n} terms of {_ap(a, d)}?",
            total,
            [
                simple(
                    "A series is the terms of a sequence added together. Use the sum formula for an AP."
                ),
                "Sn = n/2 × (2a + (n - 1)d).",
                f"{n}/2 × (2 × {_p(a)} + {n - 1} × {_p(d)}) = {_n(total)}.",
            ],
            title="Sum of an AP",
        )

    if kind == 1:
        if rng.random() < 0.5:
            x, y = r(-20, 60), r(-20, 60)
            if (x + y) % 2 or x == y:
                y += 1 if (x + y) % 2 else 2
            return Problem(
                f"What is the arithmetic mean of {x} and {y}?",
                (x + y) // 2,
                [
                    simple(
                        "The arithmetic mean of two numbers is the number exactly halfway between them."
                    ),
                    "Arithmetic mean = (first + second) ÷ 2.",
                    f"({x} + {_p(y)}) ÷ 2 = {(x + y) // 2}.",
                ],
                title="Arithmetic mean",
            )
        top = r(20, 150)
        return Problem(
            f"What is the sum of all the whole numbers from 1 to {top}?",
            top * (top + 1) // 2,
            [
                simple(
                    "1, 2, 3, ... is an AP. Pair the first and last terms: every pair adds to the same total."
                ),
                f"This is an AP with a = 1, d = 1 and n = {top}.",
                f"S = {top}/2 × (1 + {top}) = {_n(top * (top + 1) // 2)}.",
            ],
            title="Sum of whole numbers",
        )

    if kind == 2:
        k = r(1, 4)
        d = rng.choice([r(2, 8), -r(2, 6)])
        last = a + (k + 1) * d
        means = [a + i * d for i in range(1, k + 1)]
        text = (
            ", ".join(map(str, means[:-1]))
            + (" and " if k > 1 else "")
            + str(means[-1])
        )
        word = {
            1: "One arithmetic mean is",
            2: "Two arithmetic means are",
            3: "Three arithmetic means are",
            4: "Four arithmetic means are",
        }[k]

        def show(values):
            return (
                ", ".join(map(str, values[:-1]))
                + (" and " if len(values) > 1 else "")
                + str(values[-1])
            )

        return Problem(
            f"{word} inserted between {a} and {last}. What {'is it' if k == 1 else 'are they'}?",
            text,
            [
                simple(
                    "Inserting means fills the gap with equal steps, so the numbers make an AP."
                ),
                f"There are {k + 1} equal steps from {a} to {last}, so d = ({last} - {_p(a)}) ÷ {k + 1} = {d}.",
                f"The means are {text}.",
            ],
            distractors=[
                show([a + i * (d + 1) for i in range(1, k + 1)]),
                show([a + i * (d - 1) for i in range(1, k + 1)])
                if d != 1
                else show([a + i * 2 for i in range(1, k + 1)]),
                show([v + 1 for v in means]),
            ],
            title="Inserting arithmetic means",
        )

    a, d = r(1, 12), r(1, 8)
    n = r(5, 20)
    total = n * (2 * a + (n - 1) * d) // 2
    return Problem(
        f"How many terms of the AP {_ap(a, d)} must be added to give a sum of {_n(total)}?",
        n,
        [
            simple(
                "Put a and d into the sum formula, then try values of n (or solve) until the sum is right."
            ),
            f"n/2 × (2 × {a} + (n - 1) × {d}) = {total}.",
            f"Try n = {n}: {n}/2 × ({2 * a} + {(n - 1) * d}) = {_n(total)}. So n = {n} (the other root is negative).",
        ],
        title="Number of terms",
    )


# ---------------------------------------------------- geometric progressions


def _gp(a: Fraction, ratio: Fraction, count: int = 3) -> str:
    return ", ".join(frac(a * ratio**i) for i in range(count)) + ", ..."


def geometric_sequences(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.5:
            ratio = rng.choice(
                [
                    Fraction(r(2, 5)),
                    Fraction(1, r(2, 4)),
                    Fraction(-r(2, 3)),
                    Fraction(2, 3),
                    Fraction(-1, 2),
                ]
            )
            a = Fraction(r(1, 9)) * (ratio.denominator**2)
            return Problem(
                f"What is the common ratio of {_gp(a, ratio)}? Give a fraction or whole number.",
                frac(ratio),
                [
                    simple(
                        "In a GP you multiply by the same number each time. That number is the common ratio r."
                    ),
                    "r = any term ÷ the term before it.",
                    f"{frac(a * ratio)} ÷ {frac(a)} = {frac(ratio)}.",
                ],
                title="Common ratio",
            )
        n = r(4, 7)
        ratio = Fraction(rng.choice([2, 3, -2, 4, -3]))
        a = Fraction(r(1, 6))
        return Problem(
            f"What is the {_th(n)} term of the GP {_gp(a, ratio)}?",
            frac(a * ratio ** (n - 1)),
            [
                simple(
                    "In a GP you multiply by r each time. To reach the nth term you multiply by r (n - 1) times: Tₙ = arⁿ⁻¹."
                ),
                f"a = {frac(a)}, r = {frac(ratio)}.",
                f"T{n} = ar^{n - 1} = {frac(a)} × {_p(ratio)}^{n - 1} = {_n(a * ratio ** (n - 1))}.",
            ],
            title="nth term of a GP",
        )

    if kind == 1:
        g = r(2, 30)
        x = rng.choice([f for f in range(1, g * g + 1) if (g * g) % f == 0 and f < g])
        y = g * g // x
        return Problem(
            f"What is the positive geometric mean of {x} and {y}?",
            g,
            [
                simple("If a, m, b is a GP then m ÷ a = b ÷ m, so m² = ab."),
                "Geometric mean = √(first × second).",
                f"√({x} × {y}) = √{g * g} = {g}.",
            ],
            title="Geometric mean",
        )

    if kind == 2:
        a, ratio = r(1, 7), rng.choice([2, 3, 2, -2])
        n = r(5, 10 if abs(ratio) == 2 else 7)
        target = a * ratio ** (n - 1)
        return Problem(
            f"Which term of the GP {_gp(Fraction(a), Fraction(ratio))} is {_n(target)}?",
            n,
            [
                simple(
                    "Set the nth term equal to the number. Divide by a, then find which power of r it is."
                ),
                f"{a} × {_p(ratio)}^(n - 1) = {target}, so {_p(ratio)}^(n - 1) = {target // a}.",
                f"n - 1 = {n - 1}, so n = {n}.",
            ],
            title="Which term?",
        )

    a, ratio = r(1, 6), rng.choice([2, 3, -2, -3])
    p = r(2, 4)
    q = p + rng.choice([2, 3])
    tp, tq = a * ratio ** (p - 1), a * ratio ** (q - 1)
    ask = rng.choice(["common ratio", "first term"])
    return Problem(
        f"The {_th(p)} term of a GP is {_n(tp)} and the {_th(q)} term is {_n(tq)}. What is the {ask}?",
        ratio if ask == "common ratio" else a,
        [
            simple(
                "Write each term as a × r to a power. Dividing one by the other gets rid of a and leaves a power of r."
            ),
            f"r^{q - p} = {_n(tq)} ÷ {_p(tp)} = {ratio ** (q - p)}, so r = {ratio}.",
            f"a = {_n(tp)} ÷ {_p(ratio)}^{p - 1} = {a}."
            if ask == "first term"
            else f"The common ratio is {ratio}.",
        ],
        title="Finding a and r",
    )


def geometric_series(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, ratio = r(1, 9), rng.choice([2, 3, 4])
        n = r(3, 7)
        total = a * (ratio**n - 1) // (ratio - 1)
        return Problem(
            f"What is the sum of the first {n} terms of {_gp(Fraction(a), Fraction(ratio))}?",
            total,
            [
                simple(
                    "A geometric series is the terms of a GP added together. Use the sum formula."
                ),
                "Sn = a(rⁿ - 1)/(r - 1).",
                f"{a}({ratio}^{n} - 1)/({ratio} - 1) = {a} × {ratio**n - 1} ÷ {ratio - 1} = {_n(total)}.",
            ],
            title="Sum of a GP",
        )

    if kind == 1:
        ratio = rng.choice(
            [
                Fraction(1, 2),
                Fraction(1, 3),
                Fraction(1, 4),
                Fraction(2, 3),
                Fraction(3, 4),
                Fraction(1, 5),
                Fraction(2, 5),
            ]
        )
        a = Fraction(r(1, 12)) * ratio.denominator**2
        total = a / (1 - ratio)
        return Problem(
            f"What is the sum to infinity of {_gp(a, ratio)}? Give a fraction or whole number.",
            frac(total),
            [
                simple(
                    "When r is between -1 and 1 the terms shrink, so the sum gets closer and closer to a/(1 - r)."
                ),
                f"a = {frac(a)}, r = {frac(ratio)}, and -1 < r < 1.",
                f"S∞ = a/(1 - r) = {frac(a)} ÷ ({frac(1 - ratio)}) = {frac(total)}.",
            ],
            title="Sum to infinity",
        )

    if kind == 2:
        ratio = Fraction(-1, r(2, 4))
        a = Fraction(r(1, 9)) * ratio.denominator**2
        total = a / (1 - ratio)
        return Problem(
            f"What is the sum to infinity of {_gp(a, ratio)}? Give a fraction or whole number.",
            frac(total),
            [
                simple(
                    "A negative r makes the signs swap, but the terms still shrink when r is between -1 and 1."
                ),
                f"r = {frac(ratio)}, which is between -1 and 1.",
                f"S∞ = {frac(a)} ÷ (1 - ({frac(ratio)})) = {frac(a)} ÷ ({frac(1 - ratio)}) = {frac(total)}.",
            ],
            title="Sum to infinity with a negative ratio",
        )

    ratio = Fraction(1, r(2, 6))
    total = ratio.denominator * r(2, 15)
    a = total * (1 - ratio)
    ask = rng.choice(["first term", "ratio"])
    if ask == "first term":
        return Problem(
            f"A GP has common ratio {frac(ratio)} and sum to infinity {total}. What is its first term? Give a fraction or whole number.",
            frac(a),
            [
                simple("Rearrange the sum to infinity formula to make a the subject."),
                "S∞ = a/(1 - r), so a = S∞(1 - r).",
                f"a = {total} × {frac(1 - ratio)} = {frac(a)}.",
            ],
            title="Working back from the sum to infinity",
        )
    return Problem(
        f"A GP has first term {frac(a)} and sum to infinity {total}. What is its common ratio? Give a fraction.",
        frac(ratio),
        [
            simple("Rearrange S∞ = a/(1 - r) to find r."),
            "1 - r = a/S∞.",
            f"1 - r = {frac(a)} ÷ {total} = {frac(1 - ratio)}, so r = {frac(ratio)}.",
        ],
        title="Working back from the sum to infinity",
    )


def sequence_word_problems(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        first, extra, rows = r(10, 30), r(1, 4), r(8, 25)
        total = rows * (2 * first + (rows - 1) * extra) // 2
        return Problem(
            f"A hall has {first} seats in the front row and each row has {extra} more seat{'s' if extra > 1 else ''} than the row in front. "
            f"There are {rows} rows. How many seats are there altogether?",
            total,
            [
                simple(
                    "The same number of seats is added each row, so the rows make an AP."
                ),
                f"AP with a = {first}, d = {extra}, n = {rows}.",
                f"S = {rows}/2 × (2 × {first} + {rows - 1} × {extra}) = {_n(total)}.",
            ],
            title="Seats in a hall",
        )

    if kind == 1:
        pay, rise, year = r(30, 120) * 1000, r(2, 10) * 500, r(4, 15)
        return Problem(
            f"A worker earns ₦{_n(pay)} in the first year and gets a ₦{_n(rise)} rise each year. "
            f"What does the worker earn in year {year}, in naira?",
            pay + (year - 1) * rise,
            [
                simple(
                    "The same amount is added every year, so the salaries make an AP."
                ),
                f"AP with a = {_n(pay)} and d = {_n(rise)}.",
                f"T{year} = {_n(pay)} + {year - 1} × {_n(rise)} = ₦{_n(pay + (year - 1) * rise)}.",
            ],
            title="Salary rises",
        )

    if kind == 2:
        pay, rise, years = r(30, 120) * 1000, r(2, 10) * 500, r(3, 10)
        total = years * (2 * pay + (years - 1) * rise) // 2
        return Problem(
            f"A worker earns ₦{_n(pay)} in the first year and gets a ₦{_n(rise)} rise each year. "
            f"How much does the worker earn altogether in the first {years} years, in naira?",
            total,
            [
                simple(
                    "A total over several years is a sum, so use the AP sum formula."
                ),
                f"Sum of an AP: {years}/2 × (2 × {_n(pay)} + {years - 1} × {_n(rise)}).",
                f"= ₦{_n(total)}.",
            ],
            title="Total earnings",
        )

    if kind == 3:
        height = 2 ** r(4, 8)
        bounce = r(2, 4)
        if rng.random() < 0.5:
            return Problem(
                f"A ball is dropped from {height} m and each bounce reaches 1/2 of the previous height. "
                f"What height, in m, does it reach after bounce {bounce}?",
                Fraction(height, 2**bounce),
                [
                    simple(
                        "Each bounce is half the height of the last one, so the heights make a GP."
                    ),
                    "GP with ratio 1/2.",
                    f"{height} × (1/2)^{bounce} = {dstr(Fraction(height, 2**bounce))} m.",
                ],
                title="Bouncing ball",
            )
        price = r(2, 40) * 400000
        pct = rng.choice([10, 20, 25, 50])
        years = r(2, 3)
        worth = price * Fraction(100 - pct, 100) ** years
        if worth.denominator != 1:
            price = 64 * 10**5
            worth = price * Fraction(100 - pct, 100) ** years
        return Problem(
            f"A machine bought for ₦{_n(price)} loses {pct}% of its value each year. What is it worth after {years} years, in naira?",
            worth,
            [
                simple(
                    "Losing the same percentage each year means multiplying by the same number each year: a GP."
                ),
                f"Each year it keeps {100 - pct}% of its value: a GP with r = {dstr(Fraction(100 - pct, 100))}.",
                f"{_n(price)} × {dstr(Fraction(100 - pct, 100))}^{years} = ₦{_n(worth)}.",
            ],
            title="Depreciation",
        )

    start = r(2, 20) * 1000
    growth = rng.choice([2, 3])
    months = r(3, 6)
    total = start * (growth**months - 1) // (growth - 1)
    word = {2: "doubles", 3: "triples"}[growth]
    return Problem(
        f"A trader saves ₦{_n(start)} in the first month, and each month's saving {word} the month before. "
        f"How much has the trader saved altogether after {months} months, in naira?",
        total,
        [
            simple(
                "Each month is the month before multiplied by the same number, so the savings make a GP."
            ),
            f"GP with a = {_n(start)}, r = {growth}, n = {months}.",
            f"S = {_n(start)}({growth}^{months} - 1)/({growth} - 1) = ₦{_n(total)}.",
        ],
        title="Growing savings",
    )


# ---------------------------------------- simultaneous linear and quadratic


def _pt(x: int, y: int) -> str:
    return f"({x}, {y})"


def _pts(points) -> str:
    """Two solution points, the smaller x first."""

    return " and ".join(_pt(*point) for point in sorted(points))


def simultaneous_linear_quadratic(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        while True:
            p, q = r(-6, 9), r(-6, 9)
            if p != q:
                break
        s, prod = p + q, p * q
        return Problem(
            f"Solve x + y = {s} and xy = {prod}.",
            _pts([(p, q), (q, p)]),
            [
                simple(
                    "Use the linear equation to write y in terms of x, then substitute into the other equation."
                ),
                f"y = {s} - x, so x({s} - x) = {prod}.",
                f"{linear([(1, 'x²'), (-s, 'x'), (prod, '')])} = 0 gives x = {min(p, q)} or {max(p, q)}, and y = {s} - x.",
            ],
            distractors=[
                _pts([(-p, -q), (-q, -p)]),
                _pts([(p + 1, q - 1), (q - 1, p + 1)]),
                _pts([(s, 0), (0, s)]),
                _pts([(p, -q), (-q, p)]),
            ],
            title="Sum and product",
        )

    m, c = rng.choice([r(1, 4), -r(1, 3)]), r(-5, 6)
    while True:
        r1, r2 = r(-5, 5), r(-5, 5)
        if r1 < r2:
            break
    b, d = m - (r1 + r2), c + r1 * r2
    curve = f"y = {linear([(1, 'x²'), (b, 'x'), (d, '')])}"
    line = f"y = {linear([(m, 'x'), (c, '')])}"
    points = [(r1, m * r1 + c), (r2, m * r2 + c)]

    if kind == 1:
        answer = _pts(points)
        return Problem(
            f"Solve {line} and {curve}.",
            answer,
            [
                simple(
                    "Both equations say what y is, so set them equal and solve the quadratic."
                ),
                f"Set the right-hand sides equal: {linear([(1, 'x²'), (b - m, 'x'), (d - c, '')])} = 0.",
                f"(x {'-' if r1 >= 0 else '+'} {abs(r1)})(x {'-' if r2 >= 0 else '+'} {abs(r2)}) = 0, so x = {r1} or {r2}.",
                f"Substitute into the line: {answer}.",
            ],
            distractors=[
                _pts([(-x_, y_) for x_, y_ in points]),
                _pts([(x_, -y_) for x_, y_ in points])
                if any(y_ for _, y_ in points)
                else _pts([(x_ + 1, y_) for x_, y_ in points]),
                _pts([(y_, x_) for x_, y_ in points]),
            ],
            title="Line and curve",
        )

    if kind == 2:
        ask = rng.choice(["larger", "smaller"])
        return Problem(
            f"Solve {line} and {curve}. What is the {ask} value of x?",
            r2 if ask == "larger" else r1,
            [
                simple(
                    "Where the line meets the curve, both y-values are equal. Set them equal and solve."
                ),
                f"{linear([(1, 'x²'), (b - m, 'x'), (d - c, '')])} = 0.",
                f"x = {r1} or x = {r2}; the {ask} is {r2 if ask == 'larger' else r1}.",
            ],
            title="Line and curve",
        )

    line_text = f"{linear([(-m, 'x'), (1, 'y')])} = {c}"
    return Problem(
        f"Solve {line_text} and {curve}. What is the sum of the two x-values?",
        r1 + r2,
        [
            simple(
                "Make y the subject of the line, then substitute it into the curve."
            ),
            f"y = {linear([(m, 'x'), (c, '')])}; substitute: {linear([(1, 'x²'), (b - m, 'x'), (d - c, '')])} = 0.",
            f"The roots are {r1} and {r2}, so the sum is {r1 + r2}.",
        ],
        title="Line and curve",
    )


def simultaneous_graphs(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        k = rng.choice([r(1, 12) ** 2, -r(1, 9), 0])
        count = 2 if k > 0 else 1 if k == 0 else 0
        return Problem(
            f"How many times does the line y = {k} meet the curve y = x²?",
            count,
            [
                simple(
                    "The graphs cross where both equations are true. The number of solutions is the number of crossing points."
                ),
                f"Solve x² = {k}.",
                "A positive number has two square roots, 0 has one, and a negative number has none."
                + f" So {count}.",
            ],
            title="Counting intersections",
        )

    b, c = r(-6, 6), r(-8, 8)
    curve = linear([(1, "x²"), (b, "x"), (c, "")])

    if kind == 1:
        k = rng.choice([r(-5, -1), r(1, 10)])
        return Problem(
            f"The graph of y = {curve} is drawn. Which line must be drawn to solve {linear([(1, 'x²'), (b, 'x'), (c - k, '')])} = 0?",
            f"y = {k}",
            [
                simple(
                    "Rearrange the equation so one side is exactly the drawn curve. The other side is the line to draw."
                ),
                f"{linear([(1, 'x²'), (b, 'x'), (c - k, '')])} = 0 means {curve} = {k}.",
                f"So draw y = {k} and read the x-values where it meets the curve.",
            ],
            distractors=[
                f"y = {-k}" if k else "y = 1",
                f"y = {k + 1}",
                f"y = {c - k}" if c - k != k else f"y = {k - 2}",
            ],
            title="Choosing the line",
        )

    p, q = r(-6, 6), r(-8, 8)
    m, cc = b - p, c - q
    if m == 0:
        p += 1
        m = b - p
    answer = f"y = {linear([(m, 'x'), (cc, '')])}"
    return Problem(
        f"The graph of y = {curve} is drawn. Which line must be drawn to solve {linear([(1, 'x²'), (p, 'x'), (q, '')])} = 0?",
        answer,
        [
            simple(
                "Make one side exactly the drawn curve. Whatever is left on the other side is the line to draw."
            ),
            f"Subtract: ({curve}) - ({linear([(1, 'x²'), (p, 'x'), (q, '')])}) = {linear([(m, 'x'), (cc, '')])}.",
            f"So {linear([(1, 'x²'), (p, 'x'), (q, '')])} = 0 is the same as {curve} = {linear([(m, 'x'), (cc, '')])}: draw {answer}.",
        ],
        distractors=[
            f"y = {linear([(-m, 'x'), (-cc, '')])}",
            f"y = {linear([(m, 'x'), (-cc, '')])}"
            if cc
            else f"y = {linear([(m, 'x'), (1, '')])}",
            f"y = {linear([(p, 'x'), (q, '')])}",
        ],
        title="Choosing the line",
    )


# ---------------------------------------------------------------- gradients


def gradient_straight_line(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        while True:
            x1, x2 = r(-6, 8), r(-6, 8)
            if x1 != x2:
                break
        m = rng.choice([r(-5, 6), Fraction(r(-5, 5), 2)])
        y1 = r(-8, 10)
        y2 = y1 + m * (x2 - x1)
        if Fraction(y2).denominator != 1:
            x2 = x1 + 2
            y2 = y1 + m * 2
        return Problem(
            f"What is the gradient of the line through ({x1}, {y1}) and ({x2}, {frac(Fraction(y2))})? Give a fraction or whole number.",
            frac(Fraction(m)),
            [
                simple(
                    "Gradient = change in y ÷ change in x. Take the points in the same order both times."
                ),
                "Gradient = (y₂ - y₁)/(x₂ - x₁).",
                f"({frac(Fraction(y2))} - {_p(y1)}) ÷ ({x2} - {_p(x1)}) = {frac(Fraction(y2 - y1))} ÷ {_p(x2 - x1)} = {frac(Fraction(m))}.",
            ],
            title="Gradient from two points",
        )

    if kind == 1:
        k, a, c = r(2, 5), r(-9, 9), r(-9, 9)
        if a == 0:
            a = 3
        m = Fraction(a, k)
        if rng.random() < 0.5:
            return Problem(
                f"What is the gradient of the line {k}y = {linear([(a, 'x'), (c, '')])}? Give a fraction or whole number.",
                frac(m),
                [
                    simple(
                        "Make y the subject first. Then the number in front of x is the gradient."
                    ),
                    f"Divide by {k}: y = ({linear([(a, 'x'), (c, '')])})/{k}.",
                    f"The gradient is the coefficient of x: {frac(m)}.",
                ],
                title="Gradient from an equation",
            )
        m = r(-5, 5) or 2
        return Problem(
            f"A line is perpendicular to y = {linear([(m, 'x'), (c, '')])}. What is its gradient? Give a fraction or whole number.",
            frac(Fraction(-1, m)),
            [
                simple(
                    "Perpendicular lines meet at a right angle. Their gradients multiply to give -1."
                ),
                "Perpendicular gradients multiply to -1.",
                f"m = -1 ÷ {_p(m)} = {frac(Fraction(-1, m))}.",
            ],
            title="Perpendicular lines",
        )

    m, c = r(-5, 5) or 1, r(-9, 9)
    answer = f"y = {linear([(m, 'x'), (c, '')])}"
    if kind == 2:
        return Problem(
            f"Which is the equation of the line through (0, {c}) with gradient {m}?",
            answer,
            [
                simple(
                    "In y = mx + c, m is the gradient and c is where the line crosses the y-axis."
                ),
                f"y = mx + c with m = {m} and c = {c} (the y-intercept).",
                f"{answer}.",
            ],
            distractors=[
                f"y = {linear([(c, 'x'), (m, '')])}" if c else f"y = {m}",
                f"y = {linear([(-m, 'x'), (c, '')])}",
                f"y = {linear([(m, 'x'), (-c, '')])}"
                if c
                else f"y = {linear([(m, 'x'), (1, '')])}",
            ],
            title="Equation of a line",
        )

    x1 = r(-4, 4)
    x2 = x1 + r(1, 4)
    y1, y2 = m * x1 + c, m * x2 + c
    return Problem(
        f"Which is the equation of the line through ({x1}, {y1}) and ({x2}, {y2})?",
        answer,
        [
            simple(
                "First find the gradient from the two points, then use one point to find c."
            ),
            f"m = ({y2} - {_p(y1)}) ÷ ({x2} - {_p(x1)}) = {m}.",
            f"c = {y1} - {_p(m)} × {_p(x1)} = {c}, so {answer}.",
        ],
        distractors=[
            f"y = {linear([(-m, 'x'), (c, '')])}",
            f"y = {linear([(m, 'x'), (y1, '')])}"
            if y1 != c
            else f"y = {linear([(m, 'x'), (c + 2, '')])}",
            f"y = {linear([(c, 'x'), (m, '')])}"
            if c not in (0, m)
            else f"y = {linear([(m + 1, 'x'), (c, '')])}",
        ],
        title="Line through two points",
    )


def gradient_of_curve(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        x1 = r(-4, 4)
        x2 = x1 + r(1, 5)
        m = rng.choice([r(-6, 8), Fraction(r(-9, 9), 2)])
        y1 = r(-6, 8)
        y2 = y1 + m * (x2 - x1)
        if Fraction(y2).denominator != 1:
            x2 = x1 + 2
            y2 = y1 + m * 2
        return Problem(
            f"A tangent to a curve passes through ({x1}, {y1}) and ({x2}, {frac(Fraction(y2))}). "
            "What is the gradient of the curve at the point of contact? Give a fraction or whole number.",
            frac(Fraction(m)),
            [
                simple(
                    "A tangent just touches the curve at one point. Its gradient is the curve's gradient there."
                ),
                "The gradient of a curve at a point is the gradient of the tangent there.",
                f"({frac(Fraction(y2))} - {_p(y1)}) ÷ ({x2} - {_p(x1)}) = {frac(Fraction(m))}.",
            ],
            title="Gradient from a tangent",
        )

    if kind == 1:
        a = r(1, 9)
        sign = rng.choice([1, -1])
        x = rng.choice([r(-5, -1), r(1, 5)])
        curve = f"y = {a} + x²" if sign > 0 else f"y = {a} - x²"
        slope = 2 * x * sign
        word = "Positive" if slope > 0 else "Negative"
        return Problem(
            f"The curve {curve} is drawn. Is its gradient at x = {x} positive, negative or zero?",
            word,
            [
                simple(
                    "Going up from left to right means a positive gradient; going down means negative; at the turning point it is 0."
                ),
                f"The curve is a {'valley' if sign > 0 else 'hill'} with its turning point at x = 0.",
                f"At x = {x} the curve is {'rising' if slope > 0 else 'falling'} from left to right, so the gradient is {word.lower()}.",
            ],
            distractors=["Positive", "Negative", "Zero"],
            title="Sign of the gradient",
        )

    t = r(2, 8)
    t1, t2 = t - r(1, 3), t + r(1, 3)
    speed = rng.choice([r(2, 12), Fraction(r(5, 25), 2)])
    d1 = r(0, 20)
    d2 = d1 + speed * (t2 - t1)
    if Fraction(d2).denominator != 1:
        t2 = t1 + 2
        d2 = d1 + speed * 2
    if kind == 2:
        return Problem(
            f"On a distance-time graph (metres and seconds), the tangent at t = {t} passes through ({t1}, {d1}) and ({t2}, {frac(Fraction(d2))}). "
            f"What is the speed at t = {t}, in m/s?",
            Fraction(speed),
            [
                simple("On a distance-time graph, the gradient tells you the speed."),
                "Speed is the gradient of a distance-time graph.",
                f"({frac(Fraction(d2))} - {_p(d1)}) ÷ ({t2} - {_p(t1)}) = {dstr(Fraction(speed))} m/s.",
            ],
            title="Speed from a tangent",
        )
    return Problem(
        f"On a velocity-time graph (m/s and seconds), the tangent at t = {t} passes through ({t1}, {d1}) and ({t2}, {frac(Fraction(d2))}). "
        f"What is the acceleration at t = {t}, in m/s²?",
        Fraction(speed),
        [
            simple(
                "On a velocity-time graph, the gradient tells you the acceleration."
            ),
            "Acceleration is the gradient of a velocity-time graph.",
            f"({frac(Fraction(d2))} - {_p(d1)}) ÷ ({t2} - {_p(t1)}) = {dstr(Fraction(speed))} m/s².",
        ],
        title="Acceleration from a tangent",
    )


GENERATORS = {
    "sss2_logs_less_than_one": _wrap(logs_less_than_one, "Logarithms of small numbers"),
    "sss2_percentage_error": _wrap(percentage_error, "Percentage error"),
    "sss2_arithmetic_sequences": _wrap(arithmetic_sequences, "Arithmetic progressions"),
    "sss2_arithmetic_series": _wrap(arithmetic_series, "Arithmetic series"),
    "sss2_geometric_sequences": _wrap(geometric_sequences, "Geometric progressions"),
    "sss2_geometric_series": _wrap(geometric_series, "Geometric series"),
    "sss2_sequence_word_problems": _wrap(sequence_word_problems, "Sequence problems"),
    "sss2_simultaneous_linear_quadratic": _wrap(
        simultaneous_linear_quadratic, "Linear and quadratic equations"
    ),
    "sss2_simultaneous_graphs": _wrap(simultaneous_graphs, "Solving with graphs"),
    "sss2_gradient_straight_line": _wrap(gradient_straight_line, "Gradient of a line"),
    "sss2_gradient_of_curve": _wrap(gradient_of_curve, "Gradient of a curve"),
}
