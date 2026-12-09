"""Generated examples and questions: JSS2 number and everyday arithmetic."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, build, commas, dec, dstr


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
                (
                    f"The point moves {move} place{'s' if move > 1 else ''} "
                    f"{'left' if power > 0 else 'right'}, so n = {power}."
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
                (
                    f"10^{power} moves the point {abs(power)} places "
                    f"{'right' if power > 0 else 'left'}."
                ),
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
        (
            f"{'Divide' if divide else 'Multiply'} the numbers: {dstr(a)} {op} {dstr(b)} = "
            f"{dstr(raw)}."
        ),
        (
            f"{'Subtract' if divide else 'Add'} the powers: 10^{m} {op} 10^{n} = "
            f"10^{power}."
        ),
    ]

    if extra:
        steps.append(
            f"{dstr(raw)} is not between 1 and 10: {dstr(raw)} = {dstr(mantissa)} × "
            f"10^{extra}, so the power becomes {power + extra}."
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
            [f"{n}² means {n} × {n} = {n * n}."],
            title="Squaring a number",
        )

    if level < 0.45:
        if rng.random() < 0.6:
            n = r(12, 45)
            steps = [f"Look for the number that multiplies by itself to give {n * n}."]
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
            return Problem(f"What is √{n * n}?", n, steps, title="Square roots")

        a, b = r(1, 9), r(2, 12)

        while math.gcd(a, b) != 1 or a >= b:
            a, b = r(1, 9), r(2, 12)

        return Problem(
            f"What is √({a * a}/{b * b})? Give a fraction, for example 2/3.",
            f"{a}/{b}",
            [
                "Take the square root of the top and of the bottom.",
                f"√{a * a} = {a} and √{b * b} = {b}, so the answer is {a}/{b}.",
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
                f"{dstr(root * root)} = {n * n}/100.",
                f"√{n * n} = {n} and √100 = 10, so the root is {n}/10 = {dstr(root)}.",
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
            f"{n} = {k} × {m}² = {k} × {m * m}.",
            f"{m}² is already a square; the factor {k} has no partner.",
            f"Multiplying by {k} gives {n * k} = ({k * m})².",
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
                f"The HCF of {a * k} and {b * k} is {k}.",
                f"Divide both by {k}: {a * k} ÷ {k} = {a} and {b * k} ÷ {k} = {b}.",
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
                f"Use the same unit: {y} {big} = {y * factor} {small}.",
                f"{a} : {b}. Divide both by their HCF, {g}: {answer}.",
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
                f"Total parts: {a} + {b} = {a + b}.",
                f"One part: ₦{commas(total)} ÷ {a + b} = ₦{commas(unit)}.",
                (
                    f"The {'larger' if larger else 'smaller'} share is "
                    f"{max(a, b) if larger else min(a, b)} parts: ₦{commas(share)}."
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
                (
                    f"{a} + {b} = {a + b} parts make {total} pupils, so one part is "
                    f"{total} ÷ {a + b} = {unit}."
                ),
                f"Boys: {b} × {unit} = {unit * b}.",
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
            f"Total parts: {' + '.join(map(str, parts))} = {sum(parts)}.",
            f"One part: ₦{commas(total)} ÷ {sum(parts)} = ₦{commas(unit)}.",
            f"Largest share: {max(parts)} × ₦{commas(unit)} = ₦{commas(largest)}.",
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
            [f"{p}% = {p}/100.", f"{p}/100 × {n} = {int(value)}."],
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
            [f"{int(part)}/{whole} × 100 = {p}%."],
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
                f"{_pct_text(p)}% of {commas(base)} = {commas(int(change))}.",
                (
                    f"{commas(base)} {'+' if increase else '-'} {commas(int(change))} = "
                    f"{commas(int(new))}."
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
            f"The new price is {100 + p}% of the old price.",
            f"1% is ₦{commas(int(new))} ÷ {100 + p} = ₦{dstr(Fraction(int(new), 100 + p))}.",
            f"100% is ₦{commas(original)}.",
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
                f"{'Selling price is more than cost price, so it is a profit' if gain else 'Selling price is less than cost price, so it is a loss'}.",
                (
                    f"{commas(max(sell, cost))} - {commas(min(sell, cost))} = "
                    f"{commas(abs(sell - cost))}."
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
                f"{word.capitalize()}: ₦{commas(int(change))}.",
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
                f"{p}% of ₦{commas(cost)} = ₦{commas(int(change))}.",
                (
                    f"Selling price = {commas(cost)} {'+' if gain else '-'} "
                    f"{commas(int(change))} = ₦{commas(sell)}."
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
                (
                    f"The selling price is {100 + p if gain else 100 - p}% of the cost "
                    "price."
                ),
                (
                    f"Cost = ₦{commas(sell)} × 100 ÷ {100 + p if gain else 100 - p} = "
                    f"₦{commas(cost)}."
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
            (
                f"Cost: {count} × {commas(unit_cost)} = ₦{commas(total_cost)}. Sales: "
                f"{count} × {commas(unit_sell)} = ₦{commas(total_sell)}."
            ),
            f"Profit: ₦{commas(total_sell - total_cost)}.",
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
                "I = P × R × T ÷ 100.",
                f"I = {commas(principal)} × {rate} × {years} ÷ 100 = {commas(i)}.",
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
                f"Interest = {commas(principal)} × {rate} × {years} ÷ 100 = ₦{commas(i)}.",
                f"Amount = principal + interest = ₦{commas(principal + i)}.",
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
                f"{months} months = {months}/12 of a year.",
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
                (
                    f"One year's interest: {commas(principal)} × {rate} ÷ 100 = "
                    f"₦{dstr(Fraction(principal * rate, 100))}."
                ),
                f"T = {commas(i)} ÷ {dstr(Fraction(principal * rate, 100))} = {years}.",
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
                "R = I × 100 ÷ (P × T).",
                f"R = {commas(i)} × 100 ÷ ({commas(principal)} × {years}) = {rate}.",
            ],
            shown=f"{rate}%",
            title="Finding the rate",
        )

    return Problem(
        f"What sum of money earns ₦{commas(i)} simple interest in {years} year"
        f"{'s' if years > 1 else ''} at {rate}% per annum, in naira?",
        principal,
        [
            "P = I × 100 ÷ (R × T).",
            f"P = {commas(i)} × 100 ÷ ({rate} × {years}) = {commas(principal)}.",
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
                f"{p}% of ₦{commas(marked)} = {p}/100 × {commas(marked)} = ₦{commas(off)}."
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
                f"Discount: {p}% of ₦{commas(marked)} = ₦{commas(off)}.",
                f"Price paid: {commas(marked)} - {commas(off)} = ₦{commas(marked - off)}.",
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
            [f"{dstr(rate)}% of ₦{commas(sale)} = ₦{commas(int(commission))}."],
            shown=f"₦{commas(int(commission))}",
            title="Commission",
        )

    return Problem(
        f"After a {p}% discount, a {item} costs ₦{commas(marked - off)}. What was its "
        "marked price, in naira?",
        marked,
        [
            f"The price paid is {100 - p}% of the marked price.",
            (
                f"Marked price = {commas(marked - off)} × 100 ÷ {100 - p} = "
                f"₦{commas(marked)}."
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
            [f"Units used = new reading - old reading = {used}."],
            title="Reading a meter",
        )

    if level < 0.4:
        units, price = r(50, 400), r(40, 225)
        return Problem(
            f"A family uses {units} units of electricity at ₦{price} per unit. What is "
            "the cost, in naira?",
            units * price,
            [f"{units} × {price} = ₦{commas(units * price)}."],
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
                f"Calls: {minutes} × {rate} = ₦{commas(minutes * rate)}.",
                f"Total: {commas(fixed)} + {commas(minutes * rate)} = ₦{commas(total)}.",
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
                f"VAT: 7.5% of ₦{commas(bill)} = ₦{commas(int(vat))}.",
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
            (
                f"Taxable income = {commas(income)} - {commas(allowance)} = "
                f"₦{commas(taxable)}."
            ),
            f"Tax = {rate}% of ₦{commas(taxable)} = ₦{commas(int(tax))}.",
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
                    (
                        "Same signs give a positive answer; different signs give a "
                        "negative answer."
                    ),
                    f"{abs(a)} × {abs(b)} = {abs(a * b)}, so the answer is {a * b}.",
                ],
                title="Multiplying directed numbers",
            )

        return Problem(
            f"What is {_paren(a * b)} ÷ {_paren(b)}?",
            a,
            [
                "Division follows the same sign rules as multiplication.",
                f"{abs(a * b)} ÷ {abs(b)} = {abs(a)}, so the answer is {a}.",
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
                f"Powers first: ({a})² = {a * a}.",
                f"Then multiply: {b} × ({c}) = {b * c}.",
                f"{a * a} - ({b * c}) = {value}.",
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
                f"{dstr(a)} × {dstr(b)} = {dstr(a * b)}.",
                f"Look at the second decimal place to round: {answer}.",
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
                f"Keep 3 significant figures and round using the fourth: {answer}.",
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
                f"{drum} ÷ {size} = {dec(Fraction(drum, size), 2)}.",
                f"{count - 1} containers are not enough, so round up to {count}.",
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
            f"{commas(money)} ÷ {price} = {dec(Fraction(money, price), 2)}.",
            f"You cannot buy part of a pen, so round down to {count}.",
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
