"""Generated examples and questions: JSS2 number and everyday arithmetic."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, both, build, commas, dec, dstr, simple


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _paren(value: int) -> str:
    return f"({value})" if value < 0 else str(value)


# ------------------------------------------------------------ standard form


def _sf(mantissa: Fraction, power: int) -> str:
    return f"{dstr(mantissa)} × 10^{power}"


def _normalise(value: Fraction) -> tuple[Fraction, int]:
    power = 0

    while value >= 10:
        value /= 10
        power += 1

    while value < 1:
        value *= 10
        power -= 1

    return value, power


def standard_form(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.5:
        digits = r(2, 3)
        mantissa = Fraction(
            r(10 ** (digits - 1) + 1, 10**digits - 1), 10 ** (digits - 1)
        )

        while mantissa.denominator == 1:
            mantissa = Fraction(r(11, 99), 10)

        power = r(3, 8) if level < 0.25 else -r(2, 6)
        value = mantissa * Fraction(10) ** power
        shown = commas(int(value)) if power > 0 else dstr(value)
        wrong = [
            _sf(mantissa * 10, power - 1),
            _sf(mantissa, power - 1 if power > 0 else power + 1),
            _sf(mantissa / 10, power + 1),
        ]
        move = abs(power)
        return Problem(
            f"Which is {shown} in standard form?",
            _sf(mantissa, power),
            [
                "Standard form is A × 10^n with A from 1 up to (not including) 10.",
                f"Put the point after the first non-zero digit: A = {dstr(mantissa)}.",
                both(
                    f"Count how many places the point moves to get from {shown} to "
                    f"{dstr(mantissa)}: {move} place{'s' if move > 1 else ''} "
                    f"{'left' if power > 0 else 'right'}. "
                    + (
                        f"The number is big, so n is positive: n = {power}."
                        if power > 0
                        else f"The number is less than 1, so n is negative: n = {power}."
                    ),
                    f"The point moves {move} place{'s' if move > 1 else ''} "
                    f"{'left' if power > 0 else 'right'}, so n = {power}.",
                ),
                simple(
                    f"Check: {dstr(mantissa)} is between 1 and 10, and moving its point "
                    f"{move} place{'s' if move > 1 else ''} "
                    f"{'right' if power > 0 else 'left'} gives back {shown}. ✓"
                ),
            ],
            distractors=wrong,
            title="Writing a number in standard form",
        )

    if level < 0.75:
        mantissa = Fraction(r(11, 99), 10)
        power = r(3, 7) if rng.random() < 0.5 else -r(2, 5)
        value = mantissa * Fraction(10) ** power
        if power > 0:
            prompt = (
                f"Write {_sf(mantissa, power)} as an ordinary number, without commas."
            )
            answer = str(int(value))
        else:
            prompt = f"Write {_sf(mantissa, power)} as an ordinary decimal."
            answer = dstr(value)
        return Problem(
            prompt,
            answer,
            [
                both(
                    f"10^{power} tells you to move the point {abs(power)} places "
                    + (
                        "right, because the power is positive (the number gets bigger)."
                        if power > 0
                        else "left, because the power is negative (the number gets "
                        "smaller)."
                    ),
                    f"10^{power} moves the point {abs(power)} places "
                    f"{'right' if power > 0 else 'left'}.",
                ),
                simple("Fill any empty places with zeros as the point moves."),
                f"{dstr(mantissa)} becomes {commas(int(value)) if power > 0 else answer}.",
            ],
            title="From standard form to an ordinary number",
        )

    a, b = Fraction(r(2, 9)), Fraction(r(2, 9))
    m, n = r(2, 6), r(2, 6)
    divide = rng.random() < 0.4

    if divide:
        a = b * r(1, 4)
        m = n + r(1, 4)
        raw = a / b
        power = m - n
        op = "÷"
    else:
        raw = a * b
        power = m + n
        op = "×"

    mantissa, extra = _normalise(raw)
    answer = _sf(mantissa, power + extra)
    wrong = [
        _sf(raw, power) if raw >= 10 else _sf(mantissa, power + extra + 1),
        _sf(mantissa, m * n if not divide else m + n),
        _sf(mantissa, power + extra - 1),
    ]
    steps = [
        simple(
            "Deal with the numbers and the powers of 10 separately, then put them "
            "together."
        ),
        (
            f"{'Divide' if divide else 'Multiply'} the numbers: {dstr(a)} {op} {dstr(b)} = "
            f"{dstr(raw)}."
        ),
        both(
            f"{'Subtract' if divide else 'Add'} the powers, because "
            f"{'dividing' if divide else 'multiplying'} powers of 10 "
            f"{'takes away' if divide else 'adds'} the number of zeros: "
            f"10^{m} {op} 10^{n} = 10^{power}.",
            f"{'Subtract' if divide else 'Add'} the powers: 10^{m} {op} 10^{n} = "
            f"10^{power}.",
        ),
    ]

    if extra:
        steps.append(
            both(
                f"In standard form the first number must be from 1 up to 10, but "
                f"{dstr(raw)} is not. Write {dstr(raw)} = {dstr(mantissa)} × 10^{extra}. "
                f"So the power becomes {power} {'+' if extra > 0 else '-'} {abs(extra)} = "
                f"{power + extra}.",
                f"{dstr(raw)} is not between 1 and 10: {dstr(raw)} = {dstr(mantissa)} × "
                f"10^{extra}, so the power becomes {power + extra}.",
            )
        )

    return Problem(
        f"Work out ({dstr(a)} × 10^{m}) {op} ({dstr(b)} × 10^{n}). Give the answer "
        "in standard form.",
        answer,
        steps,
        distractors=wrong,
        title="Calculating in standard form",
    )


# --------------------------------------------------------- squares and roots


def squares_square_roots(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.2:
        n = r(11, 30)
        return Problem(
            f"What is {n}²?",
            n * n,
            [
                simple(f"The small 2 means multiply {n} by itself."),
                both(
                    (
                        f"{n} × {n}: split the second {n} into {n // 10 * 10} and "
                        f"{n % 10}. {n} × {n // 10 * 10} = {n * (n // 10 * 10)} and "
                        f"{n} × {n % 10} = {n * (n % 10)}. Add: "
                        f"{n * (n // 10 * 10)} + {n * (n % 10)} = {n * n}."
                    )
                    if n % 10
                    else f"{n} × {n} = {n * n}.",
                    f"{n}² means {n} × {n} = {n * n}.",
                ),
            ],
            title="Squaring a number",
        )

    if level < 0.45:
        if rng.random() < 0.6:
            n = r(12, 45)
            steps = [
                both(
                    f"The square root (√) of {n * n} is the number that multiplies by "
                    f"itself to give {n * n}.",
                    f"Look for the number that multiplies by itself to give {n * n}.",
                ),
                simple(
                    "One way to find it: break the number into prime factors (primes "
                    "are 2, 3, 5, 7, 11, ...)."
                ),
            ]
            square = n * n
            factors = []
            rest = square
            for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43):
                while rest % p == 0:
                    factors.append(p)
                    rest //= p
            steps.append(
                f"{n * n} = {' × '.join(map(str, factors))}. Pair the factors: one "
                f"of each pair gives {' × '.join(map(str, factors[::2]))} = {n}."
            )
            steps.append(simple(f"Check: {n} × {n} = {n * n}. ✓"))
            return Problem(f"What is √{n * n}?", n, steps, title="Square roots")

        a, b = r(1, 9), r(2, 12)

        while math.gcd(a, b) != 1 or a >= b:
            a, b = r(1, 9), r(2, 12)

        return Problem(
            f"What is √({a * a}/{b * b})? Give a fraction, for example 2/3.",
            f"{a}/{b}",
            [
                both(
                    "To find the square root of a fraction, take the square root of "
                    "the top and the square root of the bottom separately.",
                    "Take the square root of the top and of the bottom.",
                ),
                f"√{a * a} = {a} and √{b * b} = {b}, so the answer is {a}/{b}.",
                simple(f"Check: {a}/{b} × {a}/{b} = {a * a}/{b * b}. ✓"),
            ],
            title="Square root of a fraction",
        )

    if level < 0.7:
        n = r(2, 19)

        while n % 10 == 0:
            n = r(2, 19)

        root = Fraction(n, 10)
        return Problem(
            f"What is √{dstr(root * root)}?",
            dstr(root),
            [
                both(
                    f"Write the decimal as a fraction: two decimal places means "
                    f"hundredths, so {dstr(root * root)} = {n * n}/100.",
                    f"{dstr(root * root)} = {n * n}/100.",
                ),
                f"√{n * n} = {n} and √100 = 10, so the root is {n}/10 = {dstr(root)}.",
                simple(f"Check: {dstr(root)} × {dstr(root)} = {dstr(root * root)}. ✓"),
            ],
            title="Square root of a decimal",
        )

    k = rng.choice([2, 3, 5, 6, 7, 10])
    m = r(2, 8)
    n = k * m * m
    return Problem(
        f"What is the smallest whole number you can multiply {n} by to make a "
        "perfect square?",
        k,
        [
            simple(
                "A perfect square is a whole number times itself, such as 36 = 6 × 6. "
                "Its factors come in matching pairs."
            ),
            f"{n} = {k} × {m}² = {k} × {m * m}.",
            both(
                f"{m}² = {m} × {m} is already a pair. The factor {k} is on its own: it "
                f"has no partner.",
                f"{m}² is already a square; the factor {k} has no partner.",
            ),
            both(
                f"Give {k} a partner by multiplying by {k}: {n} × {k} = {commas(n * k)}, "
                f"and {commas(n * k)} = {k * m} × {k * m} = ({k * m})².",
                f"Multiplying by {k} gives {n * k} = ({k * m})².",
            ),
        ],
        title="Making a perfect square",
    )


# ---------------------------------------------------------------- ratio


def _ratio(a: int, b: int) -> str:
    return f"{a} : {b}"


def ratio(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.25:
        a, b = r(1, 9), r(1, 9)

        while a == b or math.gcd(a, b) != 1:
            a, b = r(1, 9), r(1, 9)

        k = r(2, 12)
        p = next(d for d in range(2, k + 1) if k % d == 0)
        partial = _ratio(a * k // p, b * k // p) if p < k else _ratio(a + b, b)
        wrong = [_ratio(b, a), partial, _ratio(a, a + b)]
        return Problem(
            f"Simplify the ratio {a * k} : {b * k}.",
            _ratio(a, b),
            [
                simple(
                    "To simplify a ratio, divide both numbers by the same number, just "
                    "like simplifying a fraction. Use the HCF (highest common factor) "
                    "to do it in one step."
                ),
                f"The HCF of {a * k} and {b * k} is {k}.",
                f"Divide both by {k}: {a * k} ÷ {k} = {a} and {b * k} ÷ {k} = {b}.",
                simple(
                    f"{a} and {b} have no common factor except 1, so {a} : {b} is "
                    "as simple as it gets."
                ),
            ],
            distractors=wrong,
            title="Simplifying a ratio",
        )

    if level < 0.45:
        pairs = [
            ("cm", "m", 100),
            ("g", "kg", 1000),
            ("minutes", "hours", 60),
            ("m", "km", 1000),
        ]
        small, big, factor = rng.choice(pairs)
        x = r(1, 19) * 5
        y = r(1, 5)
        a, b = x, y * factor
        g = math.gcd(a, b)
        answer = _ratio(a // g, b // g)
        wrong = [_ratio(x, y), _ratio(b // g, a // g), _ratio(a // g, b // g * 10)]
        return Problem(
            f"Simplify the ratio {x} {small} : {y} {big}.",
            answer,
            [
                both(
                    f"A ratio only compares like with like, so first change both to the "
                    f"same unit. {y} {big} = {y} × {factor} = {y * factor} {small}.",
                    f"Use the same unit: {y} {big} = {y * factor} {small}.",
                ),
                both(
                    f"Now the ratio is {a} : {b}. The HCF of {a} and {b} is {g}. Divide "
                    f"both by {g}: {a} ÷ {g} = {a // g} and {b} ÷ {g} = {b // g}. So "
                    f"{answer}.",
                    f"{a} : {b}. Divide both by their HCF, {g}: {answer}.",
                ),
            ],
            distractors=wrong,
            title="Ratios with units",
        )

    if level < 0.7:
        a, b = r(1, 9), r(1, 9)

        while a == b or math.gcd(a, b) != 1:
            a, b = r(1, 9), r(1, 9)

        unit = r(2, 40) * 100
        total = unit * (a + b)
        larger = rng.random() < 0.5
        share = unit * (max(a, b) if larger else min(a, b))
        return Problem(
            f"₦{commas(total)} is shared between Ada and Bola in the ratio {a} : {b}. "
            f"How many naira does the {'larger' if larger else 'smaller'} share get?",
            share,
            [
                both(
                    f"The ratio {a} : {b} means Ada gets {a} part{'s' if a > 1 else ''} "
                    f"and Bola gets {b} part{'s' if b > 1 else ''}. Total parts: {a} + {b} = {a + b}.",
                    f"Total parts: {a} + {b} = {a + b}.",
                ),
                f"One part: ₦{commas(total)} ÷ {a + b} = ₦{commas(unit)}.",
                both(
                    f"The {'larger' if larger else 'smaller'} share is "
                    f"{max(a, b) if larger else min(a, b)} part{'s' if (max(a, b) if larger else min(a, b)) > 1 else ''}: "
                    f"{max(a, b) if larger else min(a, b)} × ₦{commas(unit)} = "
                    f"₦{commas(share)}.",
                    f"The {'larger' if larger else 'smaller'} share is "
                    f"{max(a, b) if larger else min(a, b)} "
                    f"part{'s' if (max(a, b) if larger else min(a, b)) > 1 else ''}: "
                    f"₦{commas(share)}.",
                ),
                simple(
                    f"Check: the two shares are ₦{commas(unit * a)} and "
                    f"₦{commas(unit * b)}, which add up to ₦{commas(total)}. ✓"
                ),
            ],
            shown=f"₦{commas(share)}",
            title="Sharing in a ratio",
        )

    if level < 0.85:
        a, b = r(2, 9), r(1, 7)

        while a == b or math.gcd(a, b) != 1:
            a, b = r(2, 9), r(1, 7)

        unit = r(3, 15)
        total = unit * (a + b)
        return Problem(
            f"In a class, the ratio of girls to boys is {a} : {b}. There are {total} "
            "pupils. How many boys are there?",
            unit * b,
            [
                both(
                    f"Girls : boys = {a} : {b} means {a} parts are girls and {b} "
                    f"part{'s are' if b > 1 else ' is'} boys. Together that is {a} + {b} = {a + b} parts, and they "
                    f"make {total} pupils. So one part is {total} ÷ {a + b} = {unit}.",
                    f"{a} + {b} = {a + b} parts make {total} pupils, so one part is "
                    f"{total} ÷ {a + b} = {unit}.",
                ),
                f"Boys: {b} × {unit} = {unit * b}.",
                simple(
                    f"Check: girls are {a} × {unit} = {a * unit}, and {a * unit} + "
                    f"{unit * b} = {total}. ✓"
                ),
            ],
            title="Finding a part",
        )

    parts = sorted(rng.sample(range(1, 10), 3))
    unit = r(2, 30) * 500
    total = unit * sum(parts)
    rng.shuffle(parts)
    largest = max(parts) * unit
    return Problem(
        f"₦{commas(total)} is shared among three children in the ratio "
        f"{parts[0]} : {parts[1]} : {parts[2]}. How many naira is the largest share?",
        largest,
        [
            both(
                f"Each number in the ratio is a number of parts. Total parts: "
                f"{' + '.join(map(str, parts))} = {sum(parts)}.",
                f"Total parts: {' + '.join(map(str, parts))} = {sum(parts)}.",
            ),
            f"One part: ₦{commas(total)} ÷ {sum(parts)} = ₦{commas(unit)}.",
            both(
                f"The largest share has the most parts, {max(parts)}. Largest share: "
                f"{max(parts)} × ₦{commas(unit)} = ₦{commas(largest)}.",
                f"Largest share: {max(parts)} × ₦{commas(unit)} = ₦{commas(largest)}.",
            ),
        ],
        shown=f"₦{commas(largest)}",
        title="Sharing in a three-part ratio",
    )


# ------------------------------------------------------------- percentages

NICE_PERCENTS = [5, 10, 15, 20, 25, 30, 35, 40, 45, 60, 75, 12.5, 2.5, 7.5]


def _pct_text(p: float | Fraction) -> str:
    return dstr(Fraction(p).limit_denominator(1000))


def percentages(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.25:
        p = rng.choice([5, 10, 15, 20, 25, 30, 40, 60, 75, 35, 45])
        n = r(2, 40) * 20
        value = Fraction(p * n, 100)

        while value.denominator != 1:
            n = r(2, 40) * 20
            value = Fraction(p * n, 100)

        return Problem(
            f"What is {p}% of {n}?",
            int(value),
            [
                both(
                    f"Per cent means out of 100, so {p}% = {p}/100.",
                    f"{p}% = {p}/100.",
                ),
                simple(f'"Of" means multiply, so work out {p}/100 × {n}.'),
                both(
                    f"{n} ÷ 100 = {dstr(Fraction(n, 100))}, and {dstr(Fraction(n, 100))} "
                    f"× {p} = {int(value)}. (This is 1% of {n}, times {p}.)",
                    f"{p}/100 × {n} = {int(value)}.",
                ),
            ],
            title="Percentage of a quantity",
        )

    if level < 0.45:
        p = rng.choice([4, 5, 8, 10, 12, 15, 20, 24, 25, 30, 40, 45, 60, 75, 80])
        whole = r(2, 30) * 25
        part = Fraction(p * whole, 100)

        while part.denominator != 1:
            whole = r(2, 30) * 25
            part = Fraction(p * whole, 100)

        return Problem(
            f"Write {int(part)} as a percentage of {whole}. Give the number only.",
            p,
            [
                simple(
                    f"Write a fraction with the part on top and the whole at the "
                    f"bottom: {int(part)}/{whole}."
                ),
                both(
                    f"Multiply by 100 to turn it into a percentage: {int(part)}/{whole} "
                    f"× 100 = {commas(int(part) * 100)} ÷ {whole} = {p}%.",
                    f"{int(part)}/{whole} × 100 = {p}%.",
                ),
                simple(f"Check: {p}% of {whole} = {int(part)}. ✓"),
            ],
            shown=f"{p}%",
            title="One number as a percentage of another",
        )

    increase = level < 0.65
    while True:
        p = Fraction(rng.choice(NICE_PERCENTS)).limit_denominator(10)
        base = r(4, 400) * 100 if level >= 0.65 else r(2, 60) * 20
        change = p * base / 100

        if change.denominator == 1:
            break

    if level < 0.85:
        new = base + change if increase else base - change
        money = "" if increase else "₦"
        what = "rose" if increase else "fell"
        context = (
            f"A school had {base} pupils. The number {what} by {_pct_text(p)}%. How "
            "many pupils are there now?"
            if increase
            else f"A phone costs ₦{commas(base)}. Its price is cut by {_pct_text(p)}%. "
            "What is the new price, in naira?"
        )
        return Problem(
            context,
            int(new),
            [
                both(
                    f"First find how much it changes by: {_pct_text(p)}% of "
                    f"{commas(base)} = {_pct_text(p)}/100 × {commas(base)} = "
                    f"{commas(int(change))}.",
                    f"{_pct_text(p)}% of {commas(base)} = {commas(int(change))}.",
                ),
                both(
                    f"It {'went up, so add' if increase else 'went down, so take away'}: "
                    f"{commas(base)} {'+' if increase else '-'} {commas(int(change))} = "
                    f"{commas(int(new))}.",
                    f"{commas(base)} {'+' if increase else '-'} {commas(int(change))} = "
                    f"{commas(int(new))}.",
                ),
            ],
            shown=f"{money}{commas(int(new))}",
            title="Increasing and decreasing by a percentage",
        )

    p = rng.choice([10, 20, 25, 40, 50, 5, 15])
    original = r(2, 80) * 200
    new = Fraction(original * (100 + p), 100)
    return Problem(
        f"After a {p}% increase, the price of a bag of rice is ₦{commas(int(new))}. "
        "What was the price before the increase, in naira?",
        original,
        [
            both(
                f"The old price is 100%. After a {p}% increase, the new price is "
                f"100% + {p}% = {100 + p}% of the old price.",
                f"The new price is {100 + p}% of the old price.",
            ),
            both(
                f"So {100 + p}% is ₦{commas(int(new))}. Find 1% by dividing by "
                f"{100 + p}: ₦{commas(int(new))} ÷ {100 + p} = "
                f"₦{dstr(Fraction(int(new), 100 + p))}.",
                f"1% is ₦{commas(int(new))} ÷ {100 + p} = ₦{dstr(Fraction(int(new), 100 + p))}.",
            ),
            both(
                f"The old price is 100%: 100 × ₦{dstr(Fraction(int(new), 100 + p))} = "
                f"₦{commas(original)}.",
                f"100% is ₦{commas(original)}.",
            ),
            simple(
                f"Check: {p}% of ₦{commas(original)} is "
                f"₦{commas(int(new) - original)}, and ₦{commas(original)} + "
                f"₦{commas(int(new) - original)} = ₦{commas(int(new))}. ✓"
            ),
        ],
        shown=f"₦{commas(original)}",
        title="Finding the original amount",
    )


# ------------------------------------------------------------ profit, loss


ITEMS = ["radio", "bicycle", "table", "phone", "sewing machine", "fan", "bag of rice"]


def profit_loss(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    item = rng.choice(ITEMS)

    if level < 0.2:
        cost = r(5, 80) * 500
        sell = cost + r(-10, 20) * 250

        while sell == cost or sell <= 0:
            sell = cost + r(-10, 20) * 250

        gain = sell > cost
        return Problem(
            f"A {item} is bought for ₦{commas(cost)} and sold for ₦{commas(sell)}. "
            f"What is the {'profit' if gain else 'loss'}, in naira?",
            abs(sell - cost),
            [
                simple(
                    f"The cost price is what was paid: ₦{commas(cost)}. The selling "
                    f"price is what it was sold for: ₦{commas(sell)}."
                ),
                f"{'Selling price is more than cost price, so it is a profit' if gain else 'Selling price is less than cost price, so it is a loss'}.",
                both(
                    f"{'Profit = selling price - cost price' if gain else 'Loss = cost price - selling price'}"
                    f": {commas(max(sell, cost))} - {commas(min(sell, cost))} = "
                    f"{commas(abs(sell - cost))}.",
                    f"{commas(max(sell, cost))} - {commas(min(sell, cost))} = "
                    f"{commas(abs(sell - cost))}.",
                ),
            ],
            shown=f"₦{commas(abs(sell - cost))}",
            title="Profit or loss",
        )

    while True:
        p = rng.choice([5, 10, 12, 15, 20, 25, 30, 40, 50])
        cost = r(4, 100) * 500
        change = Fraction(cost * p, 100)

        if change.denominator == 1:
            break

    gain = rng.random() < 0.6
    sell = cost + int(change) if gain else cost - int(change)
    word = "profit" if gain else "loss"

    if level < 0.45:
        return Problem(
            f"A {item} bought for ₦{commas(cost)} is sold for ₦{commas(sell)}. What "
            f"is the {word} percentage? Give the number only.",
            p,
            [
                both(
                    f"{word.capitalize()} = "
                    f"{'selling price - cost price' if gain else 'cost price - selling price'}"
                    f" = {commas(max(sell, cost))} - {commas(min(sell, cost))} = "
                    f"₦{commas(int(change))}.",
                    f"{word.capitalize()}: ₦{commas(int(change))}.",
                ),
                simple(
                    f"A {word} percentage is always worked out on the cost price (what "
                    "was paid)."
                ),
                (
                    f"{word.capitalize()} % = {commas(int(change))}/{commas(cost)} × 100 = "
                    f"{p}%."
                ),
            ],
            shown=f"{p}%",
            title="Profit and loss percentage",
        )

    if level < 0.7:
        return Problem(
            f"A {item} bought for ₦{commas(cost)} is sold at a {word} of {p}%. What "
            "is the selling price, in naira?",
            sell,
            [
                both(
                    f"The {word} is {p}% of the cost price: {p}/100 × {commas(cost)} = "
                    f"₦{commas(int(change))}.",
                    f"{p}% of ₦{commas(cost)} = ₦{commas(int(change))}.",
                ),
                both(
                    f"A {word} means the item was sold for "
                    f"{'more, so add' if gain else 'less, so take away'}. Selling price "
                    f"= {commas(cost)} {'+' if gain else '-'} {commas(int(change))} = "
                    f"₦{commas(sell)}.",
                    f"Selling price = {commas(cost)} {'+' if gain else '-'} "
                    f"{commas(int(change))} = ₦{commas(sell)}.",
                ),
            ],
            shown=f"₦{commas(sell)}",
            title="Selling price from a percentage",
        )

    if level < 0.85:
        return Problem(
            f"A trader sold a {item} for ₦{commas(sell)} and made a {word} of {p}%. "
            "What did she pay for it, in naira?",
            cost,
            [
                both(
                    f"The cost price is 100%. A {p}% {word} means the selling price is "
                    f"100% {'+' if gain else '-'} {p}% = "
                    f"{100 + p if gain else 100 - p}% of the cost price.",
                    f"The selling price is {100 + p if gain else 100 - p}% of the cost "
                    "price.",
                ),
                both(
                    f"So {100 + p if gain else 100 - p}% is ₦{commas(sell)}. Divide by "
                    f"{100 + p if gain else 100 - p} to get 1%, then multiply by 100: "
                    f"₦{commas(sell)} × 100 ÷ {100 + p if gain else 100 - p} = "
                    f"₦{commas(cost)}.",
                    f"Cost = ₦{commas(sell)} × 100 ÷ {100 + p if gain else 100 - p} = "
                    f"₦{commas(cost)}.",
                ),
                simple(
                    f"Check: {p}% of ₦{commas(cost)} is ₦{commas(int(change))}, and "
                    f"₦{commas(cost)} {'+' if gain else '-'} ₦{commas(int(change))} = "
                    f"₦{commas(sell)}. ✓"
                ),
            ],
            shown=f"₦{commas(cost)}",
            title="Cost price from a percentage",
        )

    while True:
        count = r(10, 50)
        unit_cost = r(2, 12) * 50
        unit_sell = unit_cost + r(1, 10) * 25
        total_cost, total_sell = count * unit_cost, count * unit_sell
        pct = Fraction(total_sell - total_cost, total_cost) * 100

        if pct.denominator == 1:
            break

    return Problem(
        f"A trader buys {count} exercise books at ₦{commas(unit_cost)} each and "
        f"sells them all at ₦{commas(unit_sell)} each. What is her profit "
        "percentage? Give the number only.",
        int(pct),
        [
            both(
                f"Total cost price: {count} × {commas(unit_cost)} = "
                f"₦{commas(total_cost)}. Total selling price: {count} × "
                f"{commas(unit_sell)} = ₦{commas(total_sell)}.",
                f"Cost: {count} × {commas(unit_cost)} = ₦{commas(total_cost)}. Sales: "
                f"{count} × {commas(unit_sell)} = ₦{commas(total_sell)}.",
            ),
            both(
                f"Profit = selling price - cost price = {commas(total_sell)} - "
                f"{commas(total_cost)} = ₦{commas(total_sell - total_cost)}.",
                f"Profit: ₦{commas(total_sell - total_cost)}.",
            ),
            simple("Profit percentage is worked out on the cost price."),
            (
                f"Profit % = {commas(total_sell - total_cost)}/{commas(total_cost)} × 100 "
                f"= {int(pct)}%."
            ),
        ],
        shown=f"{int(pct)}%",
        title="Profit on many items",
    )


# --------------------------------------------------------- simple interest


def simple_interest(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    while True:
        principal = r(2, 100) * 1000
        rate = rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15])
        years = r(1, 6)
        months = rng.choice([3, 6, 9, 18])
        interest = Fraction(principal * rate * years, 100)
        month_interest = Fraction(principal * rate * months, 1200)

        if interest.denominator == 1 and month_interest.denominator == 1:
            break

    i = int(interest)

    if level < 0.25:
        return Problem(
            f"Find the simple interest on ₦{commas(principal)} for {years} year"
            f"{'s' if years > 1 else ''} at {rate}% per annum. Give the number of "
            "naira.",
            i,
            [
                both(
                    f"Write what we know: P (principal) = {commas(principal)}, R (rate) "
                    f"= {rate}, T (time in years) = {years}. Use I = P × R × T ÷ 100.",
                    "I = P × R × T ÷ 100.",
                ),
                f"I = {commas(principal)} × {rate} × {years} ÷ 100 = {commas(i)}.",
                simple(
                    f"Check: one year's interest is {rate}% of {commas(principal)} = "
                    f"{commas(principal * rate // 100)}, and {years} × "
                    f"{commas(principal * rate // 100)} = {commas(i)}. ✓"
                ),
            ],
            shown=f"₦{commas(i)}",
            title="Simple interest",
        )

    if level < 0.45:
        return Problem(
            f"₦{commas(principal)} is borrowed for {years} year{'s' if years > 1 else ''}"
            f" at {rate}% simple interest per annum. What is the total amount to "
            "repay, in naira?",
            principal + i,
            [
                both(
                    f"First find the interest with I = P × R × T ÷ 100: "
                    f"{commas(principal)} × {rate} × {years} ÷ 100 = ₦{commas(i)}.",
                    f"Interest = {commas(principal)} × {rate} × {years} ÷ 100 = ₦{commas(i)}.",
                ),
                both(
                    f"The borrower pays back the money borrowed plus the interest. "
                    f"Amount = principal + interest = {commas(principal)} + {commas(i)} = "
                    f"₦{commas(principal + i)}.",
                    f"Amount = principal + interest = ₦{commas(principal + i)}.",
                ),
            ],
            shown=f"₦{commas(principal + i)}",
            title="Amount to repay",
        )

    if level < 0.6:
        mi = int(month_interest)
        return Problem(
            f"Find the simple interest on ₦{commas(principal)} for {months} months "
            f"at {rate}% per annum. Give the number of naira.",
            mi,
            [
                both(
                    f"In the formula, T must be in years. There are 12 months in a "
                    f"year, so {months} months = {months}/12 of a year.",
                    f"{months} months = {months}/12 of a year.",
                ),
                f"I = {commas(principal)} × {rate} × {months}/12 ÷ 100 = {commas(mi)}.",
            ],
            shown=f"₦{commas(mi)}",
            title="Interest for part of a year",
        )

    if level < 0.75:
        return Problem(
            f"How many years does it take ₦{commas(principal)} to earn ₦{commas(i)} "
            f"simple interest at {rate}% per annum?",
            years,
            [
                both(
                    f"Simple interest is the same every year. One year's interest is "
                    f"{rate}% of {commas(principal)}: {commas(principal)} × {rate} ÷ 100 "
                    f"= ₦{commas(principal * rate // 100)}.",
                    f"One year's interest: {commas(principal)} × {rate} ÷ 100 = "
                    f"₦{commas(principal * rate // 100)}.",
                ),
                both(
                    f"How many years of ₦{commas(principal * rate // 100)} make "
                    f"₦{commas(i)}? T = {commas(i)} ÷ "
                    f"{commas(principal * rate // 100)} = {years}.",
                    f"T = {commas(i)} ÷ {commas(principal * rate // 100)} = {years}.",
                ),
            ],
            shown=f"{years} years",
            title="Finding the time",
        )

    if level < 0.9:
        return Problem(
            f"₦{commas(principal)} earns ₦{commas(i)} simple interest in {years} year"
            f"{'s' if years > 1 else ''}. What is the rate per annum? Give the number "
            "only.",
            rate,
            [
                both(
                    "We want the rate, so rearrange I = P × R × T ÷ 100 to get "
                    "R = I × 100 ÷ (P × T).",
                    "R = I × 100 ÷ (P × T).",
                ),
                f"R = {commas(i)} × 100 ÷ ({commas(principal)} × {years}) = {rate}.",
                simple(
                    f"Check: {commas(principal)} × {rate} × {years} ÷ 100 = {commas(i)}. ✓"
                ),
            ],
            shown=f"{rate}%",
            title="Finding the rate",
        )

    return Problem(
        f"What sum of money earns ₦{commas(i)} simple interest in {years} year"
        f"{'s' if years > 1 else ''} at {rate}% per annum, in naira?",
        principal,
        [
            both(
                "We want the principal (the sum of money), so rearrange "
                "I = P × R × T ÷ 100 to get P = I × 100 ÷ (R × T).",
                "P = I × 100 ÷ (R × T).",
            ),
            f"P = {commas(i)} × 100 ÷ ({rate} × {years}) = {commas(principal)}.",
            simple(
                f"Check: {commas(principal)} × {rate} × {years} ÷ 100 = {commas(i)}. ✓"
            ),
        ],
        shown=f"₦{commas(principal)}",
        title="Finding the principal",
    )


# Sensible marked prices, in hundreds of naira.
PRICES = {
    "shirt": (30, 150),
    "school bag": (40, 250),
    "mattress": (400, 1500),
    "cooker": (600, 3000),
    "television": (900, 4000),
    "fridge": (1500, 6000),
}


def discount_commission(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    item, (low, high) = rng.choice(list(PRICES.items()))

    while True:
        p = rng.choice([5, 10, 15, 20, 25, 30, 40])
        marked = r(low, high) * 100
        off = Fraction(marked * p, 100)

        if off.denominator == 1:
            break

    off = int(off)

    if level < 0.25:
        return Problem(
            f"A {item} is marked ₦{commas(marked)}. A discount of {p}% is given. How "
            "much is the discount, in naira?",
            off,
            [
                simple(
                    "A discount is money taken off the marked price. It is a "
                    "percentage of the marked price."
                ),
                f"{p}% of ₦{commas(marked)} = {p}/100 × {commas(marked)} = ₦{commas(off)}.",
            ],
            shown=f"₦{commas(off)}",
            title="Discount",
        )

    if level < 0.5:
        return Problem(
            f"A {item} is marked ₦{commas(marked)}. After a {p}% discount, what is the "
            "price paid, in naira?",
            marked - off,
            [
                both(
                    f"First find the discount: {p}% of ₦{commas(marked)} = {p}/100 × "
                    f"{commas(marked)} = ₦{commas(off)}.",
                    f"Discount: {p}% of ₦{commas(marked)} = ₦{commas(off)}.",
                ),
                both(
                    f"The discount is taken off, so subtract. Price paid: "
                    f"{commas(marked)} - {commas(off)} = ₦{commas(marked - off)}.",
                    f"Price paid: {commas(marked)} - {commas(off)} = ₦{commas(marked - off)}.",
                ),
                simple(
                    f"Check in one step: the buyer pays {100 - p}% of the price. "
                    f"{100 - p}/100 × {commas(marked)} = {commas(marked - off)}. ✓"
                ),
            ],
            shown=f"₦{commas(marked - off)}",
            title="Price after discount",
        )

    if level < 0.75:
        rate = Fraction(rng.choice([3, 4, 5, 6, 8, 10]), 2)
        sale = r(150, 1500) * 10_000
        commission = rate * sale / 100

        while commission.denominator != 1:
            sale = r(150, 1500) * 10_000
            commission = rate * sale / 100

        return Problem(
            f"An agent earns {dstr(rate)}% commission. She sells a car for "
            f"₦{commas(sale)}. What is her commission, in naira?",
            int(commission),
            [
                simple(
                    "Commission is a percentage of the value of what the agent sells."
                ),
                both(
                    f"1% of ₦{commas(sale)} is ₦{commas(sale)} ÷ 100 = "
                    f"₦{commas(sale // 100)}. So {dstr(rate)}% is {dstr(rate)} × "
                    f"₦{commas(sale // 100)} = ₦{commas(int(commission))}.",
                    f"{dstr(rate)}% of ₦{commas(sale)} = ₦{commas(int(commission))}.",
                ),
            ],
            shown=f"₦{commas(int(commission))}",
            title="Commission",
        )

    return Problem(
        f"After a {p}% discount, a {item} costs ₦{commas(marked - off)}. What was its "
        "marked price, in naira?",
        marked,
        [
            both(
                f"The marked price is 100%. After {p}% is taken off, the price paid "
                f"is 100% - {p}% = {100 - p}% of the marked price.",
                f"The price paid is {100 - p}% of the marked price.",
            ),
            both(
                f"So {100 - p}% is ₦{commas(marked - off)}. Divide by {100 - p} to "
                f"get 1%, then multiply by 100: {commas(marked - off)} × 100 ÷ "
                f"{100 - p} = ₦{commas(marked)}.",
                f"Marked price = {commas(marked - off)} × 100 ÷ {100 - p} = "
                f"₦{commas(marked)}.",
            ),
            simple(
                f"Check: {p}% of ₦{commas(marked)} is ₦{commas(off)}, and "
                f"₦{commas(marked)} - ₦{commas(off)} = ₦{commas(marked - off)}. ✓"
            ),
        ],
        shown=f"₦{commas(marked)}",
        title="Finding the marked price",
    )


def bills_and_tax(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.2:
        start = r(1000, 9000)
        used = r(40, 400)
        return Problem(
            f"An electricity meter reading went from {commas(start)} to "
            f"{commas(start + used)} units. How many units were used?",
            used,
            [
                simple(
                    "The meter keeps counting up. The units used are the difference "
                    "between the two readings."
                ),
                both(
                    f"Units used = new reading - old reading = {commas(start + used)} - "
                    f"{commas(start)} = {used}.",
                    f"Units used = new reading - old reading = {used}.",
                ),
            ],
            title="Reading a meter",
        )

    if level < 0.4:
        units, price = r(50, 400), r(40, 225)
        return Problem(
            f"A family uses {units} units of electricity at ₦{price} per unit. What is "
            "the cost, in naira?",
            units * price,
            [
                simple(
                    f"Each unit costs ₦{price}, so multiply the number of units by the "
                    "price of one unit."
                ),
                f"{units} × {price} = ₦{commas(units * price)}.",
            ],
            shown=f"₦{commas(units * price)}",
            title="Cost of electricity",
        )

    if level < 0.6:
        fixed = r(5, 20) * 100
        minutes, rate = r(20, 300), r(5, 40)
        total = fixed + minutes * rate
        return Problem(
            f"A phone plan charges ₦{commas(fixed)} a month plus ₦{rate} for each "
            f"minute of calls. Femi makes {minutes} minutes of calls in a month. What "
            "is his bill, in naira?",
            total,
            [
                both(
                    f"Cost of calls = minutes × price per minute: {minutes} × {rate} = "
                    f"₦{commas(minutes * rate)}.",
                    f"Calls: {minutes} × {rate} = ₦{commas(minutes * rate)}.",
                ),
                both(
                    f"The ₦{commas(fixed)} is paid every month whatever he uses, so add "
                    f"it on: {commas(fixed)} + {commas(minutes * rate)} = "
                    f"₦{commas(total)}.",
                    f"Total: {commas(fixed)} + {commas(minutes * rate)} = ₦{commas(total)}.",
                ),
            ],
            shown=f"₦{commas(total)}",
            title="A monthly bill",
        )

    if level < 0.8:
        bill = r(2, 80) * 400
        vat = Fraction(bill * 75, 1000)
        return Problem(
            f"A restaurant bill is ₦{commas(bill)} before VAT. VAT is 7.5%. What is "
            "the total bill, in naira?",
            int(bill + vat),
            [
                both(
                    f"VAT is a tax added on top of the bill. VAT: 7.5% of "
                    f"₦{commas(bill)} = 7.5/100 × {commas(bill)} = ₦{commas(int(vat))}.",
                    f"VAT: 7.5% of ₦{commas(bill)} = ₦{commas(int(vat))}.",
                ),
                f"Total: {commas(bill)} + {commas(int(vat))} = ₦{commas(int(bill + vat))}.",
            ],
            shown=f"₦{commas(int(bill + vat))}",
            title="Adding VAT",
        )

    income = r(12, 60) * 100_000
    allowance = r(2, 10) * 50_000
    rate = rng.choice([5, 7, 8, 10])
    taxable = income - allowance
    tax = Fraction(taxable * rate, 100)
    return Problem(
        f"A man earns ₦{commas(income)} a year and has tax-free allowances of "
        f"₦{commas(allowance)}. Tax is {rate}% of taxable income. How much tax does "
        "he pay, in naira?",
        int(tax),
        [
            simple(
                "Allowances are not taxed. Tax is only charged on the rest, the "
                "taxable income."
            ),
            (
                f"Taxable income = {commas(income)} - {commas(allowance)} = "
                f"₦{commas(taxable)}."
            ),
            both(
                f"Tax = {rate}% of ₦{commas(taxable)} = {rate}/100 × {commas(taxable)} "
                f"= ₦{commas(int(tax))}.",
                f"Tax = {rate}% of ₦{commas(taxable)} = ₦{commas(int(tax))}.",
            ),
        ],
        shown=f"₦{commas(int(tax))}",
        title="Income tax",
    )


def multiply_divide_directed(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.3:
        a, b = r(2, 12), r(2, 12)
        a, b = rng.choice([(-a, b), (a, -b), (-a, -b)])

        if rng.random() < 0.5:
            return Problem(
                f"What is {_paren(a)} × {_paren(b)}?",
                a * b,
                [
                    simple(
                        f"First ignore the signs and multiply the sizes: {abs(a)} × "
                        f"{abs(b)} = {abs(a * b)}."
                    ),
                    (
                        "Same signs give a positive answer; different signs give a "
                        "negative answer."
                    ),
                    both(
                        f"Here the signs are "
                        f"{'the same, so the answer is positive' if a * b > 0 else 'different, so the answer is negative'}"
                        f": {a * b}.",
                        f"{abs(a)} × {abs(b)} = {abs(a * b)}, so the answer is {a * b}.",
                    ),
                ],
                title="Multiplying directed numbers",
            )

        return Problem(
            f"What is {_paren(a * b)} ÷ {_paren(b)}?",
            a,
            [
                both(
                    "Division follows the same sign rules as multiplication: same "
                    "signs give a positive answer, different signs give a negative "
                    "answer.",
                    "Division follows the same sign rules as multiplication.",
                ),
                both(
                    f"Ignore the signs and divide: {abs(a * b)} ÷ {abs(b)} = {abs(a)}. "
                    f"The signs are "
                    f"{'the same, so the answer is positive' if a > 0 else 'different, so the answer is negative'}"
                    f": {a}.",
                    f"{abs(a * b)} ÷ {abs(b)} = {abs(a)}, so the answer is {a}.",
                ),
            ],
            title="Dividing directed numbers",
        )

    if level < 0.6:
        values = [r(2, 6) * rng.choice([1, -1]) for _ in range(3)]

        while all(v > 0 for v in values):
            values[0] = -values[0]

        product = math.prod(values)
        negatives = sum(v < 0 for v in values)
        return Problem(
            f"What is {' × '.join(_paren(v) for v in values)}?",
            product,
            [
                simple(
                    "With more than two numbers, count the minus signs. An even number "
                    "of them gives a positive answer; an odd number gives a negative "
                    "answer."
                ),
                (
                    f"There {'is' if negatives == 1 else 'are'} {negatives} negative "
                    f"sign{'s' if negatives > 1 else ''}: "
                    f"{'an even number, so positive' if negatives % 2 == 0 else 'an odd number, so negative'}."
                ),
                (
                    f"{' × '.join(str(abs(v)) for v in values)} = {abs(product)}, so the "
                    f"answer is {product}."
                ),
            ],
            title="Several directed numbers",
        )

    a, b, c = -r(2, 9), r(2, 6), -r(2, 9)
    value = a * a - b * c

    if level < 0.8:
        return Problem(
            f"What is {_paren(a)}² - {b} × {_paren(c)}?",
            value,
            [
                both(
                    f"Powers first: ({a})² = ({a}) × ({a}) = {a * a}. Two negatives "
                    "make a positive.",
                    f"Powers first: ({a})² = {a * a}.",
                ),
                both(
                    f"Then multiply: {b} × ({c}) = {b * c}. Different signs make a "
                    "negative.",
                    f"Then multiply: {b} × ({c}) = {b * c}.",
                ),
                both(
                    f"Last, subtract: {a * a} - ({b * c}). Taking away a negative is the "
                    f"same as adding, so {a * a} + {-b * c} = {value}.",
                    f"{a * a} - ({b * c}) = {value}.",
                ),
            ],
            title="Order of operations with negatives",
        )

    d = r(2, 5)
    top = a * b
    value = Fraction(top, c) + d * c
    while value.denominator != 1:
        c = -rng.choice([v for v in range(2, 10) if top % v == 0] or [1])
        value = Fraction(top, c) + d * c

    return Problem(
        f"What is ({a} × {b}) ÷ ({c}) + {d} × ({c})?",
        int(value),
        [
            simple(
                "Follow the order: brackets first, then divide and multiply, then add."
            ),
            f"Brackets: {a} × {b} = {top}.",
            f"Divide: {top} ÷ ({c}) = {Fraction(top, c)}. Multiply: {d} × ({c}) = {d * c}.",
            f"Add: {Fraction(top, c)} + ({d * c}) = {int(value)}.",
        ],
        title="Order of operations with negatives",
    )


def approximating_calculations(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.3:
        while True:
            a = Fraction(r(101, 999), 10)
            b = Fraction(r(11, 99), 10)
            answer = dec(a * b, 1)

            if not answer.endswith("0") and (a * b * 10).denominator != 1:
                break

        return Problem(
            f"Work out {dstr(a)} × {dstr(b)} and give the answer correct to 1 decimal "
            "place.",
            answer,
            [
                both(
                    f"Work out the full answer first, without rounding: {dstr(a)} × "
                    f"{dstr(b)} = {dstr(a * b)}.",
                    f"{dstr(a)} × {dstr(b)} = {dstr(a * b)}.",
                ),
                both(
                    "To round to 1 decimal place, look at the second decimal place. If "
                    "it is 5 or more, round up; if it is 4 or less, keep the first "
                    f"decimal place as it is. So {dstr(a * b)} becomes {answer}.",
                    f"Look at the second decimal place to round: {answer}.",
                ),
            ],
            title="Rounding a product",
        )

    if level < 0.55:
        while True:
            a, b = r(100, 999), rng.choice([3, 6, 7, 9, 11, 12, 13])
            q = Fraction(a, b)
            if q.denominator == 1:
                continue
            answer = dec(q, max(0, 3 - len(str(int(q)))))
            if (
                not answer.endswith("0")
                and len(answer.replace(".", "").lstrip("0")) == 3
            ):
                break

        return Problem(
            f"Work out {a} ÷ {b} and give the answer correct to 3 significant figures.",
            answer,
            [
                f"{a} ÷ {b} = {dec(q, 5)}... (keep going past the third figure).",
                simple(
                    "Significant figures are counted from the first digit that is not "
                    "zero."
                ),
                both(
                    "Keep 3 significant figures. Look at the fourth: if it is 5 or "
                    f"more, round the third figure up. So the answer is {answer}.",
                    f"Keep 3 significant figures and round using the fourth: {answer}.",
                ),
            ],
            title="Rounding a quotient",
        )

    if level < 0.8:
        size, drum = r(3, 20), r(30, 250)

        while drum % size == 0:
            drum = r(30, 250)

        count = math.ceil(drum / size)
        return Problem(
            f"A {drum}-litre tank is filled from {size}-litre containers. How many "
            "containers of water are needed to fill it completely? (The last one "
            "need not be full.)",
            count,
            [
                both(
                    f"Divide the tank size by the container size: {drum} ÷ {size} = "
                    f"{dec(Fraction(drum, size), 2)}.",
                    f"{drum} ÷ {size} = {dec(Fraction(drum, size), 2)}.",
                ),
                both(
                    f"{count - 1} container{'s hold' if count > 2 else ' holds'} only "
                    f"{(count - 1) * size} litres, which "
                    f"is not enough. We need one more, so round up to {count}.",
                    f"{count - 1} container{'s are' if count > 2 else ' is'} not enough, so round "
                    f"up to {count}.",
                ),
            ],
            title="Rounding up in real life",
        )

    price, money = r(3, 60) * 10, r(10, 100) * 100

    while money % price == 0 or money < price:
        price, money = r(3, 60) * 10, r(10, 100) * 100

    count = money // price
    return Problem(
        f"Pens cost ₦{price} each. How many pens can you buy with ₦{commas(money)}?",
        count,
        [
            both(
                f"Divide the money by the price of one pen: {commas(money)} ÷ {price} = "
                f"{dec(Fraction(money, price), 2)}.",
                f"{commas(money)} ÷ {price} = {dec(Fraction(money, price), 2)}.",
            ),
            both(
                f"You cannot buy part of a pen, and {count + 1} pens would cost "
                f"₦{commas((count + 1) * price)}, which is too much. So round down to "
                f"{count}.",
                f"You cannot buy part of a pen, so round down to {count}.",
            ),
        ],
        title="Rounding down in real life",
    )


GENERATORS = {
    "jss2_standard_form": _wrap(standard_form, "Standard form"),
    "jss2_squares_square_roots": _wrap(squares_square_roots, "Squares and roots"),
    "jss2_ratio": _wrap(ratio, "Ratio"),
    "jss2_percentages": _wrap(percentages, "Percentages"),
    "jss2_profit_loss": _wrap(profit_loss, "Profit and loss"),
    "jss2_simple_interest": _wrap(simple_interest, "Simple interest"),
    "jss2_discount_commission": _wrap(discount_commission, "Discount and commission"),
    "jss2_bills_and_tax": _wrap(bills_and_tax, "Bills and tax"),
    "jss2_multiply_divide_directed": _wrap(
        multiply_divide_directed, "Directed numbers"
    ),
    "jss2_approximating_calculations": _wrap(
        approximating_calculations, "Approximating calculations"
    ),
}
