"""Generated examples and questions: JSS1 fraction and decimal operations,
order of operations, approximation and base-two arithmetic."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import (
    Problem,
    both,
    build,
    commas,
    dec,
    dstr,
    frac,
    frac_answer,
    mixed,
    simple,
)

# ---------------------------------------------------------------- fractions


def _proper(rng: random.Random, low: int, high: int) -> Fraction:
    while True:
        d = rng.randint(low, high)
        n = rng.randint(1, d - 1)

        if math.gcd(n, d) == 1:
            return Fraction(n, d)


def _mixed_number(rng: random.Random, whole: tuple[int, int]) -> Fraction:
    return rng.randint(*whole) + _proper(rng, 2, 9)


def _tidy(n: int, d: int) -> list[str]:
    """Steps that simplify n/d and turn it into a whole or mixed number."""

    steps = []
    g = math.gcd(n, d)

    if g > 1:
        steps.append(
            f"Simplify {n}/{d}. The HCF of {n} and {d} is {g}. Divide the top and "
            f"bottom by {g}: {n}/{d} = {n // g}/{d // g}."
        )
        n, d = n // g, d // g

    if d == 1:
        steps.append(f"A bottom number of 1 means a whole number: {n}/1 = {n}.")
    elif n > d:
        whole, left = divmod(n, d)
        steps.append(
            f"The top is bigger than the bottom, so change {n}/{d} to a mixed "
            f"number: {n} ÷ {d} = {whole} remainder {left}, so {n}/{d} = "
            f"{whole} {left}/{d}."
        )

    return steps


def _to_improper(value: Fraction) -> str:
    whole = value.numerator // value.denominator
    part = value - whole
    d = value.denominator
    return (
        f"{mixed(value)}: {whole} × {d} + {part.numerator} = {value.numerator}, "
        f"so {mixed(value)} = {frac(value)}"
    )


def _add_steps(a: Fraction, b: Fraction, sign: int) -> list[str]:
    op = "+" if sign > 0 else "-"
    verb = "add" if sign > 0 else "take away"
    d = math.lcm(a.denominator, b.denominator)
    an, bn = int(a * d), int(b * d)
    steps = []

    if a.denominator == b.denominator:
        steps.append(
            both(
                f"The bottom numbers are the same ({d}), so the pieces are the same "
                f"size. Just {verb} the top numbers and keep the bottom number: "
                f"{an} {op} {bn} = {an + sign * bn}, so the answer is "
                f"{an + sign * bn}/{d}.",
                f"Same denominator, so {verb} the numerators: {an} {op} {bn} = {an + sign * bn}, giving {an + sign * bn}/{d}.",
            )
        )
    else:
        steps.append(
            simple(
                "The bottom numbers are different, so the pieces are different "
                "sizes. First make the bottom numbers the same."
            )
        )
        steps.append(
            both(
                f"The LCM of {a.denominator} and {b.denominator} is {d}, so use "
                f"{d} as the new bottom number.",
                f"Use the LCM of {a.denominator} and {b.denominator}, {d}, as the denominator.",
            )
        )

        for f in (a, b):
            k = d // f.denominator

            if k > 1:
                steps.append(
                    f"{frac(f)}: {f.denominator} × {k} = {d}, so multiply the top "
                    f"and bottom by {k}. {frac(f)} = {f.numerator * k}/{d}."
                )

        steps.append(
            both(
                f"Now {verb} the top numbers and keep the bottom: {an}/{d} {op} "
                f"{bn}/{d} = {an + sign * bn}/{d}.",
                f"{an}/{d} {op} {bn}/{d} = {an + sign * bn}/{d}.",
            )
        )

    steps += _tidy(an + sign * bn, d)
    return steps


def add_subtract_fractions(rng: random.Random, level: float) -> Problem:
    while True:
        if level < 0.25:
            d = rng.randint(5, 15)
            a = Fraction(rng.randint(1, d - 2), d)
            b = Fraction(rng.randint(1, d - 1), d)
            sign = rng.choice([1, -1])

            if a.denominator != d or b.denominator != d:
                continue
        elif level < 0.75:
            a = _proper(rng, 2, 6 + round(8 * level))
            b = _proper(rng, 2, 6 + round(8 * level))
            sign = 1 if level < 0.5 else -1
        else:
            a = _mixed_number(rng, (1, 6))
            b = _mixed_number(rng, (1, 4))
            sign = rng.choice([1, -1])

        if a.denominator == b.denominator and level >= 0.25:
            continue

        result = a + sign * b

        if result <= 0 or result.denominator == 1:
            continue

        if level < 0.75 and result >= 1:
            continue

        if level >= 0.75 and result < 1:
            continue

        break

    op = "+" if sign > 0 else "-"
    instruction, answer = frac_answer(result)
    shown_a = mixed(a) if level >= 0.75 else frac(a)
    shown_b = mixed(b) if level >= 0.75 else frac(b)
    steps = []

    if level >= 0.75:
        steps.append(
            both(
                "Change each mixed number to an improper fraction. Multiply the "
                "whole number by the bottom, then add the top. "
                f"{_to_improper(a)}. {_to_improper(b)}.",
                f"As improper fractions: {_to_improper(a)}. {_to_improper(b)}.",
            )
        )

    steps += _add_steps(a, b, sign)

    if level > 0.6 and level < 0.75 and rng.random() < 0.5:
        prompt = (
            f"Ada had {frac(a)} of a cake and gave away {frac(b)} of the cake. "
            f"What fraction of the cake does she have left? {instruction}"
        )
    else:
        prompt = f"Work out {shown_a} {op} {shown_b}. {instruction}"

    return Problem(prompt, answer, steps, title="Adding and subtracting fractions")


def multiply_divide_fractions(rng: random.Random, level: float) -> Problem:
    if 0.25 <= level < 0.5:
        f = _proper(rng, 3, 9)
        unit = rng.choice([20, 40, 50, 100, 200, 500])
        amount = f.denominator * unit * rng.randint(1, 6)
        answer = amount * f
        return Problem(
            f"What is {frac(f)} of ₦{commas(amount)}? Give the number of naira.",
            int(answer),
            [
                simple(
                    f"{frac(f)} means: share into {f.denominator} equal parts and "
                    f"take {f.numerator} of them."
                ),
                (
                    f"Share into {f.denominator} equal parts: ₦{commas(amount)} ÷ "
                    f"{f.denominator} = ₦{commas(amount // f.denominator)}. That "
                    f"is 1/{f.denominator}."
                ),
                (
                    f"Take {f.numerator} of those parts: "
                    f"₦{commas(amount // f.denominator)} × {f.numerator} = "
                    f"₦{commas(int(answer))}."
                ),
            ][: 3 if f.numerator > 1 else 2],
            shown=f"₦{commas(int(answer))}",
            title="A fraction of a quantity",
        )

    while True:
        if level < 0.25:
            a, b = _proper(rng, 2, 9), _proper(rng, 2, 12)
            divide = False
        elif level < 0.75:
            a, b = _proper(rng, 2, 12), _proper(rng, 2, 12)
            divide = True
        else:
            a = _mixed_number(rng, (1, 4))
            b = _mixed_number(rng, (1, 3)) if rng.random() < 0.6 else _proper(rng, 2, 6)
            divide = rng.random() < 0.5

        result = a / b if divide else a * b

        if result.denominator != 1 or level >= 0.5:
            break

    instruction, answer = frac_answer(result)
    sa = mixed(a) if level >= 0.75 else frac(a)
    sb = mixed(b) if level >= 0.75 else frac(b)
    steps = []

    if level >= 0.75:
        changes = [_to_improper(f) for f in (a, b) if f > 1]
        steps.append(
            both(
                "First change each mixed number to an improper fraction. Multiply "
                "the whole number by the bottom, then add the top. "
                + ". ".join(changes)
                + ".",
                f"As improper fractions: {_to_improper(a)}. {_to_improper(b)}.",
            )
        )

    if divide:
        steps.append(
            both(
                "To divide by a fraction: keep the first fraction, change ÷ to ×, "
                f"and turn the second fraction upside down. {frac(b)} upside down is "
                f"{b.denominator}/{b.numerator}.",
                f"Keep, change, flip: {frac(b)} becomes {b.denominator}/{b.numerator}.",
            )
        )
        steps.append(
            f"So {frac(a)} ÷ {frac(b)} = {frac(a)} × {b.denominator}/{b.numerator}."
        )
        top, bottom = a.numerator * b.denominator, a.denominator * b.numerator
        steps.append(
            "Multiply the tops together and the bottoms together: "
            f"({a.numerator} × {b.denominator})/({a.denominator} × {b.numerator})"
            f" = {top}/{bottom}."
        )
    else:
        top, bottom = a.numerator * b.numerator, a.denominator * b.denominator
        steps.append(
            both(
                "To multiply fractions, multiply the tops together and the bottoms "
                "together. The bottoms do not need to be the same: "
                f"({a.numerator} × {b.numerator})/({a.denominator} × {b.denominator})"
                f" = {top}/{bottom}.",
                f"Multiply the numerators and the denominators: ({a.numerator} × {b.numerator})/({a.denominator} × {b.denominator}) = {top}/{bottom}.",
            )
        )

    steps += _tidy(top, bottom)
    op = "÷" if divide else "×"
    return Problem(
        f"Work out {sa} {op} {sb}. {instruction}",
        answer,
        steps,
        title="Multiplying and dividing fractions",
    )


# ---------------------------------------------------------------- decimals


def _decimal(rng: random.Random, whole: tuple[int, int], places: int) -> Fraction:
    value = Fraction(rng.randint(whole[0] * 10**places, whole[1] * 10**places))
    value /= 10**places

    if (value * 10 ** (places - 1)).denominator == 1 and places > 0:
        value += Fraction(rng.randint(1, 9), 10**places)

    return value


def _column(a: Fraction, b: Fraction, op: str, result: Fraction, places: int) -> str:
    """A sum set out in columns, decimal points in line, indented so it shows
    on its own lines."""

    rows = [dec(a, places), dec(b, places), dec(result, places)]
    width = max(len(row) for row in rows) + 2
    lines = [
        rows[0].rjust(width),
        op + rows[1].rjust(width - 1),
        "-" * width,
        rows[2].rjust(width),
    ]
    return "\n".join("    " + line for line in lines)


def decimal_operations(rng: random.Random, level: float) -> Problem:
    if level < 0.3:
        a, b = _decimal(rng, (1, 20), 1), _decimal(rng, (1, 20), 1)
        op = "+"
    elif level < 0.5:
        a, b = _decimal(rng, (1, 50), 2), _decimal(rng, (1, 30), 1)
        op = rng.choice(["+", "-"])
    elif level < 0.75:
        a = Fraction(rng.randint(5, 40))
        b = _decimal(rng, (0, int(a) - 1), 2)
        op = "-"
    else:
        total = rng.randint(5, 12)
        uses = [_decimal(rng, (1, 2), 2), _decimal(rng, (1, 2), 1)]

        while sum(uses) >= total:
            uses = [_decimal(rng, (0, 2), 2), _decimal(rng, (0, 2), 1)]

        left = total - sum(uses)
        return Problem(
            f"A tailor has {total} m of cloth. She uses {dstr(uses[0])} m for a "
            f"dress and {dstr(uses[1])} m for a pair of trousers. How many metres of cloth "
            "are left?",
            dstr(left),
            [
                (
                    "First find how much cloth she used. Add the two lengths, "
                    "with the decimal points in line:\n"
                    + _column(uses[0], uses[1], "+", sum(uses), 2)
                ),
                (
                    "Then take that away from what she had. Write "
                    f"{total} as {total}.00 so both numbers have 2 decimal "
                    "places:\n" + _column(Fraction(total), sum(uses), "-", left, 2)
                ),
                f"So {dstr(left)} m of cloth is left.",
            ],
            shown=f"{dstr(left)} m",
            title="Decimals in a problem",
        )

    if op == "-" and b > a:
        a, b = b, a

    result = a + b if op == "+" else a - b
    places = max(len(dstr(a).partition(".")[2]), len(dstr(b).partition(".")[2]))
    return Problem(
        f"Work out {dstr(a)} {op} {dstr(b)}.",
        dstr(result),
        [
            (
                "Write the numbers one above the other with the decimal points "
                "exactly in line. Then "
                + (
                    "tenths are under tenths and hundredths under hundredths"
                    if places > 1
                    else "ones are under ones and tenths are under tenths"
                )
                + ". Fill empty places with zeros so both have "
                f"{places} decimal place{'s' if places > 1 else ''}:\n"
                + _column(a, b, op, result, places)
            ),
            (
                f"{'Add' if op == '+' else 'Take away'} column by column from the "
                "right, just as with whole numbers"
                + (
                    ", carrying when a column adds up to 10 or more"
                    if op == "+"
                    else ", borrowing when the top digit is too small"
                )
                + ". Put the point in the answer straight below the other points."
            ),
            f"So {dstr(a)} {op} {dstr(b)} = {dstr(result)}.",
        ],
        title="Adding and subtracting decimals",
    )


# ------------------------------------------------------- order of operations


def bodmas(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.2:
        a, b, c = r(2, 20), r(2, 9), r(2, 9)
        text, value = f"{a} + {b} × {c}", a + b * c
        steps = [
            both(
                "There is a + and a ×. In BODMAS, M (multiply) comes before A "
                "(add), so do the × first, even though it is on the right.",
                "× comes before +.",
            ),
            f"Multiply: {b} × {c} = {b * c}. Now we have {a} + {b * c}.",
            f"Then add: {a} + {b * c} = {a + b * c}.",
        ]
    elif level < 0.4:
        b, c = r(2, 9), r(2, 9)
        a = b * c + r(1, 30)
        d = r(2, 6)
        text, value = f"{a} - {b} × {c} + {d}", a - b * c + d
        steps = [
            both(
                "Multiplication comes before adding and taking away, so do the × first.",
                "× first.",
            ),
            f"Multiply: {b} × {c} = {b * c}. Now we have {a} - {b * c} + {d}.",
            both(
                "Only - and + are left. They are equal in rank, so work from "
                f"left to right: {a} - {b * c} = {a - b * c}.",
                f"Left to right: {a} - {b * c} = {a - b * c}.",
            ),
            f"Then {a - b * c} + {d} = {value}.",
        ]
    elif level < 0.6:
        a, b, c, d = r(2, 9), r(2, 15), r(1, 9), r(1, 20)
        text, value = f"{a} × ({b} + {c}) - {d}", a * (b + c) - d
        steps = [
            both(
                f"B in BODMAS is brackets. Always work out the brackets first: "
                f"{b} + {c} = {b + c}. Now we have {a} × {b + c} - {d}.",
                f"Brackets first: {b} + {c} = {b + c}. Now {a} × {b + c} - {d}.",
            ),
            both(
                f"Multiplication comes before taking away: {a} × {b + c} = "
                f"{a * (b + c)}. Now we have {a * (b + c)} - {d}.",
                f"Then ×: {a} × {b + c} = {a * (b + c)}.",
            ),
            f"Take away: {a * (b + c)} - {d} = {value}.",
        ]
    elif level < 0.8:
        b, q = r(2, 9), r(2, 12)
        a = b * q
        c, d = r(2, 9), r(2, 9)
        e = r(1, 9)
        text, value = f"{a} ÷ {b} + {c} × {d} - {e}", q + c * d - e
        steps = [
            simple(
                "There are no brackets or powers. Division and multiplication "
                "(D and M) come next, before adding and taking away."
            ),
            (
                f"Divide: {a} ÷ {b} = {q}. Multiply: {c} × {d} = {c * d}. Now we "
                f"have {q} + {c * d} - {e}."
            ),
            both(
                "Adding and taking away are equal in rank, so work from left to "
                f"right: {q} + {c * d} = {q + c * d}, then {q + c * d} - {e} = "
                f"{value}.",
                f"Left to right: {q} + {c * d} = {q + c * d}, then {q + c * d} - {e} = {value}.",
            ),
        ]
    else:
        b = r(2, 6)
        c = r(b + 1, 12)
        a = r(2, 5)
        inner = b - c
        d = r(2, 5)
        total = inner * a
        text = f"{a} × ({b} - {c}) + {d}²"
        value = total + d * d
        steps = [
            both(
                f"Brackets first: {b} - {c} = {inner}. (Taking a bigger number "
                "from a smaller one gives a negative answer.)",
                f"Brackets first: {b} - {c} = {inner}.",
            ),
            both(
                f"O in BODMAS includes powers. {d}² means {d} × {d} = {d * d}. "
                f"Now we have {a} × ({inner}) + {d * d}.",
                f"Power: {d}² = {d * d}.",
            ),
            both(
                f"Multiply next: {a} × ({inner}) = {total}. A positive times a "
                "negative is negative.",
                f"Multiply: {a} × ({inner}) = {total}.",
            ),
            f"Add last: {total} + {d * d} = {value}.",
        ]

    return Problem(
        f"Work out {text}.",
        value,
        steps,
        title="Using BODMAS",
    )


# ---------------------------------------------------------------- rounding


def _round_to(n: int, unit: int) -> int:
    return (n + unit // 2) // unit * unit


UNIT_NAMES = {10: "ten", 100: "hundred", 1000: "thousand", 10000: "ten thousand"}


def rounding(rng: random.Random, level: float) -> Problem:
    unit = [10, 100, 1000, 10000][min(3, int(level * 4))]
    stadium = level >= 0.85

    if stadium:
        unit = 1000

    low = unit * 10
    n = rng.randint(low, low * 100 - 1)

    if stadium:
        n = rng.randint(10_000, 99_999)
    elif level >= 0.6 and rng.random() < 0.5:
        # A number just below a carry, like 3,995.
        n = (n // (unit * 10) + 1) * unit * 10 - rng.randint(1, unit // 2)

    answer = _round_to(n, unit)
    kept = n // unit * unit
    digit = n // (unit // 10) % 10
    place = n // unit % 10
    name = UNIT_NAMES[unit]

    if digit >= 5 and place == 9:
        change = (
            f"So round up. The {name}s digit is 9, and 9 + 1 = 10: write 0 and "
            "carry 1 to the next place on the left."
        )
    elif digit >= 5:
        change = (
            f"5 or more means round up: the {name}s digit {place} becomes {place + 1}."
        )
    else:
        change = f"Less than 5 means round down: the {name}s digit stays {place}."

    steps = [
        f"Find the {name}s digit in {commas(n)}. It is {place}.",
        f"Look at the digit just to its right. It is {digit}.",
        change,
        f"Change every digit after the {name}s place to 0.",
        (
            f"Check: {commas(n)} is between {commas(kept)} and "
            f"{commas(kept + unit)}, and it is nearer to {commas(answer)}."
        ),
    ]

    if stadium:
        return Problem(
            f"A stadium recorded {commas(n)} fans at a match. A newspaper gives "
            f"the crowd to the nearest {UNIT_NAMES[unit]}. What number does it "
            "print?",
            answer,
            steps,
            title="Rounding in real life",
        )

    return Problem(
        f"Round {commas(n)} to the nearest {UNIT_NAMES[unit]}.",
        answer,
        steps,
        title="Rounding whole numbers",
    )


def _sig_unit(value: Fraction, figures: int) -> Fraction:
    exponent = math.floor(math.log10(abs(value)))

    # Guard against float error on exact powers of ten.
    while Fraction(10) ** exponent > abs(value):
        exponent -= 1

    while Fraction(10) ** (exponent + 1) <= abs(value):
        exponent += 1

    return Fraction(10) ** (exponent - figures + 1)


def _sig_round(value: Fraction, figures: int) -> Fraction:
    unit = _sig_unit(value, figures)
    return Fraction(math.floor(value / unit + Fraction(1, 2))) * unit


def _dp_steps(value: Fraction, places: int, digit: int, answer: str) -> list[str]:
    whole, _, after = dstr(value).partition(".")
    kept, rest = after[:places], after[places:]
    plural = "s" if places > 1 else ""
    return [
        both(
            "Decimal places are the digits after the point. Keep "
            f"{places} digit{plural} after the point: {whole}.{kept} | {rest}.",
            f"Keep {places} digit{plural} after the point: {whole}.{kept} | {rest}.",
        ),
        f"Look at the next digit, just after the line. It is {digit}.",
        (
            f"{digit} is 5 or more, so round up: add 1 to the last digit you kept."
            if digit >= 5
            else f"{digit} is less than 5, so leave the digits you kept as they are."
        ),
        f"Drop every digit after the line. So {dstr(value)} becomes {answer}.",
    ]


def _sf_steps(
    value: Fraction, figures: int, shown: str, rounded: Fraction
) -> list[str]:
    unit = _sig_unit(value, figures)
    kept = math.floor(value / unit)
    following = math.floor(value / unit * 10) % 10
    digits = ", ".join(str(kept))
    steps = [
        both(
            "Significant figures are counted from the first digit that is not "
            f"zero. In {shown}, that is the {str(kept)[0]}."
            + (
                " The zeros in front of it only show the size, so they do not count."
                if value < 1
                else ""
            ),
            f"Start counting at the first non-zero digit, the {str(kept)[0]}.",
        ),
        f"Count {figures} significant figures from there: {digits}.",
        (
            f"Look at the next digit. It is {following}. "
            + (
                "5 or more, so round up: add 1 to the last digit you kept."
                if following >= 5
                else "Less than 5, so the digits you kept stay as they are."
            )
        ),
    ]

    if value.denominator == 1:
        steps.append(
            "Change the places after them to zeros, so the number stays about "
            f"the same size: {commas(int(rounded))}."
        )
    else:
        steps.append(f"Drop the digits after them: {dstr(rounded)}.")

    return steps


def decimal_places_significant_figures(rng: random.Random, level: float) -> Problem:
    while True:
        if level < 0.5:
            places = 1 if level < 0.25 else 2
            value = Fraction(rng.randint(10_000, 999_999), 10_000)
            answer = dec(value, places)

            if answer.endswith("0") or len(dstr(value).partition(".")[2]) <= places:
                continue

            digit = int(value * 10 ** (places + 1)) % 10
            return Problem(
                f"Round {dstr(value)} to {places} decimal place"
                f"{'s' if places > 1 else ''}.",
                answer,
                _dp_steps(value, places, digit, answer),
                title="Rounding to decimal places",
            )

        figures = 2 if level < 0.75 else rng.choice([2, 3])

        if rng.random() < 0.5:
            value = Fraction(rng.randint(1_000, 999_999))
        else:
            value = Fraction(rng.randint(100, 9_999), 10 ** rng.randint(4, 6))

        rounded = _sig_round(value, figures)
        answer = dstr(rounded)

        last_kept = rounded / _sig_unit(value, figures)

        if value.denominator != 1 and last_kept % 10 == 0:
            continue

        if rounded == value:
            continue

        shown_value = commas(int(value)) if value.denominator == 1 else dstr(value)
        steps = _sf_steps(value, figures, shown_value, rounded)

        return Problem(
            f"Round {shown_value} to {figures} significant figures.",
            answer,
            steps,
            title="Significant figures",
        )


def _one_sf(n: int) -> int:
    return int(_sig_round(Fraction(n), 1))


def estimation(rng: random.Random, level: float) -> Problem:
    while True:
        a = rng.randint(11, 99) if level < 0.4 else rng.randint(101, 9_999)
        b = rng.randint(11, 99)
        ra, rb = _one_sf(a), _one_sf(b)

        if ra == a or rb == b:
            continue

        if level < 0.6:
            answer = ra * rb
            return Problem(
                f"Using 1 significant figure for each number, estimate "
                f"{commas(a)} × {b}.",
                answer,
                [
                    simple(
                        "To estimate, make each number simpler first. Round each "
                        "one to 1 significant figure, so it has only one digit "
                        "that is not zero."
                    ),
                    both(
                        f"{commas(a)} ≈ {commas(ra)} and {b} ≈ {rb}. (≈ means "
                        "'is about'.)",
                        f"{commas(a)} ≈ {commas(ra)} and {b} ≈ {rb}.",
                    ),
                    both(
                        f"Now multiply the simple numbers: {commas(ra)} × {rb} = "
                        f"{commas(answer)}. Tip: multiply the first digits, then "
                        "add on the zeros.",
                        f"{commas(ra)} × {rb} = {commas(answer)}.",
                    ),
                    both(
                        f"The exact answer is {commas(a * b)}, which is close to "
                        f"{commas(answer)}. The estimate tells us roughly how big "
                        "the answer should be.",
                        f"(Exact: {commas(a * b)}, close to the estimate.)",
                    ),
                ],
                title="Estimating a product",
            )

        if level < 0.8:
            if ra % rb or rb == 100 or ra // rb < 3:
                continue

            answer = ra // rb
            return Problem(
                f"Using 1 significant figure for each number, estimate "
                f"{commas(a)} ÷ {b}.",
                answer,
                [
                    simple(
                        "Round each number to 1 significant figure, so it has "
                        "only one digit that is not zero."
                    ),
                    f"{commas(a)} ≈ {commas(ra)} and {b} ≈ {rb}.",
                    (
                        f"Now divide the simple numbers: {commas(ra)} ÷ {rb} = "
                        f"{commas(answer)}. Check: {commas(answer)} × {rb} = "
                        f"{commas(ra)}."
                    ),
                ],
                title="Estimating a quotient",
            )

        price = rng.randint(1_100, 9_800) * 10
        rp = _one_sf(price)

        if rp == price:
            continue

        answer = rp * rb
        return Problem(
            f"A trader buys {b} cartons at ₦{commas(price)} each. Rounding each "
            "number to 1 significant figure, roughly how much does she spend, in "
            "naira?",
            answer,
            [
                simple(
                    "The total cost is the number of cartons times the price of "
                    "one carton. We only need a rough answer, so round first."
                ),
                (
                    f"Round each number to 1 significant figure: ₦{commas(price)} "
                    f"≈ ₦{commas(rp)} and {b} ≈ {rb}."
                ),
                f"Multiply: {rb} × ₦{commas(rp)} = ₦{commas(answer)}.",
            ],
            shown=f"About ₦{commas(answer)}",
            title="Estimating a cost",
        )


# Facts for estimating measurements: (prompt, answer, distractors), easiest
# first. Each set of options differs by a factor of ten or more.
MEASURE_FACTS = [
    ("the length of a new pencil", "15 cm", ["15 mm", "15 m", "150 m"]),
    ("the mass of a bag of cement", "50 kg", ["50 g", "5 kg", "500 kg"]),
    ("the height of an adult man", "1.7 m", ["17 cm", "17 m", "170 m"]),
    ("the mass of a hen's egg", "60 g", ["6 g", "6 kg", "60 kg"]),
    ("how much a teaspoon holds", "5 ml", ["5 litres", "50 litres", "500 ml"]),
    ("the length of a football pitch", "100 m", ["10 m", "1 km", "10 km"]),
    ("the mass of a grown man", "70 kg", ["7 kg", "700 kg", "7 tonnes"]),
    (
        "how much a small bottle of water holds",
        "50 cl",
        ["5 ml", "50 litres", "5 litres"],
    ),
    ("the height of a two-storey house", "7 m", ["70 cm", "70 m", "700 m"]),
    ("the thickness of an exercise book", "5 mm", ["5 cm", "50 cm", "5 m"]),
    ("the mass of a loaded lorry", "20 tonnes", ["20 kg", "200 kg", "2 kg"]),
    (
        "the distance by road from Lagos to Abuja",
        "750 km",
        ["75 km", "7,500 km", "75 m"],
    ),
]

UNIT_FACTS = [
    (
        "the distance between two towns",
        "kilometres",
        ["millimetres", "centimetres", "grams"],
    ),
    ("the mass of a pencil", "grams", ["tonnes", "kilograms", "litres"]),
    ("the length of a classroom", "metres", ["kilometres", "millimetres", "litres"]),
    ("a dose of cough medicine", "millilitres", ["litres", "kilograms", "metres"]),
    (
        "the mass of a trailer of goods",
        "tonnes",
        ["grams", "milligrams", "millilitres"],
    ),
    ("the thickness of a coin", "millimetres", ["metres", "kilometres", "grams"]),
]


def estimating_measurements(rng: random.Random, level: float) -> Problem:
    kind = rng.random()

    if kind < 0.4:
        position = min(len(MEASURE_FACTS) - 1, int(level * len(MEASURE_FACTS)))
        thing, answer, wrong = MEASURE_FACTS[
            rng.randint(max(0, position - 2), position)
        ]
        return Problem(
            f"Which is the best estimate of {thing}?",
            answer,
            [
                simple(
                    "Compare with things whose size you know: a school ruler is "
                    "30 cm long, a classroom door is about 2 m high, a bag of "
                    "sugar is 1 kg, a bucket holds about 10 litres."
                ),
                (
                    "Think about each choice. The wrong ones are about ten times "
                    "too big or too small."
                ),
                f"Only {answer} is a sensible size for {thing}.",
            ],
            distractors=wrong,
            title="Choosing a sensible estimate",
        )

    if kind < 0.55:
        thing, answer, wrong = rng.choice(UNIT_FACTS)
        return Problem(
            f"Which unit is most sensible for measuring {thing}?",
            answer,
            [
                simple(
                    "Small things need small units, and big things need big "
                    "units. A good unit gives a number that is not tiny and not "
                    "huge."
                ),
                f"For {thing}, the sensible unit is {answer}.",
            ],
            distractors=wrong,
            title="Choosing a unit",
        )

    templates = [
        (
            (
                "A pupil's pace is about {a} cm. About how many paces does it take "
                "to walk along a corridor {b} m long?"
            ),
            "paces",
        ),
        (
            (
                "A bucket holds about {a} litres. About how many buckets of water fill "
                "a {b}-litre drum?"
            ),
            "buckets",
        ),
        (
            (
                "Walking 1 km takes about {a} minutes. Roughly how many minutes does a "
                "{b} km walk take?"
            ),
            "minutes",
        ),
    ]
    choice = rng.randrange(3)
    template, unit = templates[choice]

    if choice == 0:
        a = rng.choice([50, 60, 75])
        b = 3 * rng.randint(2, 4 + int(10 * level))
        answer = b * 100 // a
        steps = [
            (
                "The pace is in centimetres but the corridor is in metres. Change "
                f"to the same unit first: 1 m = 100 cm, so {b} m = {b * 100} cm."
            ),
            (
                f"Each pace covers about {a} cm. How many {a}s fit into "
                f"{b * 100}? {b * 100} ÷ {a} = {answer}."
            ),
        ]
    elif choice == 1:
        a = rng.choice([5, 10, 15, 20])
        answer = rng.randint(3, 10 + int(30 * level))
        b = a * answer
        steps = [
            f"Each bucket adds about {a} litres to the drum.",
            (
                f"How many lots of {a} litres make {b} litres? Divide: {b} ÷ {a} = "
                f"{answer}."
            ),
        ]
    else:
        a = rng.choice([12, 15, 20])
        b = rng.randint(2, 4 + int(8 * level))
        answer = a * b
        steps = [
            f"Each kilometre takes about {a} minutes.",
            (
                f"{b} km is {b} lots of {a} minutes. Multiply: {b} × {a} = "
                f"{answer} minutes."
            ),
        ]

    return Problem(
        template.format(a=a, b=b),
        answer,
        steps,
        shown=f"About {answer} {unit}",
        title="Estimating with a known measure",
    )


# ---------------------------------------------------------------- base two


def _bin(n: int) -> str:
    return format(n, "b")


PLACE_COLUMNS = ["1s", "2s", "4s", "8s", "16s", "32s", "64s", "128s", "256s", "512s"]


def _column_name(column: int) -> str:
    return (
        PLACE_COLUMNS[column] if column < len(PLACE_COLUMNS) else f"column {column + 1}"
    )


def _binary_layout(top: int, bottom: int, op: str, result: int) -> str:
    """The sum set out in columns, as a figure (indented lines)."""

    rows = [_bin(top), _bin(bottom), _bin(result)]
    width = max(len(row) for row in rows) + 2
    lines = [
        rows[0].rjust(width),
        op + rows[1].rjust(width - 1),
        "-" * width,
        rows[2].rjust(width),
    ]
    return "\n".join("    " + line for line in lines)


def _binary_sub_steps(a: int, b: int) -> list[str]:
    steps = []
    borrow = 0

    for column in range(len(_bin(a))):
        da, db = (a >> column) & 1, (b >> column) & 1
        name = _column_name(column)
        top = da - borrow
        lent = (
            f"The top digit was {da}, but it lent 1 to the column on its right, "
            f"so it is now {top}. "
            if borrow
            else ""
        )

        if borrow and da == 0:
            steps.append(
                f"{name} column: the top digit is 0, but this column lent 1 to "
                "its right. To do that it borrowed from the column on its left "
                "too: 0 + 2 = 2, and after lending 1 it has 1 left. "
                f"1 - {db} = {1 - db}. Write {1 - db}."
            )
            borrow = 1
        elif top < db:
            steps.append(
                f"{name} column: {lent}{top} - {db} cannot be done, so borrow 1 "
                f"from the next column on the left. In this column it is worth 2: "
                f"{top} + 2 = {top + 2}, and {top + 2} - {db} = {top + 2 - db}. "
                f"Write {top + 2 - db}."
            )
            borrow = 1
        else:
            steps.append(
                f"{name} column: {lent}{top} - {db} = {top - db}. Write {top - db}."
            )
            borrow = 0

    if len(_bin(a - b)) < len(_bin(a)):
        steps.append(f"Drop any 0s at the front of the answer: {_bin(a - b)}.")

    return steps


def _binary_add_steps(a: int, b: int) -> list[str]:
    steps = []
    carry = 0
    column = 0
    total = a + b

    while (a >> column) or (b >> column) or carry:
        da, db = (a >> column) & 1, (b >> column) & 1
        s = da + db + carry
        parts = f"{da} + {db}" + (f" + {carry} (carried)" if carry else "")
        written, carry = s % 2, s // 2
        name = _column_name(column)
        steps.append(
            f"{name} column: {parts} = {s} = {_bin(s)}₂, write {written}"
            + (", carry 1." if carry else ".")
        )
        column += 1

    steps.append(
        f"Check in base ten: {a} + {b} = {total}, and {total} = {_bin(total)}₂."
    )
    return steps


def base_two_add_subtract(rng: random.Random, level: float) -> Problem:
    bits = 2 + round(4 * level)
    a = rng.randint(2 ** (bits - 1), 2**bits - 1)
    b = rng.randint(1, 2**bits - 1)

    if level < 0.5:
        return Problem(
            f"Work out {_bin(a)} + {_bin(b)} in base two. Type the digits only.",
            _bin(a + b),
            [
                (
                    "Set the numbers out in columns, lined up on the right:\n"
                    + _binary_layout(a, b, "+", a + b)
                ),
                both(
                    "Add column by column from the right. Remember: in base "
                    "two there is no digit 2. 1 + 1 = 2, which is written 10₂ "
                    "(write 0, carry 1). 1 + 1 + 1 = 3, which is 11₂ (write 1, "
                    "carry 1).",
                    "Add from the right: 1 + 1 = 10₂ (write 0, carry 1); 1 + 1 + 1 = 11₂ (write 1, carry 1).",
                ),
            ]
            + _binary_add_steps(a, b),
            title="Adding in base two",
        )

    if b > a:
        a, b = b, a

    if a == b:
        a += 1

    if level >= 0.85 and rng.random() < 0.5:
        c = rng.randint(1, a + b - 1)
        result = a + b - c
        return Problem(
            f"Work out {_bin(a)} + {_bin(b)} - {_bin(c)} in base two. "
            "Type the digits only.",
            _bin(result),
            [
                (
                    "Work from left to right: add first, then take away. Add "
                    "the first two numbers in columns:\n"
                    + _binary_layout(a, b, "+", a + b)
                ),
                (
                    f"Now take away {_bin(c)} from {_bin(a + b)}, borrowing when "
                    "a top digit is too small:\n"
                    + _binary_layout(a + b, c, "-", result)
                ),
                (
                    f"Check in base ten: {_bin(a)}₂ = {a}, {_bin(b)}₂ = {b} and "
                    f"{_bin(c)}₂ = {c}. {a} + {b} - {c} = {result}, and "
                    f"{_bin(result)}₂ = {result}. ✓"
                ),
            ],
            title="Adding and subtracting in base two",
        )

    return Problem(
        f"Work out {_bin(a)} - {_bin(b)} in base two. Type the digits only.",
        _bin(a - b),
        [
            (
                "Set the numbers out in columns, lined up on the right:\n"
                + _binary_layout(a, b, "-", a - b)
            ),
            both(
                "Take away column by column from the right. When the top digit "
                "is too small, borrow 1 from the next column on the left. In "
                "base two, a borrowed 1 is worth 2 (not 10).",
                "Take away from the right. A borrowed 1 is worth 2 in base two.",
            ),
            *_binary_sub_steps(a, b),
            (
                f"Check in base ten: {_bin(a)}₂ = {a} and {_bin(b)}₂ = {b}. "
                f"{a} - {b} = {a - b}, and {_bin(a - b)}₂ = {a - b}. ✓"
            ),
        ],
        title="Subtracting in base two",
    )


def _multiply_rows(a: int, b: int) -> str:
    parts = []

    for position, bit in enumerate(reversed(_bin(b))):
        name = _column_name(position)

        if bit == "1":
            row = _bin(a) + "0" * position
            parts.append(f"the {name} digit is 1, so the row is {row}")
        else:
            parts.append(f"the {name} digit is 0, so there is no row")

    text = "; ".join(parts)
    return text[0].upper() + text[1:] + "."


def _rows_layout(rows: list[str], result: int) -> str:
    width = max(len(row) for row in [*rows, _bin(result)]) + 2
    lines = [row.rjust(width) for row in rows[:-1]]
    lines.append("+" + rows[-1].rjust(width - 1))
    lines += ["-" * width, _bin(result).rjust(width)]
    return "\n".join("    " + line for line in lines)


def base_two_multiply(rng: random.Random, level: float) -> Problem:
    if level < 0.2:
        a = rng.randint(3, 31)
        shift = rng.randint(1, 3)
        b = 2**shift
        return Problem(
            f"Work out {_bin(a)} × {_bin(b)} in base two. Type the digits only.",
            _bin(a * b),
            [
                simple(
                    "In base ten, × 10 puts one 0 on the end, and × 100 puts "
                    "two. Base two works the same way with 10₂, 100₂ and 1000₂."
                ),
                (
                    f"{_bin(b)} has {shift} zero{'s' if shift > 1 else ''}, so "
                    f"write {shift} zero{'s' if shift > 1 else ''} on the end of "
                    f"{_bin(a)}: {_bin(a * b)}."
                ),
                (
                    f"Check in base ten: {_bin(a)}₂ = {a} and {_bin(b)}₂ = {b}. "
                    f"{a} × {b} = {a * b}, and {_bin(a * b)}₂ = {a * b}. ✓"
                ),
            ],
            title="Multiplying by 10₂, 100₂ and 1000₂",
        )

    a = rng.randint(2 ** (1 + round(3 * level)), 2 ** (3 + round(3 * level)) - 1)
    b = rng.randint(3, 2 ** (2 + round(2 * level)) - 1)

    while b & (b - 1) == 0:
        b = rng.randint(3, 2 ** (2 + round(2 * level)) - 1)
    rows = []

    for position, bit in enumerate(reversed(_bin(b))):
        if bit == "1":
            rows.append(_bin(a) + "0" * position)

    return Problem(
        f"Work out {_bin(a)} × {_bin(b)} in base two. Type the digits only.",
        _bin(a * b),
        [
            (
                "Use long multiplication. Take the digits of "
                f"{_bin(b)} one at a time, from the right."
            ),
            (
                f"A digit 1 copies {_bin(a)}. A digit 0 gives nothing. Each new "
                "row moves one more place to the left, so add a 0 on the end "
                "for each place it moves."
            ),
            _multiply_rows(a, b),
            (
                "Add the rows in base two, carrying as usual:\n"
                + _rows_layout(rows, a * b)
            ),
            (
                f"Check in base ten: {_bin(a)}₂ = {a} and {_bin(b)}₂ = {b}. "
                f"{a} × {b} = {a * b}, and {_bin(a * b)}₂ = {a * b}. ✓"
            ),
        ],
        title="Multiplying in base two",
    )


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


GENERATORS = {
    "jss1_add_subtract_fractions": _wrap(add_subtract_fractions, "Fractions"),
    "jss1_multiply_divide_fractions": _wrap(multiply_divide_fractions, "Fractions"),
    "jss1_decimal_operations": _wrap(decimal_operations, "Decimals"),
    "jss1_bodmas": _wrap(bodmas, "Using BODMAS"),
    "jss1_rounding": _wrap(rounding, "Rounding"),
    "jss1_decimal_places_significant_figures": _wrap(
        decimal_places_significant_figures, "Rounding"
    ),
    "jss1_estimation": _wrap(estimation, "Estimating"),
    "jss1_estimating_measurements": _wrap(estimating_measurements, "Estimating"),
    "jss1_base_two_add_subtract": _wrap(base_two_add_subtract, "Base two"),
    "jss1_base_two_multiply": _wrap(base_two_multiply, "Base two"),
}
