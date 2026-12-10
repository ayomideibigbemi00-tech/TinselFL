"""Generated examples and questions: JSS3 number bases, proportion, variation,
rational numbers and compound interest."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, both, build, commas, dstr, frac, simple

BASE_NAMES = {
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
}


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def to_base(value: int, base: int) -> str:
    if value == 0:
        return "0"

    digits = []

    while value:
        value, digit = divmod(value, base)
        digits.append(str(digit))

    return "".join(reversed(digits))


def _expand(digits: str, base: int) -> str:
    """'1202' in base 3 -> '1 × 27 + 2 × 9 + 0 × 3 + 2 × 1'."""

    size = len(digits)
    return " + ".join(f"{d} × {base ** (size - 1 - i)}" for i, d in enumerate(digits))


def _divisions(value: int, base: int) -> str:
    """Repeated division, as written in class: '47 ÷ 6 = 7 r 5; 7 ÷ 6 = 1 r 1;
    1 ÷ 6 = 0 r 1'."""

    parts = []

    while value:
        quotient, remainder = divmod(value, base)
        parts.append(f"{value} ÷ {base} = {quotient} r {remainder}")
        value = quotient

    return "; ".join(parts)


# ------------------------------------------------------------ number bases


def other_bases(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    base = r(3, 9)
    name = BASE_NAMES[base]

    if kind == 0:
        value = r(base + 1, base * base * 2)
        digits = to_base(value, base)
        return Problem(
            f"Change {digits} (base {name}) to base ten.",
            value,
            [
                simple(
                    f"In base {name}, each place is worth {base} times the place on "
                    f"its right. From the right the place values are "
                    + ", ".join(str(base**i) for i in range(len(digits)))
                    + "."
                ),
                both(
                    f"Multiply each digit by its place value and add: {digits} (base "
                    f"{name}) = {_expand(digits, base)}.",
                    f"{digits} (base {name}) = {_expand(digits, base)}.",
                ),
                f"= {value}.",
            ],
            title="To base ten",
        )

    if kind == 1:
        value = r(base * 2, base**3 - 1)
        digits = to_base(value, base)
        return Problem(
            f"Change {value} (base ten) to base {name}. Type the digits only.",
            digits,
            [
                both(
                    f"Divide by {base} again and again, writing down each remainder "
                    f"(r), until the answer is 0: {_divisions(value, base)}.",
                    f"Divide by {base} again and again: {_divisions(value, base)}.",
                ),
                f"Read the remainders from the last to the first: {digits}.",
                simple(f"Check: {_expand(digits, base)} = {value}. ✓"),
            ],
            title="From base ten",
        )

    if kind == 2:
        size = r(3, 4)
        digits = [str(r(1 if i == 0 else 0, base - 1)) for i in range(size)]
        valid = rng.random() < 0.5

        if not valid:
            digits[r(0, size - 1)] = str(r(base, 9))

        number = "".join(digits)
        largest = max(int(d) for d in number)
        return Problem(
            f"True or false: {number} could be a number written in base {name}.",
            None,
            [
                both(
                    f"A base has as many digits as its number, starting at 0. So base "
                    f"{name} uses only the digits 0 to {base - 1}. A digit of {base} or "
                    "more is not allowed.",
                    f"Base {name} uses only the digits 0 to {base - 1}.",
                ),
                f"The largest digit in {number} is {largest}, so it "
                + (f"can be a base {name} number." if valid else "cannot."),
            ],
            truth=valid,
            title="Which digits are allowed?",
        )

    if kind == 3:
        first, second = rng.sample([2, 3, 4, 5, 6, 7, 8, 9], 2)
        value = r(first * 3, 80)
        digits = to_base(value, first)
        answer = to_base(value, second)
        return Problem(
            f"Change {digits} (base {BASE_NAMES[first]}) to base "
            f"{BASE_NAMES[second]}. Type the digits only.",
            answer,
            [
                both(
                    "There is no direct way, so go through base ten: first change to "
                    "base ten, then change from base ten to the new base.",
                    "Go through base ten.",
                ),
                f"{digits} (base {BASE_NAMES[first]}) = {_expand(digits, first)} = {value}.",
                f"Now {_divisions(value, second)}.",
                f"Reading the remainders upwards: {answer} (base {BASE_NAMES[second]}).",
            ],
            title="Between two other bases",
        )

    tens, units = r(1, min(4, base - 1)), r(0, base - 1)
    value = tens * base + units
    return Problem(
        f"The number {tens}{units} in an unknown base b equals {value} in base ten. "
        "What is b?",
        base,
        [
            both(
                f"In base b, the left digit is in the b's place and the right digit is "
                f"in the units place. So {tens}{units} (base b) = {tens} × b + {units}.",
                f"{tens}{units} (base b) = {tens} × b + {units}.",
            ),
            both(
                f"Make an equation: {tens}b + {units} = {value}. Take {units} from both "
                f"sides: {tens}b = {value - units}. Divide by {tens}: b = {base}.",
                f"{tens}b + {units} = {value}, so {tens}b = {value - units} and b = {base}.",
            ),
            simple(f"Check: {tens} × {base} + {units} = {value}. ✓"),
        ],
        title="Finding the base",
    )


def arithmetic_other_bases(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    base = r(3, 9) if kind != 4 else r(4, 8)
    name = BASE_NAMES[base]

    if kind in (0, 1):
        a = r(base, base * base - 1)
        b = r(base, base * base - 1)

        while (a % base) + (b % base) < base and kind == 1:
            a, b = r(base, base * base - 1), r(base, base * base - 1)

        x, y, z = to_base(a, base), to_base(b, base), to_base(a + b, base)
        return Problem(
            f"Work out {x} + {y} in base {name}. Type the digits only.",
            z,
            [
                both(
                    f"One safe way: change both numbers to base ten. {x} (base {name}) "
                    f"= {_expand(x, base)} = {a}, and {y} (base {name}) = "
                    f"{_expand(y, base)} = {b}.",
                    f"In base ten: {x} (base {name}) = {a} and {y} (base {name}) = {b}.",
                ),
                both(
                    f"Add in base ten: {a} + {b} = {a + b}. Change back to base {name}: "
                    f"{_divisions(a + b, base)}. Reading the remainders upwards gives "
                    f"{z}.",
                    f"{a} + {b} = {a + b}, which is {z} in base {name}.",
                ),
                f"(Adding column by column, carry 1 each time a column reaches {base}.)",
            ],
            title="Adding in another base",
        )

    if kind == 2:
        a = r(base * base, base**3 - 1)
        b = r(base, a - base)
        x, y, z = to_base(a, base), to_base(b, base), to_base(a - b, base)
        return Problem(
            f"Work out {x} - {y} in base {name}. Type the digits only.",
            z,
            [
                both(
                    f"Change both numbers to base ten. {x} (base {name}) = "
                    f"{_expand(x, base)} = {a}, and {y} (base {name}) = "
                    f"{_expand(y, base)} = {b}.",
                    f"In base ten: {x} (base {name}) = {a} and {y} (base {name}) = {b}.",
                ),
                both(
                    f"Subtract in base ten: {a} - {b} = {a - b}. Change back to base "
                    f"{name}: {_divisions(a - b, base)}. Reading the remainders upwards "
                    f"gives {z}.",
                    f"{a} - {b} = {a - b}, which is {z} in base {name}.",
                ),
                f"(When you borrow, you borrow {base}, not 10.)",
            ],
            title="Subtracting in another base",
        )

    if kind == 3:
        a = r(base + 1, base * base - 1)
        b = r(2, base - 1)
        x, y, z = to_base(a, base), to_base(b, base), to_base(a * b, base)
        return Problem(
            f"Work out {x} × {y} in base {name}. Type the digits only.",
            z,
            [
                both(
                    f"Change both numbers to base ten. {x} (base {name}) = "
                    f"{_expand(x, base)} = {a}, and {y} (base {name}) = {b}.",
                    f"In base ten: {x} (base {name}) = {a} and {y} (base {name}) = {b}.",
                ),
                both(
                    f"Multiply in base ten: {a} × {b} = {a * b}. Change back to base "
                    f"{name}: {_divisions(a * b, base)}. Reading the remainders upwards "
                    f"gives {z}.",
                    f"{a} × {b} = {a * b}, which is {z} in base {name}.",
                ),
            ],
            title="Multiplying in another base",
        )

    a = r(base + 1, base * base - 1)
    b = r(base + 1, base * base - 1)
    x, y, z = to_base(a, base), to_base(b, base), to_base(a * b, base)
    return Problem(
        f"Work out {x} × {y} in base {name}. Type the digits only.",
        z,
        [
            both(
                f"Change both numbers to base ten. {x} (base {name}) = "
                f"{_expand(x, base)} = {a}, and {y} (base {name}) = {_expand(y, base)} "
                f"= {b}.",
                f"In base ten: {x} (base {name}) = {a} and {y} (base {name}) = {b}.",
            ),
            f"{a} × {b} = {commas(a * b)}.",
            both(
                f"Change back to base {name} by dividing by {base} again and again: "
                f"{_divisions(a * b, base)}. Reading the remainders upwards, the "
                f"answer is {z}.",
                f"Change back: {_divisions(a * b, base)}, so the answer is {z}.",
            ),
        ],
        title="Multiplying two-digit numbers",
    )


def binary_division(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    divisor = r(2, 3 + int(level * 12))
    quotient = r(2, 4 + int(level * 28))
    dividend = divisor * quotient
    a, b, q = to_base(dividend, 2), to_base(divisor, 2), to_base(quotient, 2)
    steps = [
        both(
            f"Change both numbers to base ten (place values 1, 2, 4, 8, 16, ... from "
            f"the right): {a} = {dividend} and {b} = {divisor}.",
            f"In base ten: {a} = {dividend} and {b} = {divisor}.",
        ),
        f"{dividend} ÷ {divisor} = {quotient}.",
        both(
            f"Change {quotient} back to base two: {_divisions(quotient, 2)}. Reading "
            f"the remainders upwards gives {q}.",
            f"{quotient} in base two is {q}.",
        ),
    ]

    if divisor & (divisor - 1) == 0:
        steps.append(
            f"(Dividing by {b} just removes {len(b) - 1} zero"
            f"{'s' if len(b) > 2 else ''} from the end.)"
        )

    return Problem(
        f"Work out {a} ÷ {b} in base two. Type the digits only.",
        q,
        steps,
        title="Dividing in base two",
    )


WORDS = [
    "BAG", "CAB", "DEN", "FIG", "HEN", "JAM", "KEG", "LID", "MAP", "NET", "OWL",
    "PEN", "RUN", "SUN", "TAP", "VAN", "WEB", "YAM", "ZIP", "BOOK", "FARM", "GOAL",
    "HILL", "KITE", "LAMP", "MILK", "NOTE", "RICE", "SALT", "TREE", "WIND",
]  # fmt: skip


def _code(letter: str) -> str:
    return format(ord(letter) - 64, "05b")


def binary_codes(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    rule = "With the 5-bit code A = 00001, B = 00010, ..., Z = 11010 (A = 1 to Z = 26)"

    if kind == 0:
        letter = chr(64 + r(1, 26))
        return Problem(
            f"{rule}, what is the code for {letter}? Type the 5 digits only.",
            _code(letter),
            [
                simple(
                    "Each letter's code is its place in the alphabet, written in base "
                    "two with exactly 5 bits. The 5 place values are 16, 8, 4, 2, 1."
                ),
                f"{letter} is letter number {ord(letter) - 64} of the alphabet.",
                (
                    f"{ord(letter) - 64} in base two is {bin(ord(letter) - 64)[2:]}; "
                    f"pad it to 5 bits: {_code(letter)}."
                ),
            ],
            title="Coding a letter",
        )

    if kind == 1:
        letter = chr(64 + r(1, 26))
        return Problem(
            f"{rule}, which letter has the code {_code(letter)}?",
            letter,
            [
                both(
                    f"The 5 place values are 16, 8, 4, 2, 1. Add the place values "
                    f"where there is a 1: {_code(letter)} = "
                    + " + ".join(
                        str(16 >> i)
                        for i, bit in enumerate(_code(letter))
                        if bit == "1"
                    )
                    + f" = {ord(letter) - 64}.",
                    f"{_code(letter)} in base ten is {ord(letter) - 64}.",
                ),
                f"Letter number {ord(letter) - 64} is {letter}.",
            ],
            title="Decoding a letter",
        )

    if kind == 2:
        bits = r(2, 12)
        return Problem(
            f"How many different codes can be made with {bits} bits?",
            2**bits,
            [
                "Each bit can be 0 or 1, so each extra bit doubles the number of codes.",
                simple(
                    f"So {bits} bits give 2 × 2 × ... × 2 ({bits} twos) = 2^{bits} codes."
                ),
                f"2^{bits} = {commas(2**bits)}.",
            ],
            title="How many codes?",
        )

    if kind == 3:
        items = r(5, 1000)

        while items & (items - 1) == 0:
            items = r(5, 1000)

        bits = math.ceil(math.log2(items))
        return Problem(
            f"A school wants a different binary code for each of its {items} pupils. "
            "What is the smallest number of bits each code needs?",
            bits,
            [
                simple(
                    f"With n bits there are 2^n codes. We need at least {items} codes. "
                    "Find the smallest power of 2 that is that big."
                ),
                (
                    f"{bits - 1} bits give 2^{bits - 1} = {2 ** (bits - 1)} codes, which is "
                    "not enough."
                ),
                f"{bits} bits give 2^{bits} = {commas(2**bits)} codes, which is enough.",
            ],
            title="Bits needed",
        )

    word = rng.choice(WORDS)
    codes = " ".join(_code(letter) for letter in word)
    return Problem(
        f"{rule}, decode the word {codes}. Type the word in capital letters.",
        word,
        [
            both(
                "Change each 5-bit group to base ten, using the place values 16, 8, "
                "4, 2, 1: " + ", ".join(str(ord(letter) - 64) for letter in word) + ".",
                "Change each 5-bit group to base ten: "
                + ", ".join(str(ord(letter) - 64) for letter in word)
                + ".",
            ),
            simple(
                "Now find each letter by its place in the alphabet (A = 1, B = 2, "
                "...): "
                + ", ".join(f"{ord(letter) - 64} = {letter}" for letter in word)
                + "."
            ),
            f"Those letters spell {word}.",
        ],
        title="Decoding a word",
    )


# ---------------------------------------------- word problems and proportion


def word_problems_expressions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a, b, c = r(3, 12), r(3, 12), r(2, 20)
        answer = a * b - c
        expression = f"{a} × {b} - {c}"
        wrong = [f"{c} - {a} × {b}", f"{a} × ({b} - {c})", f"({a} - {c}) × {b}"]
        return Problem(
            f"Which expression means 'subtract {c} from the product of {a} and {b}'?",
            expression,
            [
                both(
                    f"'Product' means multiply, so 'the product of {a} and {b}' is "
                    f"{a} × {b}.",
                    f"'The product of {a} and {b}' is {a} × {b}.",
                ),
                both(
                    f"'Subtract {c} from' something means that something - {c}. So we "
                    f"get {expression} = {a * b} - {c} = {answer}.",
                    f"Subtracting {c} from it gives {expression} = {answer}.",
                ),
            ],
            distractors=wrong,
            title="Words to an expression",
        )

    if kind == 1:
        d = rng.choice([3, 4, 5, 6, 8])
        n = r(1, d - 1)

        while math.gcd(n, d) != 1:
            n = r(1, d - 1)

        total = d * r(3, 15)
        a = r(5, total - 5)
        part = Fraction(n, d) * total
        return Problem(
            f"Find {frac(Fraction(n, d))} of the sum of {a} and {total - a}.",
            int(part),
            [
                both(
                    f"'Sum' means add. Work it out first: {a} + {total - a} = {total}.",
                    f"The sum is {a} + {total - a} = {total}.",
                ),
                both(
                    f"'Of' means multiply. To find {frac(Fraction(n, d))} of {total}, "
                    f"divide by {d} and multiply by {n}: {total} ÷ {d} = {total // d}, "
                    f"and {total // d} × {n} = {int(part)}.",
                    f"{frac(Fraction(n, d))} of {total} = {total} ÷ {d} × {n} = {int(part)}.",
                ),
            ],
            title="A fraction of a sum",
        )

    if kind == 2:
        p, q = r(2, 6), r(2, 6)
        answer = r(2, 12)
        big = r(30, 150)
        small = big - answer * (p + q)

        while small <= 0:
            big = r(60, 200)
            small = big - answer * (p + q)

        return Problem(
            f"Divide the difference between {big} and {small} by the sum of {p} and {q}.",
            answer,
            [
                simple(
                    f"As one expression: ({big} - {small}) ÷ ({p} + {q}). The brackets "
                    "are worked out first."
                ),
                f"Difference: {big} - {small} = {big - small}.",
                f"Sum: {p} + {q} = {p + q}.",
                f"{big - small} ÷ {p + q} = {answer}.",
            ],
            title="Difference divided by a sum",
        )

    if kind == 3:
        a, pa = r(2, 6), r(1, 8) * 50
        b, pb = r(2, 5), r(4, 20) * 100
        cost = a * pa + b * pb
        paid = (cost // 1000 + 1) * 1000 + rng.choice([0, 1000])
        name = rng.choice(["Ada", "Musa", "Chidi", "Funke", "Ngozi"])
        return Problem(
            f"{name} buys {a} pens at ₦{pa} each and {b} books at ₦{commas(pb)} each, "
            f"and pays with ₦{commas(paid)}. How much change is given, in naira?",
            paid - cost,
            [
                both(
                    f"Find the total cost. Pens: {a} × {pa} = {commas(a * pa)}. Books: "
                    f"{b} × {commas(pb)} = {commas(b * pb)}. Total: {commas(a * pa)} + "
                    f"{commas(b * pb)} = {commas(cost)}.",
                    f"Cost = {a} × {pa} + {b} × {commas(pb)} = {commas(a * pa)} + {commas(b * pb)} = {commas(cost)}.",
                ),
                both(
                    f"Change is what is left of the money paid: {commas(paid)} - "
                    f"{commas(cost)} = {commas(paid - cost)}.",
                    f"Change = {commas(paid)} - {commas(cost)} = {commas(paid - cost)}.",
                ),
            ],
            shown=f"₦{commas(paid - cost)}",
            title="Shopping",
        )

    a, b, c, d = r(2, 9), r(10, 30), r(2, 9), r(2, 6)
    answer = (a + b) * c - d * d
    return Problem(
        f"Multiply the sum of {a} and {b} by {c}, then subtract the square of {d}. "
        "What is the result?",
        answer,
        [
            simple(
                f"Write it as one expression: ({a} + {b}) × {c} - {d}². The sum must "
                "come first, so it goes in brackets."
            ),
            f"({a} + {b}) × {c} = {a + b} × {c} = {(a + b) * c}.",
            both(
                f"The square of {d} is {d} × {d} = {d * d}.",
                f"The square of {d} is {d * d}.",
            ),
            f"{(a + b) * c} - {d * d} = {answer}.",
        ],
        title="Several steps",
    )


def direct_inverse_proportion(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        unit = r(2, 30) * 50
        n, m = r(2, 9), r(2, 15)

        while m == n:
            m = r(2, 15)

        item = rng.choice(
            ["exercise books", "pencils", "loaves of bread", "bottles of water"]
        )
        return Problem(
            f"{n} {item} cost ₦{commas(n * unit)}. How much do {m} cost, in naira?",
            m * unit,
            [
                simple(
                    "More items cost more money: direct proportion. Find the cost of "
                    "one first."
                ),
                f"One costs {commas(n * unit)} ÷ {n} = {commas(unit)}.",
                f"{m} cost {m} × {commas(unit)} = {commas(m * unit)}.",
            ],
            shown=f"₦{commas(m * unit)}",
            title="Direct proportion",
        )

    if kind == 1:
        work = rng.choice([60, 72, 84, 90, 120, 144, 180])
        options = [w for w in range(2, 31) if work % w == 0]
        a, b = rng.sample(options, 2)
        return Problem(
            f"{a} men can clear a farm in {work // a} days. How many days would {b} men "
            "take, working at the same rate?",
            work // b,
            [
                "More men means fewer days: inverse proportion.",
                both(
                    f"Find the total work: {a} men × {work // a} days = {work} "
                    f"man-days. (1 man would need {work} days.)",
                    f"Total work = {a} × {work // a} = {work} man-days.",
                ),
                both(
                    f"Share the work among {b} men: {work} ÷ {b} = {work // b} days.",
                    f"{work} ÷ {b} = {work // b} days.",
                ),
            ],
            shown=f"{work // b} days",
            title="Inverse proportion",
        )

    if kind == 2:
        distance = rng.choice([120, 180, 240, 300, 360, 480])
        speeds = [s for s in range(40, 130, 10) if distance % s == 0]
        s1, s2 = rng.sample(speeds, 2)
        return Problem(
            f"A journey takes {distance // s1} hours at {s1} km/h. How many hours does "
            f"it take at {s2} km/h?",
            distance // s2,
            [
                simple(
                    "Faster speed means less time: inverse proportion. The distance "
                    "stays the same."
                ),
                both(
                    f"Distance = speed × time = {s1} × {distance // s1} = {distance} km.",
                    f"Distance = {s1} × {distance // s1} = {distance} km.",
                ),
                both(
                    f"Time = distance ÷ speed = {distance} ÷ {s2} = {distance // s2} hours.",
                    f"Time = {distance} ÷ {s2} = {distance // s2} hours.",
                ),
            ],
            shown=f"{distance // s2} hours",
            title="Speed and time",
        )

    if kind == 3:
        people, days = r(2, 12) * 5, r(2, 6) * 6
        food = people * days
        more = rng.choice(
            [p for p in range(people + 1, people * 3) if food % p == 0] or [people * 2]
        )
        return Problem(
            f"A store of food lasts {people} students for {days} days. If {more - people} "
            "more students join, how many days will it last?",
            food // more,
            [
                simple(
                    "More students means the food runs out sooner: inverse proportion."
                ),
                both(
                    f"Total food = {people} × {days} = {food} student-days (enough for "
                    f"1 student for {food} days).",
                    f"Total = {people} × {days} = {food} student-days.",
                ),
                both(
                    f"Now there are {people} + {more - people} = {more} students: {food} "
                    f"÷ {more} = {food // more} days.",
                    f"Now there are {more} students: {food} ÷ {more} = {food // more} days.",
                ),
            ],
            shown=f"{food // more} days",
            title="Inverse proportion",
        )

    rate = r(2, 9) * 2
    days_a = r(2, 6) * 3
    workers_a = r(2, 8)
    work = rate * days_a * workers_a
    days_b = rng.choice(
        [d for d in range(2, 30) if (work // rate) % d == 0 and d != days_a]
    )
    workers_b = work // rate // days_b
    return Problem(
        f"{workers_a} painters can paint a school in {days_a} days. How many painters "
        f"are needed to finish it in {days_b} days?",
        workers_b,
        [
            simple("Fewer days needs more painters: inverse proportion."),
            f"Total work = {workers_a} × {days_a} = {workers_a * days_a} painter-days.",
            both(
                f"To do {workers_a * days_a} painter-days of work in {days_b} days: "
                f"{workers_a * days_a} ÷ {days_b} = {workers_b} painters.",
                f"{workers_a * days_a} ÷ {days_b} = {workers_b} painters.",
            ),
        ],
        title="How many workers?",
    )


# --------------------------------------------------------------- variation


def direct_inverse_variation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        k, x1, x2 = r(2, 12), r(2, 10), r(2, 15)

        while x2 == x1:
            x2 = r(2, 15)

        return Problem(
            f"y varies directly as x, and y = {k * x1} when x = {x1}. Find y when "
            f"x = {x2}.",
            k * x2,
            [
                both(
                    f"'Varies directly' means y = kx. Put in y = {k * x1} and x = {x1}: "
                    f"{k * x1} = k × {x1}. Divide by {x1}: k = {k}.",
                    f"y = kx, so {k * x1} = k × {x1} and k = {k}.",
                ),
                both(
                    f"So y = {k}x. When x = {x2}: y = {k} × {x2} = {k * x2}.",
                    f"y = {k} × {x2} = {k * x2}.",
                ),
            ],
            title="Direct variation",
        )

    if kind == 1:
        k = rng.choice([12, 24, 36, 48, 60, 72, 120])
        divisors = [d for d in range(2, k) if k % d == 0]
        x1, x2 = rng.sample(divisors, 2)
        return Problem(
            f"y varies inversely as x, and y = {k // x1} when x = {x1}. Find y when "
            f"x = {x2}.",
            k // x2,
            [
                both(
                    f"'Varies inversely' means y = k/x. Multiply both sides by x: k = "
                    f"xy = {x1} × {k // x1} = {k}.",
                    f"y = k/x, so k = xy = {x1} × {k // x1} = {k}.",
                ),
                both(
                    f"So y = {k}/x. When x = {x2}: y = {k} ÷ {x2} = {k // x2}.",
                    f"y = {k} ÷ {x2} = {k // x2}.",
                ),
            ],
            title="Inverse variation",
        )

    if kind == 2:
        k, x1, x2 = r(2, 6), r(2, 5), r(2, 9)

        while x2 == x1:
            x2 = r(2, 9)

        return Problem(
            f"A varies directly as the square of r, and A = {k * x1 * x1} when r = {x1}. "
            f"Find A when r = {x2}.",
            k * x2 * x2,
            [
                both(
                    f"'Directly as the square of r' means A = kr². Put in r = {x1}: "
                    f"r² = {x1 * x1}, so {k * x1 * x1} = k × {x1 * x1}. Divide: k = {k}.",
                    f"A = kr², so {k * x1 * x1} = k × {x1 * x1} and k = {k}.",
                ),
                both(
                    f"So A = {k}r². When r = {x2}: A = {k} × {x2} × {x2} = {k * x2 * x2}.",
                    f"A = {k} × {x2}² = {k * x2 * x2}.",
                ),
            ],
            title="Varying as a square",
        )

    if kind == 3:
        k = rng.choice([36, 72, 144, 180, 288, 400])
        roots = [d for d in range(1, 13) if k % (d * d) == 0]
        x1, x2 = rng.sample(roots, 2)
        return Problem(
            f"F varies inversely as the square of d, and F = {k // (x1 * x1)} when "
            f"d = {x1}. Find F when d = {x2}.",
            k // (x2 * x2),
            [
                both(
                    f"'Inversely as the square of d' means F = k/d². Multiply both sides "
                    f"by d²: k = F × d² = {k // (x1 * x1)} × {x1 * x1} = {k}.",
                    f"F = k/d², so k = F × d² = {k // (x1 * x1)} × {x1 * x1} = {k}.",
                ),
                both(
                    f"So F = {k}/d². When d = {x2}: d² = {x2 * x2}, so F = {k} ÷ "
                    f"{x2 * x2} = {k // (x2 * x2)}.",
                    f"F = {k} ÷ {x2 * x2} = {k // (x2 * x2)}.",
                ),
            ],
            title="Inverse square variation",
        )

    k, y = r(2, 9), r(10, 60)
    x = Fraction(y, k)

    while x.denominator not in (1, 2, 4, 5):
        y = r(10, 60)
        x = Fraction(y, k)

    x1 = r(2, 8)

    while k * x1 == y:
        x1 = r(2, 8)

    return Problem(
        f"y varies directly as x, and y = {k * x1} when x = {x1}. Find x when y = {y}.",
        dstr(x),
        [
            both(
                f"'Varies directly' means y = kx. Use y = {k * x1} when x = {x1}: k = "
                f"{k * x1} ÷ {x1} = {k}.",
                f"y = kx, so k = {k * x1} ÷ {x1} = {k}.",
            ),
            both(
                f"So y = {k}x. This time we know y = {y} and want x: {y} = {k}x. Divide "
                f"both sides by {k}: x = {dstr(x)}.",
                f"{y} = {k}x, so x = {y} ÷ {k} = {dstr(x)}.",
            ),
        ],
        title="Working backwards",
    )


def joint_partial_variation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind in (0, 1):
        k, q1, r1, q2, r2 = r(2, 6), r(2, 6), r(2, 6), r(2, 9), r(2, 9)
        return Problem(
            f"P varies jointly as q and r, and P = {k * q1 * r1} when q = {q1} and "
            f"r = {r1}. Find P when q = {q2} and r = {r2}.",
            k * q2 * r2,
            [
                both(
                    f"'Jointly as q and r' means P = kqr. Put in the first values: "
                    f"{k * q1 * r1} = k × {q1} × {r1} = {q1 * r1}k. Divide by {q1 * r1}: "
                    f"k = {k}.",
                    f"P = kqr, so {k * q1 * r1} = k × {q1} × {r1} and k = {k}.",
                ),
                both(
                    f"So P = {k}qr. Now P = {k} × {q2} × {r2} = {k * q2 * r2}.",
                    f"P = {k} × {q2} × {r2} = {k * q2 * r2}.",
                ),
            ],
            title="Joint variation",
        )

    if kind == 2:
        k = r(2, 6)
        x1, z1 = r(2, 9), rng.choice([1, 2, 3, 4, 6])
        y1 = Fraction(k * x1, z1)

        while y1.denominator != 1:
            x1 = r(2, 9)
            y1 = Fraction(k * x1, z1)

        z2 = rng.choice([1, 2, 3, 4, 6, 8])
        x2 = z2 * r(1, 5)
        return Problem(
            f"y varies directly as x and inversely as z. y = {y1} when x = {x1} and "
            f"z = {z1}. Find y when x = {x2} and z = {z2}.",
            k * x2 // z2,
            [
                both(
                    f"Directly as x (on top), inversely as z (underneath): y = kx/z. "
                    f"Rearranged, k = yz/x = {y1} × {z1} ÷ {x1} = {k}.",
                    f"y = kx/z, so k = yz/x = {y1} × {z1} ÷ {x1} = {k}.",
                ),
                both(
                    f"So y = {k}x/z. Now y = {k} × {x2} ÷ {z2} = {k * x2} ÷ {z2} = "
                    f"{k * x2 // z2}.",
                    f"y = {k} × {x2} ÷ {z2} = {k * x2 // z2}.",
                ),
            ],
            title="Direct and inverse together",
        )

    a, b = r(5, 60) * 5, r(2, 15)
    n1, n2 = sorted(rng.sample(range(1, 11), 2))
    n3 = r(11, 30)
    c1, c2, c3 = a + b * n1, a + b * n2, a + b * n3

    if kind == 3:
        return Problem(
            f"C is partly constant and partly varies as n. C = {c1} when n = {n1}, and "
            f"C = {c2} when n = {n2}. Find C when n = {n3}.",
            c3,
            [
                both(
                    "Partly constant and partly varying: C = a + bn. a is the constant "
                    "part and b is the amount for each n.",
                    "C = a + bn.",
                ),
                both(
                    f"Write both facts: a + {n1}b = {c1} and a + {n2}b = {c2}. Subtract "
                    f"to remove a: {c2} - {c1} = {n2 - n1}b, so {c2 - c1} = "
                    f"{n2 - n1}b and b = {b}.",
                    f"Subtract: {c2} - {c1} = b × ({n2} - {n1}), so b = {b}.",
                ),
                f"Then a = {c1} - {b} × {n1} = {a}.",
                f"C = {a} + {b} × {n3} = {c3}.",
            ],
            title="Partial variation",
        )

    fee = rng.choice(["A plumber's charge", "A taxi fare", "A hall's hire charge"])
    unit = {
        "A plumber's charge": "hours",
        "A taxi fare": "kilometres",
        "A hall's hire charge": "hours",
    }[fee]
    a, b = r(4, 20) * 500, r(2, 20) * 100
    n1, n2 = sorted(rng.sample(range(1, 9), 2))
    one = unit.removesuffix("s")

    def count(k: int) -> str:
        return f"{k} {one if k == 1 else unit}"

    n3 = r(9, 20)
    return Problem(
        f"{fee} is partly fixed and partly varies as the number of {unit}. It is "
        f"₦{commas(a + b * n1)} for {count(n1)} and ₦{commas(a + b * n2)} for "
        f"{count(n2)}. What is it for {count(n3)}, in naira?",
        a + b * n3,
        [
            simple(
                f"Charge = a + bn, where a is the fixed part and b is the amount for "
                f"each {one}."
            ),
            both(
                f"The two charges differ by {commas(a + b * n2)} - {commas(a + b * n1)} "
                f"= {commas(b * (n2 - n1))}. The fixed part is the same in both, so this "
                f"difference comes from {count(n2 - n1)} more. So b = "
                f"{commas(b * (n2 - n1))} ÷ {n2 - n1} = {commas(b)}.",
                f"Charge = a + bn. The difference {commas(a + b * n2)} - {commas(a + b * n1)} "
                f"comes from {count(n2 - n1)}, so b = {commas(b)}.",
            ),
            f"a = {commas(a + b * n1)} - {commas(b)} × {n1} = {commas(a)}.",
            f"For {count(n3)}: {commas(a)} + {commas(b)} × {n3} = {commas(a + b * n3)}.",
        ],
        shown=f"₦{commas(a + b * n3)}",
        title="Partial variation in real life",
    )


# ----------------------------------------------------- rational and irrational


def rational_irrational(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        n = r(2, 150)
        rational = math.isqrt(n) ** 2 == n
        return Problem(
            f"True or false: √{n} is a rational number.",
            None,
            [
                simple(
                    "The square root of a whole number is rational only if the number "
                    "is a perfect square (1, 4, 9, 16, 25, ...)."
                ),
                both(
                    f"{n} is {'' if rational else 'not '}a perfect square"
                    + (
                        f": {math.isqrt(n)} × {math.isqrt(n)} = {n}."
                        if rational
                        else f": {math.isqrt(n)}² = {math.isqrt(n) ** 2} and "
                        f"{math.isqrt(n) + 1}² = {(math.isqrt(n) + 1) ** 2}, and {n} is "
                        "neither."
                    ),
                    f"{n} is {'' if rational else 'not '}a perfect square.",
                ),
                f"So √{n} is {'rational' if rational else 'irrational'}."
                + (f" (√{n} = {math.isqrt(n)})" if rational else ""),
            ],
            truth=rational,
            title="Square roots",
        )

    if kind == 1:
        digit = r(1, 8)
        value = Fraction(digit, 9)
        return Problem(
            f"Write the recurring decimal 0.{str(digit) * 4}... as a fraction in lowest "
            "terms (for example 2/9).",
            frac(value),
            [
                both(
                    f"Let x = 0.{str(digit) * 4}... One digit repeats, so multiply by "
                    f"10. This moves the point one place right: 10x = "
                    f"{digit}.{str(digit) * 3}...",
                    f"Let x = 0.{str(digit) * 4}... Then 10x = {digit}.{str(digit) * 3}...",
                ),
                simple(
                    "Subtract x from 10x. The repeating parts after the point are the "
                    "same, so they cancel."
                ),
                f"10x - x = {digit}, so 9x = {digit} and x = {digit}/9"
                + (f" = {frac(value)}." if value.denominator != 9 else "."),
            ],
            title="Recurring decimals",
        )

    if kind == 2:
        pair = r(10, 98)

        while pair % 11 == 0:
            pair = r(10, 98)

        value = Fraction(pair, 99)
        text = f"{pair:02d}" * 3
        return Problem(
            f"Write the recurring decimal 0.{text}... as a fraction in lowest terms "
            "(for example 2/9).",
            frac(value),
            [
                both(
                    f"Let x = 0.{text}... Two digits repeat, so multiply by 100. This "
                    f"moves the point two places right: 100x = {pair}.{text[2:]}...",
                    f"Let x = 0.{text}... Two digits repeat, so multiply by 100.",
                ),
                simple(
                    "Subtract x from 100x. The repeating parts after the point cancel."
                ),
                f"100x - x = {pair}, so 99x = {pair} and x = {pair}/99"
                + (f" = {frac(value)}." if value.denominator != 99 else "."),
            ],
            title="Two repeating digits",
        )

    if kind == 3:
        n = r(5, 200)

        while math.isqrt(n) ** 2 == n:
            n = r(5, 200)

        low = math.isqrt(n)
        return Problem(
            f"√{n} lies between which two whole numbers?",
            f"{low} and {low + 1}",
            [
                simple(f"Find the perfect squares just below and just above {n}."),
                f"{low}² = {low * low} and {low + 1}² = {(low + 1) ** 2}.",
                f"{n} is between them, so √{n} is between {low} and {low + 1}.",
            ],
            distractors=[
                f"{low - 1} and {low}",
                f"{low + 1} and {low + 2}",
                f"{n // 2 - 1} and {n // 2}"
                if n // 2 - 1 not in (low - 1, low, low + 1)
                else f"{low + 2} and {low + 3}",
            ],
            title="Estimating a square root",
        )

    whole, digit = r(1, 5), r(1, 8)
    value = whole + Fraction(digit, 9)
    return Problem(
        f"Write {whole}.{str(digit) * 4}... as an improper fraction in lowest terms "
        "(for example 14/9).",
        frac(value),
        [
            simple(
                f"Split it into the whole number {whole} and the recurring part "
                f"0.{str(digit) * 4}..."
            ),
            both(
                f"One repeating digit over 9: 0.{str(digit) * 4}... = {digit}/9"
                + (
                    f" = {frac(Fraction(digit, 9))}."
                    if Fraction(digit, 9).denominator != 9
                    else "."
                ),
                f"0.{str(digit) * 4}... = {frac(Fraction(digit, 9))}.",
            ),
            f"{whole} + {frac(Fraction(digit, 9))} = {frac(value)}.",
        ],
        title="A recurring decimal above 1",
    )


# --------------------------------------------------------- compound interest


def _grow(principal: int, rate: int, years: int) -> list[Fraction]:
    amounts = [Fraction(principal)]

    for _ in range(years):
        amounts.append(amounts[-1] * (100 + rate) / 100)

    return amounts


def _naira(value: Fraction) -> str:
    whole = int(value)
    rest = dstr(value - whole)[1:] if value != whole else ""
    return commas(whole) + rest


def compound_interest(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    while True:
        principal = r(2, 50) * 1000
        rate = rng.choice([5, 10, 15, 20])
        years = 2 if kind < 2 else rng.choice([2, 3])
        amounts = _grow(principal, rate, years)

        if amounts[-1].denominator == 1:
            break

    final = amounts[-1]
    lines = [
        f"Year {i}: {_naira(amounts[i - 1])} × {dstr(Fraction(100 + rate, 100))} = "
        f"{_naira(amounts[i])}."
        for i in range(1, years + 1)
    ]

    if kind in (0, 2):
        return Problem(
            f"₦{commas(principal)} is saved at {rate}% compound interest per year. What "
            f"is the amount after {years} years, in naira?",
            dstr(final),
            [
                simple(
                    "With compound interest, each year's interest is added on, and "
                    "next year's interest is worked out on the new amount."
                ),
                both(
                    f"Adding {rate}% is the same as multiplying by 100% + {rate}% = "
                    f"{100 + rate}%, which is {dstr(Fraction(100 + rate, 100))}. So "
                    f"each year multiply by {dstr(Fraction(100 + rate, 100))}.",
                    f"Each year multiply by 1 + {rate}/100 = {dstr(Fraction(100 + rate, 100))}.",
                ),
                *lines,
            ],
            shown=f"₦{_naira(final)}",
            title="Compound amount",
        )

    if kind in (1, 3):
        interest = final - principal
        return Problem(
            f"Find the compound interest on ₦{commas(principal)} for {years} years at "
            f"{rate}% per year, in naira.",
            dstr(interest),
            [
                simple(
                    f"Find the amount first. Each year the money is multiplied by "
                    f"100% + {rate}% = {100 + rate}% = {dstr(Fraction(100 + rate, 100))}."
                ),
                *lines,
                both(
                    f"The compound interest is the extra money: amount - principal = "
                    f"{_naira(final)} - {commas(principal)} = {_naira(interest)}.",
                    f"Interest = {_naira(final)} - {commas(principal)} = {_naira(interest)}.",
                ),
            ],
            shown=f"₦{_naira(interest)}",
            title="Compound interest",
        )

    while True:
        value = r(5, 60) * 10_000
        rate = rng.choice([10, 15, 20, 25])
        years = rng.choice([2, 3])
        worth = [Fraction(value)]

        for _ in range(years):
            worth.append(worth[-1] * (100 - rate) / 100)

        if worth[-1].denominator == 1:
            break

    return Problem(
        f"A machine bought for ₦{commas(value)} loses {rate}% of its value each year. "
        f"What is it worth after {years} years, in naira?",
        dstr(worth[-1]),
        [
            both(
                f"Losing {rate}% each year leaves 100% - {rate}% = {100 - rate}% of the "
                f"value. So each year multiply by {dstr(Fraction(100 - rate, 100))}.",
                f"Each year multiply by 1 - {rate}/100 = {dstr(Fraction(100 - rate, 100))}.",
            ),
            *[
                f"Year {i}: {_naira(worth[i - 1])} × {dstr(Fraction(100 - rate, 100))} = "
                f"{_naira(worth[i])}."
                for i in range(1, years + 1)
            ],
        ],
        shown=f"₦{_naira(worth[-1])}",
        title="Depreciation",
    )


GENERATORS = {
    "jss3_other_bases": _wrap(other_bases, "Number bases"),
    "jss3_arithmetic_other_bases": _wrap(arithmetic_other_bases, "Arithmetic in bases"),
    "jss3_binary_division": _wrap(binary_division, "Dividing in base two"),
    "jss3_binary_codes": _wrap(binary_codes, "Binary codes"),
    "jss3_word_problems_expressions": _wrap(word_problems_expressions, "Word problems"),
    "jss3_direct_inverse_proportion": _wrap(direct_inverse_proportion, "Proportion"),
    "jss3_direct_inverse_variation": _wrap(direct_inverse_variation, "Variation"),
    "jss3_joint_partial_variation": _wrap(joint_partial_variation, "Variation"),
    "jss3_rational_irrational": _wrap(rational_irrational, "Rational numbers"),
    "jss3_compound_interest": _wrap(compound_interest, "Compound interest"),
}
