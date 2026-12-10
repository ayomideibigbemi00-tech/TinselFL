"""Generated examples and questions: SS1 bases, modular arithmetic, indices,
logarithms, formulae and quadratics."""

from __future__ import annotations

import math
import random
import re
from fractions import Fraction

from ..qlib import Problem, build, commas, dstr, frac, linear, simple

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _p(value) -> str:
    text = (
        value
        if isinstance(value, str)
        else dstr(value)
        if isinstance(value, Fraction)
        else str(value)
    )
    return f"({text})" if text.startswith("-") else text


def _pow(base, exponent) -> str:
    """3⁴ for whole exponents, 8^(2/3) for fractional ones."""

    exponent = Fraction(exponent)

    if exponent.denominator == 1:
        return f"{base}{str(exponent.numerator).translate(SUP)}"

    return f"{base}^({frac(exponent)})"


def _big(value: Fraction) -> str:
    whole = int(value)
    return commas(whole) + (dstr(value - whole)[1:] if value != whole else "")


def _to_base(value: int, base: int) -> str:
    digits = ""

    while value:
        digits = str(value % base) + digits
        value //= base

    return digits or "0"


# ------------------------------------------------------------------ bases


def bases_fractions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind in (0, 1):
        base = 2 if kind == 0 else rng.choice([2, 4, 5, 8])
        places = r(1, 3) if base == 2 else r(1, 2)
        whole = 0 if kind == 0 and rng.random() < 0.5 else r(1, base * base - 1)
        digits = [r(0, base - 1) for _ in range(places)]
        digits[-1] = r(1, base - 1)
        value = whole + sum(Fraction(d, base ** (i + 1)) for i, d in enumerate(digits))
        text = f"{_to_base(whole, base)}.{''.join(map(str, digits))}"
        parts = [
            f"{d} × {base}{str(-(i + 1)).translate(SUP)}" for i, d in enumerate(digits)
        ]
        return Problem(
            f"Change {text} (base {base}) to base ten.",
            dstr(value),
            [
                simple(
                    f"In base {base}, the places after the point are worth 1/{base}, "
                    f"1/{base * base}, and so on. Multiply each digit by its place value, then add."
                ),
                f"The whole part {_to_base(whole, base)} (base {base}) = {whole}.",
                (f"The fraction part = {' + '.join(parts)} = {dstr(value - whole)}."),
                f"Total = {dstr(value)}.",
            ],
            title="Fractions in other bases",
        )

    whole = r(0, 15)
    bits = r(1, 3 + (kind - 2) * 1)
    numerator = r(1, 2**bits - 1) | 1
    value = whole + Fraction(numerator, 2**bits)
    binary = f"{_to_base(whole, 2)}.{format(numerator, f'0{bits}b')}"
    steps = []
    part = value - whole

    while part:
        part *= 2
        steps.append(f"× 2 → {dstr(part)} (digit {int(part)})")
        part -= int(part)

    return Problem(
        f"Change {dstr(value)} (base ten) to base two. Type the digits with the point, "
        "for example 101.01.",
        binary,
        [
            simple(
                "Do the whole part and the fraction part separately. For the fraction part, "
                "multiply by 2 again and again: the whole number in front of the point is the "
                "next digit, and you carry on with what is after the point."
            ),
            f"Whole part: {whole} = {_to_base(whole, 2)} (base two).",
            "Fraction part: multiply by 2 again and again, " + "; ".join(steps) + ".",
            f"So {dstr(value)} = {binary} (base two).",
        ],
        title="Decimal fractions to base two",
    )


def unknown_base(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    base = r(4, 9)

    if kind in (0, 1):
        size = 2 if kind == 0 else 3
        digits = [r(1, min(4, base - 1))] + [r(0, base - 1) for _ in range(size - 1)]
        text = "".join(map(str, digits))
        value = int(text, base)
        poly = " + ".join(
            (
                f"{d}b²"
                if size - 1 - i == 2
                else f"{d}b"
                if size - 1 - i == 1
                else str(d)
            )
            for i, d in enumerate(digits)
        )
        return Problem(
            f"Find the base b if {text} (base b) = {value} (base ten).",
            base,
            [
                simple(
                    "We do not know the base, so call it b. In base b the places are worth b², b "
                    "and 1. Write the number using these, then solve. A base must be a whole number "
                    "bigger than every digit."
                ),
                f"{text} (base b) = {poly}.",
                (
                    f"Set it equal to {value} and solve for a whole number b bigger than "
                    f"every digit: b = {base}."
                ),
                f"Check: {text} (base {base}) = {value}. ✓",
            ],
            title="Finding the base",
        )

    if kind == 2:
        while True:
            a = r(base + 1, base * base - 1)
            b = r(base + 1, base * base - 1)
            x, y, z = _to_base(a, base), _to_base(b, base), _to_base(a + b, base)
            low = max(int(d) for d in x + y + z) + 1
            fits = [
                k for k in range(max(low, 2), 17) if int(x, k) + int(y, k) == int(z, k)
            ]

            if fits == [base]:
                break

        return Problem(
            f"Find the base b if {x} (base b) + {y} (base b) = {z} (base b).",
            base,
            [
                simple(
                    "A base must be bigger than every digit used. Try each possible base and change "
                    "every number to base ten to see if the sum works."
                ),
                "Try bases bigger than the largest digit used.",
                (
                    f"In base {base}: {x} = {a}, {y} = {b} and {z} = {a + b}; {a} + {b} = "
                    f"{a + b}. ✓"
                ),
                f"So b = {base}.",
            ],
            title="Finding the base from a sum",
        )

    while True:
        a, c = r(2, base - 1), r(2, base - 1)
        product = _to_base(a * c, base)

        if len(product) == 2 and product != str(a * c):
            break

    return Problem(
        f"In base b, {a} × {c} = {product}. What is b?",
        base,
        [
            simple(
                "The product is the same number whatever base you write it in. Work it out in "
                "base ten, then write the base b answer using place values b and 1."
            ),
            f"In base ten, {a} × {c} = {a * c}.",
            (
                f"{product} (base b) = {product[0]}b + {product[1]}, so {product[0]}b + "
                f"{product[1]} = {a * c}."
            ),
            f"{product[0]}b = {a * c - int(product[1])}, so b = {base}.",
        ],
        title="Finding the base from a product",
    )


# --------------------------------------------------------------- modular


def modular_arithmetic(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    m = r(3, 12)

    if kind == 0:
        a = r(m + 1, 150)
        return Problem(
            f"What is {a} mod {m}?",
            a % m,
            [
                simple(
                    f"mod {m} means the remainder after dividing by {m}. Find how many whole {m}s fit, "
                    "then see what is left over."
                ),
                f"{a} = {m} × {a // m} + {a % m}.",
                f"The remainder is {a % m}.",
            ],
            title="Remainders",
        )

    if kind == 1:
        a, b = r(3, 30), r(3, 30)
        op = rng.choice(["+", "×"])
        value = a + b if op == "+" else a * b
        return Problem(
            f"Find ({a} {op} {b}) mod {m}.",
            value % m,
            [
                simple(
                    f"Work out the calculation as usual, then divide by {m} and keep only the "
                    "remainder."
                ),
                f"{a} {op} {b} = {value}.",
                f"{value} = {m} × {value // m} + {value % m}, so the answer is {value % m}.",
            ],
            title="Working mod m",
        )

    if kind == 2:
        a, b = r(1, 20), r(1, 30)

        while a >= b:
            a, b = r(1, 20), r(1, 30)

        value = (a - b) % m
        return Problem(
            f"Find ({a} - {b}) mod {m}.",
            value,
            [
                simple(
                    f"In mod {m} the answer must be between 0 and {m - 1}. If the answer is "
                    f"negative, add {m} until it is in that range."
                ),
                f"{a} - {b} = {a - b}.",
                simple(
                    f"Keep adding {m}: {a - b}"
                    + "".join(
                        f" → {a - b + m * t}"
                        for t in range(1, (value - (a - b)) // m + 1)
                    )
                    + "."
                ),
                f"Add {m} until the result is between 0 and {m - 1}: {value}.",
            ],
            title="Subtracting mod m",
        )

    if kind == 3:
        m = rng.choice([5, 7, 11])
        a, x = r(2, m - 1), r(0, m - 1)
        b = r(1, m - 1)
        c = (a * x + b) % m
        return Problem(
            f"Solve {a}x + {b} ≡ {c} (mod {m}), where x is a whole number from 0 to {m - 1}.",
            x,
            [
                simple(
                    f"In mod {m}, x can only be 0, 1, 2, ..., {m - 1}. So you can test every "
                    "value until one works."
                ),
                f"Try each value of x from 0 to {m - 1}.",
                f"x = {x}: {a} × {x} + {b} = {a * x + b}, and {a * x + b} mod {m} = {c}. ✓",
            ],
            title="Modular equations",
        )

    m = rng.choice([4, 5, 6, 7, 9])
    a = r(2, 9)

    while a % m in (0, 1):
        a = r(2, 9)

    p = r(3, 12)
    value = pow(a, p, m)
    return Problem(
        f"Find {_pow(a, p)} mod {m}.",
        value,
        [
            simple(
                "Big powers are too large to work out directly. But remainders repeat in a "
                "cycle, so you only need to find the pattern."
            ),
            (
                f"Work out the powers of {a} mod {m} one at a time and look for a repeating "
                "pattern."
            ),
            ", ".join(f"{_pow(a, k)} ≡ {pow(a, k, m)}" for k in range(1, min(p, 6) + 1))
            + ("..." if p > 6 else "."),
            f"So {_pow(a, p)} mod {m} = {value}.",
        ],
        title="Powers mod m",
    )


def modular_applications(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind in (0, 1):
        start = rng.choice(DAYS)
        n = r(8, 40) if kind == 0 else r(41, 400)
        end = DAYS[(DAYS.index(start) + n) % 7]
        return Problem(
            f"Today is {start}. What day of the week will it be in {n} days?",
            end,
            [
                simple(
                    "Days of the week repeat every 7 days. Each full week brings you back to the "
                    "same day, so only the remainder after dividing by 7 matters."
                ),
                f"{n} mod 7 = {n % 7}.",
                simple(
                    f"Check: {n} = 7 × {n // 7} + {n % 7}. The {n // 7} full weeks bring you back to {start}."
                ),
                f"{n % 7} days after {start} is {end}.",
            ],
            distractors=rng.sample([d for d in DAYS if d != end], 3),
            title="Days of the week",
        )

    if kind == 2:
        now, hours = r(1, 12), r(13, 200)
        later = (now + hours - 1) % 12 + 1
        return Problem(
            f"It is {now} o'clock on a 12-hour clock. What hour will it show after "
            f"{hours} hours?",
            later,
            [
                simple(
                    "A 12-hour clock repeats every 12 hours, so only the remainder after dividing by "
                    "12 matters."
                ),
                f"{hours} mod 12 = {hours % 12}.",
                f"{now} + {hours % 12} = {now + hours % 12}"
                + (
                    f", which is {later} on the clock."
                    if now + hours % 12 > 12
                    else "."
                ),
            ],
            title="Clock arithmetic",
        )

    if kind == 3:
        now, hours = r(0, 23), r(25, 300)
        later = (now + hours) % 24
        return Problem(
            f"It is {now:02d}:00 on a 24-hour clock. What hour will it be {hours} hours "
            "later? Give the hour as a number from 0 to 23.",
            later,
            [
                simple(
                    "A 24-hour clock repeats every 24 hours. Add the hours, then keep the remainder "
                    "after dividing by 24."
                ),
                f"({now} + {hours}) mod 24 = {now + hours} mod 24 = {later}.",
            ],
            title="The 24-hour clock",
        )

    people = rng.choice([4, 5, 6])
    names = "ABCDEF"[:people]
    day = r(people + 2, 100)
    who = names[(day - 1) % people]
    return Problem(
        f"{people} guards, {', '.join(names[:-1])} and {names[-1]}, take night duty in that "
        f"order, starting with A on day 1. Who is on duty on day {day}?",
        who,
        [
            simple(
                f"Day 1 is guard A. Counting from 0 makes the cycle easier, so work with day "
                f"number - 1, then take the remainder after dividing by {people}."
            ),
            f"The pattern repeats every {people} days.",
            (
                f"({day} - 1) mod {people} = {(day - 1) % people}, so it is guard number "
                f"{(day - 1) % people + 1}: {who}."
            ),
        ],
        distractors=[n for n in names if n != who][:3],
        title="Rotas",
    )


# --------------------------------------------------------------- indices


def laws_of_indices(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a = r(2, 5)
        m, n = r(4, 8), r(1, 3)
        return Problem(
            f"Evaluate {_pow(a, m)} ÷ {_pow(a, n)}. Give a number.",
            a ** (m - n),
            [
                simple(
                    f"When you divide powers of the same base, take away the indices. Why? "
                    f"{_pow(a, m)} is {m} copies of {a} multiplied together, and dividing by "
                    f"{_pow(a, n)} "
                    f"cancels {n} of those copies."
                ),
                f"Subtract the powers: {_pow(a, m)} ÷ {_pow(a, n)} = {_pow(a, m - n)}.",
                f"= {commas(a ** (m - n))}.",
            ],
            title="Dividing powers",
        )

    if kind == 1:
        a = rng.choice([2, 3, 4, 5, 10])
        n = r(1, 3)
        value = Fraction(1, a**n)
        return Problem(
            f"Evaluate {a}{str(-n).translate(SUP)}. Give a fraction, for example 1/8.",
            frac(value),
            [
                simple(
                    "A negative index does not make the number negative. It means 'one over': "
                    "flip it into a fraction and make the index positive."
                ),
                f"A negative power means 1 over the positive power: 1/{_pow(a, n)}.",
                f"= {frac(value)}.",
            ],
            title="Negative indices",
        )

    if kind == 2:
        root, power = rng.choice([(2, 1), (2, 3), (3, 1), (3, 2), (4, 3), (5, 2)])
        base = r(2, 4 if root >= 4 else 5)
        number = base**root
        value = base**power
        return Problem(
            f"Evaluate {number}^({power}/{root}).",
            value,
            [
                simple(
                    "In a fraction index, the bottom number is a root and the top number is a "
                    "power. Take the root first, so the numbers stay small."
                ),
                f"The {root}th root of {number} is {base}."
                if root > 3
                else f"The {'square' if root == 2 else 'cube'} root of {number} is {base}.",
                f"{_pow(base, power)} = {value}.",
            ],
            title="Fractional indices",
        )

    if kind == 3:
        a = rng.choice([4, 9, 16, 25, 36])
        b = rng.choice([2, 3])
        n = r(1, 3)
        value = Fraction(math.isqrt(a), b**n)
        return Problem(
            f"Evaluate {a}^(1/2) × {b}{str(-n).translate(SUP)}. Give a fraction in lowest "
            "terms, for example 3/4.",
            frac(value),
            [
                simple(
                    "Do each part on its own: a power of 1/2 is a square root, and a negative index "
                    "means 1 over the positive power. Then multiply."
                ),
                f"{a}^(1/2) = √{a} = {math.isqrt(a)}.",
                f"{b}{str(-n).translate(SUP)} = 1/{b**n}.",
                f"{math.isqrt(a)} × 1/{b**n} = {frac(value)}.",
            ],
            title="Mixing the laws",
        )

    letter = rng.choice("xyamp")
    a, b, c = r(2, 6), r(2, 4), r(1, 9)

    while a * b - c < 2:
        c = r(1, 9)

    result = a * b - c
    wrong = sorted({v for v in (a + b - c, a * b + c, a * b * c) if v > 1} - {result})
    shown = [f"{letter}{str(w).translate(SUP)}" for w in wrong][:3]

    while len(shown) < 3:
        shown.append(f"{letter}{str(result + len(shown) + 1).translate(SUP)}")

    return Problem(
        f"Simplify ({letter}{str(a).translate(SUP)}){str(b).translate(SUP)} ÷ "
        f"{letter}{str(c).translate(SUP)}.",
        f"{letter}{str(result).translate(SUP)}",
        [
            simple(
                "Power of a power: multiply the indices. Dividing powers of the same letter: "
                "take away the indices."
            ),
            f"Power of a power: multiply, {a} × {b} = {a * b}.",
            f"Divide: subtract, {a * b} - {c} = {result}.",
        ],
        distractors=shown,
        title="Simplifying with letters",
    )


def indicial_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a, x = rng.choice([2, 3, 4, 5]), r(2, 6)

        while a**x > 5000:
            x -= 1

        return Problem(
            f"Solve {a}ˣ = {commas(a**x)}. Give the value of x.",
            x,
            [
                simple(
                    f"Write the number as a power of {a}. Then the indices must be equal."
                ),
                f"{commas(a**x)} = {_pow(a, x)}.",
                f"So x = {x}.",
            ],
            title="Same base",
        )

    if kind == 1:
        a = rng.choice([2, 3])
        k, x = r(1, 4), r(1, 5)
        total = x + k
        return Problem(
            f"Solve {a}^(x + {k}) = {commas(a**total)}. Give the value of x.",
            x,
            [
                simple(
                    f"Write the right side as a power of {a}. If two powers of the same base are "
                    "equal, their indices are equal."
                ),
                f"{commas(a**total)} = {_pow(a, total)}.",
                f"x + {k} = {total}, so x = {x}.",
            ],
            title="An expression in the power",
        )

    if kind == 2:
        prime = rng.choice([2, 3, 5])
        p, q = rng.sample([1, 2, 3, 4], 2)
        value = Fraction(q, p)
        left, right = prime**p, prime**q
        return Problem(
            f"Solve {left}ˣ = {right}. Give x as a fraction or whole number, for "
            "example 2/3.",
            frac(value),
            [
                simple(
                    f"{left} and {right} are both powers of {prime}. Write both sides as powers of "
                    f"{prime}, then make the indices equal."
                ),
                f"Write both sides as powers of {prime}: ({_pow(prime, p)})ˣ = {_pow(prime, q)}.",
                f"{p}x = {q}, so x = {frac(value)}.",
            ],
            title="Changing the base",
        )

    if kind == 3:
        k = rng.choice([1, 2, 3])
        c = r(-3, 2)
        target = r(-4, 4)

        while (target - c) % k != 0 or target == 0:
            c = r(-3, 3)
            target = r(-4, 4)

        x = (target - c) // k
        rhs = dstr(Fraction(10) ** target)
        return Problem(
            f"Solve 10^({linear([(k, 'x'), (c, '')])}) = {rhs}. Give the value of x.",
            x,
            [
                simple(
                    "Write the right side as a power of 10. Then the two indices must be equal."
                ),
                f"{rhs} = 10{str(target).translate(SUP)}.",
                f"{linear([(k, 'x'), (c, '')])} = {target}, so x = {x}.",
            ],
            title="Powers of ten",
        )

    a = rng.choice([2, 3])
    x = r(1, 4)
    total = a**x + a ** (x + 1)
    return Problem(
        f"Solve {a}ˣ + {a}^(x + 1) = {total}. Give the value of x.",
        x,
        [
            simple(
                f"{a}^(x + 1) is {a}ˣ multiplied by one more {a}. So both terms contain {a}ˣ, "
                "and you can take it out as a common factor."
            ),
            f"{a}^(x + 1) = {a} × {a}ˣ, so {a}ˣ(1 + {a}) = {total}.",
            f"{a}ˣ = {total} ÷ {a + 1} = {a**x} = {_pow(a, x)}, so x = {x}.",
        ],
        title="Taking out a common power",
    )


# ------------------------------------------------------------ logarithms


def logarithms(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a = rng.choice([2, 3, 4, 5, 6, 7, 10])
        n = r(2, 5 if a < 5 else 3)
        return Problem(
            f"Find log{str(a).translate(SUB)} {commas(a**n)}.",
            n,
            [
                simple(
                    f"A logarithm is a power. Ask: {a} to what power gives {commas(a**n)}?"
                ),
                f"{commas(a**n)} = {_pow(a, n)}.",
                f"So log{str(a).translate(SUB)} {commas(a**n)} = {n}.",
            ],
            title="Logs as powers",
        )

    if kind == 1:
        n = r(1, 4)
        number = dstr(Fraction(1, 10**n))
        return Problem(
            f"Find log₁₀ {number}.",
            -n,
            [
                simple(
                    "Ask: 10 to what power gives this number? A number less than 1 needs a "
                    "negative power: 10⁻¹ = 0.1, 10⁻² = 0.01, and so on."
                ),
                f"{number} = 10{str(-n).translate(SUP)}.",
                f"So the log is {-n}.",
            ],
            title="Logs of decimals",
        )

    if kind == 2:
        x, n = r(2, 9), r(2, 3)
        return Problem(
            f"Find x if logₓ {x**n} = {n}.",
            x,
            [
                simple(
                    "Change the logarithm into index form: logₐ N = k means aᵏ = N."
                ),
                f"logₓ {x**n} = {n} means x{str(n).translate(SUP)} = {x**n}.",
                f"x = {x}.",
            ],
            title="Finding the base",
        )

    if kind == 3:
        prime = rng.choice([2, 3])
        p, q = rng.sample([2, 3, 4], 2)
        value = Fraction(q, p)
        base, number = prime**p, prime**q
        wrong = [frac(1 / value), frac(Fraction(number, base)), frac(value + 1)]
        return Problem(
            f"Find log{str(base).translate(SUB)} {number}.",
            frac(value),
            [
                simple(
                    f"{base} is not a whole-number power of {number} or the other way round, but both "
                    f"are powers of {prime}. Call the answer y and write both as powers of {prime}."
                ),
                f"Let log{str(base).translate(SUB)} {number} = y, so {base}ʸ = {number}.",
                f"({_pow(prime, p)})ʸ = {_pow(prime, q)}, so {p}y = {q} and y = {frac(value)}.",
            ],
            distractors=wrong,
            title="Fractional logarithms",
        )

    a = rng.choice([2, 3, 5])
    n = r(2, 4)
    x = a**n
    k = r(1, 5)
    return Problem(
        f"Solve log{str(a).translate(SUB)} (x - {k}) = {n}.",
        x + k,
        [
            simple(
                f"Change to index form: log{str(a).translate(SUB)} (x - {k}) = {n} means "
                f"{_pow(a, n)} = x - {k}."
            ),
            f"x - {k} = {_pow(a, n)} = {x}.",
            f"x = {x + k}.",
        ],
        title="A log equation",
    )


LOG = {
    2: Fraction(3010, 10000),
    3: Fraction(4771, 10000),
    5: Fraction(6990, 10000),
    7: Fraction(8451, 10000),
}


def laws_of_logarithms(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind in (0, 1):
        base = rng.choice([2, 3, 5])
        n = r(2, 4)
        a = r(2, 9)
        b = base**n * a
        c = a
        expr = f"log{str(base).translate(SUB)} {b} - log{str(base).translate(SUB)} {c}"

        if kind == 1:
            d = r(2, 6)
            b2 = b * d
            expr = (
                f"log{str(base).translate(SUB)} {b2 // d} + log{str(base).translate(SUB)} {d}"
                f" - log{str(base).translate(SUB)} {c * d}"
            )

        return Problem(
            f"Simplify {expr}.",
            n,
            [
                simple(
                    "Product law: log M + log N = log (M × N). Quotient law: log M - log N = "
                    "log (M ÷ N). Combine everything into one log, then ask 'what power?'."
                ),
                "Adding logs multiplies the numbers; subtracting divides them.",
                f"The numbers combine to {base**n} = {_pow(base, n)}, so the answer is {n}.",
            ],
            title="Combining logs",
        )

    if kind in (2, 3):
        factors = [rng.choice([2, 3, 5, 7]) for _ in range(r(2, 3))]
        number = math.prod(factors)

        if kind == 3 and rng.random() < 0.5:
            number *= 10
            factors.append(10)

        total = sum((LOG[f] if f != 10 else Fraction(1)) for f in factors)
        used = sorted({f for f in factors if f != 10})
        pieces = [f"log {f} = {dstr(LOG[f]):0<6}" for f in used]
        given = (
            pieces[0]
            if len(pieces) == 1
            else ", ".join(pieces[:-1]) + " and " + pieces[-1]
        )
        return Problem(
            f"Given {given}, find log {number}.",
            f"{float(total):.4f}",
            [
                simple(
                    "Break the number into factors whose logs you know. Multiplying numbers means "
                    "adding their logs. Remember log 10 = 1."
                ),
                f"{number} = {' × '.join(map(str, factors))}.",
                (
                    f"log {number} = {' + '.join('1' if f == 10 else f'{float(LOG[f]):.4f}' for f in factors)} "
                    f"= {float(total):.4f}."
                ),
            ],
            title="Using known logs",
        )

    a = rng.choice([2, 5])
    target = r(1, 3)
    b = 10 ** (target + 1) // (a * a)
    return Problem(
        f"Simplify 2 log {a} + log {b} - log 10.",
        target,
        [
            simple(
                "Power law: a number in front of a log becomes a power inside it. Then combine: "
                "adding logs multiplies, taking away logs divides."
            ),
            f"2 log {a} = log {a * a}.",
            (
                f"log {a * a} + log {b} - log 10 = log ({a * a} × {b} ÷ 10) = log "
                f"{commas(10**target)}."
            ),
            f"= {target}.",
        ],
        title="Logs with a coefficient",
    )


def log_calculations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        digits = r(1, 6)
        number = r(10 ** (digits - 1), 10**digits - 1)
        return Problem(
            f"What is the characteristic of log {commas(number)}?",
            digits - 1,
            [
                simple(
                    "The characteristic is the whole-number part of a log. For a number of 1 or "
                    "more, it is one less than the number of digits before the point, because "
                    "10 has 2 digits and log 10 = 1."
                ),
                f"{commas(number)} has {digits} digit{'s' if digits > 1 else ''} before the point.",
                f"Characteristic = {digits} - 1 = {digits - 1}.",
            ],
            title="Characteristics",
        )

    mantissas = {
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
    key = rng.choice(list(mantissas))
    m = mantissas[key]
    shift = r(1, 4)
    number = Fraction(key) * 10**shift

    if kind == 1:
        return Problem(
            f"log {key} = {m}. What is log {_big(number)}?",
            f"{shift}{m[1:]}",
            [
                simple(
                    "Write the number as (a number from 1 to 10) × a power of 10. The power is the "
                    "characteristic, and the log from the table is the mantissa (the decimal part). "
                    "Add them."
                ),
                f"{_big(number)} = {key} × 10{str(shift).translate(SUP)}.",
                f"log {_big(number)} = {shift} + {m} = {shift}{m[1:]}.",
            ],
            title="Logs of large numbers",
        )

    if kind == 2:
        return Problem(
            f"The logarithm of a number is {shift}{m[1:]}. The antilog of {m} is {key}. "
            "What is the number? Give it without commas.",
            dstr(number),
            [
                simple(
                    "The antilog undoes a log. The decimal part (mantissa) gives the digits, and the "
                    "characteristic tells you how far to move the point."
                ),
                f"The characteristic {shift} means multiply by 10{str(shift).translate(SUP)}.",
                f"{key} × {commas(10**shift)} = {_big(number)}.",
            ],
            title="Antilogarithms",
        )

    if kind == 3:
        neg = r(1, 3)
        number = Fraction(key) / 10**neg
        wrong = [dstr(number * 10), dstr(number / 10), dstr(Fraction(key) * 10**neg)]
        bar = str(neg) + "̄"
        return Problem(
            f"Which number has logarithm {bar}{m[1:]} (that is, -{neg} + {m})? "
            f"(log {key} = {m}.)",
            dstr(number),
            [
                simple(
                    "A bar over the characteristic means it is negative. A negative characteristic "
                    "means the number is less than 1, so divide by a power of 10."
                ),
                f"The characteristic -{neg} means divide by 10{str(neg).translate(SUP)}.",
                f"{key} ÷ {10**neg} = {dstr(number)}.",
            ],
            distractors=wrong,
            title="Bar numbers",
        )

    a, b = rng.sample(list(mantissas), 2)
    total = Fraction(mantissas[a]) + Fraction(mantissas[b])
    product = Fraction(a) * Fraction(b)
    return Problem(
        f"log {a} = {mantissas[a]} and log {b} = {mantissas[b]}. Use them to find "
        f"log ({a} × {b}). Give 4 decimal places.",
        f"{float(total):.4f}",
        [
            simple(
                "Multiplying two numbers means adding their logs (the product law)."
            ),
            f"log ({a} × {b}) = log {a} + log {b}.",
            f"= {mantissas[a]} + {mantissas[b]} = {float(total):.4f}.",
            f"(This is log {dstr(product)}.)",
        ],
        title="Multiplying with logs",
    )


# ---------------------------------------------------------- change of subject

ADVANCED = [
    (
        "v² = u² + 2as",
        "u",
        "u = √(v² - 2as)",
        ["u = v - √(2as)", "u = √(v² + 2as)", "u = (v² - 2as)²"],
    ),
    (
        "v² = u² + 2as",
        "s",
        "s = (v² - u²)/(2a)",
        ["s = (v² + u²)/(2a)", "s = v² - u² - 2a", "s = 2a(v² - u²)"],
    ),
    (
        "T = 2π√(l/g)",
        "l",
        "l = gT²/(4π²)",
        ["l = gT/(2π)", "l = T²/(4π²g)", "l = 4π²g/T²"],
    ),
    (
        "T = 2π√(l/g)",
        "g",
        "g = 4π²l/T²",
        ["g = T²/(4π²l)", "g = 2πl/T", "g = lT²/(4π²)"],
    ),
    (
        "y = (2x + 1)/(x - 3)",
        "x",
        "x = (3y + 1)/(y - 2)",
        ["x = (3y - 1)/(y + 2)", "x = (y + 1)/(2y - 3)", "x = (3y + 1)/(2 - y)"],
    ),
    (
        "y = (x + 2)/(x - 1)",
        "x",
        "x = (y + 2)/(y - 1)",
        ["x = (y - 2)/(y + 1)", "x = (y + 2)/(1 - y)", "x = (2y + 1)/(y - 1)"],
    ),
    (
        "a = (b - c)/(b + c)",
        "b",
        "b = c(1 + a)/(1 - a)",
        ["b = c(1 - a)/(1 + a)", "b = (a + c)/(1 - a)", "b = c(a - 1)/(a + 1)"],
    ),
    (
        "1/f = 1/u + 1/v",
        "v",
        "v = uf/(u - f)",
        ["v = u - f", "v = uf/(f - u)", "v = (u - f)/(uf)"],
    ),
    (
        "1/f = 1/u + 1/v",
        "u",
        "u = vf/(v - f)",
        ["u = v - f", "u = vf/(f - v)", "u = (v - f)/(vf)"],
    ),
    (
        "A = P(1 + r/100)",
        "r",
        "r = 100(A - P)/P",
        ["r = 100(A + P)/P", "r = (A - P)/(100P)", "r = 100A/P - P"],
    ),
    (
        "S = n(a + l)/2",
        "l",
        "l = 2S/n - a",
        ["l = S/(2n) - a", "l = 2S - na", "l = 2(S - a)/n"],
    ),
    (
        "V = ⅓πr²h",
        "r",
        "r = √(3V/(πh))",
        ["r = 3V/(πh)", "r = √(V/(3πh))", "r = (3V/(πh))²"],
    ),
    ("E = ½mv²", "v", "v = √(2E/m)", ["v = 2E/m", "v = √(E/(2m))", "v = √(2Em)"]),
    (
        "x = √((y + a)/b)",
        "y",
        "y = bx² - a",
        ["y = bx² + a", "y = (x² - a)/b", "y = b√x - a"],
    ),
    (
        "P = k(m - n)/m",
        "m",
        "m = kn/(k - P)",
        ["m = kn/(P - k)", "m = (k - P)/(kn)", "m = Pn/(k - P)"],
    ),
    (
        "a = b + cd²",
        "d",
        "d = √((a - b)/c)",
        ["d = (a - b)/c", "d = √(a - b - c)", "d = √((a + b)/c)"],
    ),
    (
        "A = πr(r + 2h)",
        "h",
        "h = (A - πr²)/(2πr)",
        ["h = (A - πr)/(2πr)", "h = A/(2πr) - r", "h = (A + πr²)/(2πr)"],
    ),
    (
        "3x - y = xy + 2",
        "x",
        "x = (y + 2)/(3 - y)",
        ["x = (y - 2)/(3 - y)", "x = (y + 2)/(y - 3)", "x = (3 - y)/(y + 2)"],
    ),
]


ADVANCED_STEPS = {
    ("v² = u² + 2as", "u"): "Take away 2as from both sides: v² - 2as = u². Then "
    "square-root both sides: √(v² - 2as) = u.",
    ("v² = u² + 2as", "s"): "Take away u² from both sides: v² - u² = 2as. Then divide "
    "both sides by 2a: (v² - u²)/(2a) = s.",
    ("T = 2π√(l/g)", "l"): "Divide both sides by 2π: T/(2π) = √(l/g). Square both "
    "sides: T²/(4π²) = l/g. Then multiply both sides by g: gT²/(4π²) = l.",
    ("T = 2π√(l/g)", "g"): "Divide both sides by 2π and square: T²/(4π²) = l/g. Flip "
    "both sides: 4π²/T² = g/l. Then multiply both sides by l: 4π²l/T² = g.",
    ("y = (2x + 1)/(x - 3)", "x"): "Multiply both sides by (x - 3): y(x - 3) = 2x + 1. "
    "Expand: xy - 3y = 2x + 1. Collect the x terms: xy - 2x = 3y + 1. Factorise: "
    "x(y - 2) = 3y + 1. Divide by (y - 2).",
    ("y = (x + 2)/(x - 1)", "x"): "Multiply both sides by (x - 1): y(x - 1) = x + 2. "
    "Expand: xy - y = x + 2. Collect the x terms: xy - x = y + 2. Factorise: "
    "x(y - 1) = y + 2. Divide by (y - 1).",
    ("a = (b - c)/(b + c)", "b"): "Multiply both sides by (b + c): a(b + c) = b - c. "
    "Expand: ab + ac = b - c. Collect the b terms on one side: ac + c = b - ab. "
    "Factorise: c(1 + a) = b(1 - a). Divide by (1 - a).",
    ("1/f = 1/u + 1/v", "v"): "Take away 1/u from both sides: 1/f - 1/u = 1/v. "
    "Combine the fractions: (u - f)/(uf) = 1/v. Then flip both sides.",
    ("1/f = 1/u + 1/v", "u"): "Take away 1/v from both sides: 1/f - 1/v = 1/u. "
    "Combine the fractions: (v - f)/(vf) = 1/u. Then flip both sides.",
    ("A = P(1 + r/100)", "r"): "Divide both sides by P: A/P = 1 + r/100. Take away 1: "
    "(A - P)/P = r/100. Then multiply both sides by 100.",
    ("S = n(a + l)/2", "l"): "Multiply both sides by 2: 2S = n(a + l). Divide by n: "
    "2S/n = a + l. Then take away a.",
    ("V = ⅓πr²h", "r"): "Multiply both sides by 3: 3V = πr²h. Divide by πh: "
    "3V/(πh) = r². Then square-root both sides.",
    ("E = ½mv²", "v"): "Multiply both sides by 2: 2E = mv². Divide by m: 2E/m = v². "
    "Then square-root both sides.",
    ("x = √((y + a)/b)", "y"): "Square both sides: x² = (y + a)/b. Multiply by b: "
    "bx² = y + a. Then take away a.",
    ("P = k(m - n)/m", "m"): "Multiply both sides by m: Pm = k(m - n). Expand: "
    "Pm = km - kn. Collect the m terms on one side: kn = km - Pm. Factorise: "
    "kn = m(k - P). Divide by (k - P).",
    ("a = b + cd²", "d"): "Take away b: a - b = cd². Divide by c: (a - b)/c = d². "
    "Then square-root both sides.",
    ("A = πr(r + 2h)", "h"): "Expand: A = πr² + 2πrh. Take away πr²: "
    "A - πr² = 2πrh. Then divide both sides by 2πr.",
    ("3x - y = xy + 2", "x"): "Collect the x terms on the left: 3x - xy = y + 2. "
    "Factorise: x(3 - y) = y + 2. Divide by (3 - y).",
}


def _advanced_steps(formula: str, letter: str) -> str:
    if (formula, letter) in ADVANCED_STEPS:
        return ADVANCED_STEPS[(formula, letter)]

    a, b, c = re.match(r"y = \((\d*)x \+ (\d+)\)/\(x - (\d+)\)", formula).groups()
    ax = f"{a}x" if a else "x"
    cy = f"{c}y" if c != "1" else "y"
    return (
        f"Multiply both sides by (x - {c}): y(x - {c}) = {ax} + {b}. Expand: "
        f"xy - {cy} = {ax} + {b}. Collect the x terms: xy - {ax} = {cy} + {b}. "
        f"Factorise: x(y - {a or 1}) = {cy} + {b}. Divide by (y - {a or 1})."
    )


def _fraction_formula(rng: random.Random) -> tuple[str, str, str, list[str]]:
    """y = (ax + b)/(x - c), made with x as the subject: x = (cy + b)/(y - a)."""

    a, b, c = rng.randint(1, 6), rng.randint(1, 9), rng.randint(1, 9)

    while b == c:
        c = rng.randint(1, 9)

    def k(coeff: int, letter: str) -> str:
        return letter if coeff == 1 else f"{coeff}{letter}"

    return (
        f"y = ({k(a, 'x')} + {b})/(x - {c})",
        "x",
        f"x = ({k(c, 'y')} + {b})/(y - {a})",
        [
            f"x = ({k(c, 'y')} - {b})/(y - {a})",
            f"x = ({k(c, 'y')} + {b})/({a} - y)",
            f"x = ({k(b, 'y')} + {c})/(y - {a})",
        ],
    )


def change_of_subject_advanced(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.7:
        if rng.random() < 0.4:
            formula, letter, answer, wrong = _fraction_formula(rng)
        else:
            formula, letter, answer, wrong = rng.choice(ADVANCED[: 6 + int(level * 18)])
        return Problem(
            f"Make {letter} the subject of {formula}.",
            answer,
            [
                simple(
                    f"The subject is the letter on its own. Steps: {_advanced_steps(formula, letter)}"
                ),
                (
                    "Clear fractions and roots first (multiply out, square both sides), then "
                    f"collect the terms containing {letter} on one side."
                ),
                f"Factorise if {letter} appears more than once, then divide: {answer}.",
            ],
            distractors=wrong,
            title="Changing the subject",
        )

    kind = rng.choice(["vu", "lens", "energy", "frac"])

    if kind == "vu":
        u, a, s = r(0, 10), r(1, 5), r(2, 20)
        v2 = u * u + 2 * a * s

        while math.isqrt(v2) ** 2 != v2:
            u, a, s = r(0, 10), r(1, 5), r(2, 20)
            v2 = u * u + 2 * a * s

        v = math.isqrt(v2)
        return Problem(
            f"Using v² = u² + 2as, find s when v = {v}, u = {u} and a = {a}.",
            s,
            [
                simple(
                    "First rearrange to get s on its own: take away u² from both sides, then divide "
                    "by 2a. Then put the numbers in."
                ),
                "s = (v² - u²)/(2a).",
                f"s = ({v * v} - {u * u}) ÷ {2 * a} = {s}.",
            ],
            title="Rearrange, then substitute",
        )

    if kind == "lens":
        while True:
            f, u = r(2, 20), r(3, 40)

            if u > f and (u * f) % (u - f) == 0:
                break

        v = u * f // (u - f)
        return Problem(
            f"Using 1/f = 1/u + 1/v, find v when f = {f} and u = {u}.",
            v,
            [
                simple(
                    "First rearrange to get v on its own: take away 1/u, combine the fractions, then "
                    "flip both sides. Then put the numbers in."
                ),
                "v = uf/(u - f).",
                f"v = {u} × {f} ÷ ({u} - {f}) = {u * f} ÷ {u - f} = {v}.",
            ],
            title="Rearrange, then substitute",
        )

    if kind == "energy":
        m, v = r(1, 10) * 2, r(1, 12)
        e = m * v * v // 2
        return Problem(
            f"Using E = ½mv², find v when E = {e} and m = {m}. (v is positive.)",
            v,
            [
                simple(
                    "First rearrange to get v on its own: multiply by 2, divide by m, then take the "
                    "square root. Then put the numbers in."
                ),
                "v = √(2E/m).",
                f"v = √(2 × {e} ÷ {m}) = √{v * v} = {v}.",
            ],
            title="Rearrange, then substitute",
        )

    while True:
        y = r(-5, 8)

        if y != 2 and (3 * y + 1) % (y - 2) == 0:
            break

    x = (3 * y + 1) // (y - 2)
    return Problem(
        f"Using y = (2x + 1)/(x - 3), find x when y = {y}.",
        x,
        [
            simple(
                "First rearrange to get x on its own: multiply by (x - 3), expand, collect the x "
                "terms, factorise, then divide by (y - 2). Then put the numbers in."
            ),
            "x = (3y + 1)/(y - 2).",
            f"x = (3 × {_p(y)} + 1) ÷ ({_p(y)} - 2) = {3 * y + 1} ÷ {y - 2} = {x}.",
        ],
        title="Rearrange, then substitute",
    )


# ------------------------------------------------------------- quadratics


def _roots_text(a: Fraction, b: Fraction) -> str:
    """Roots in a fixed order: smaller first."""

    low, high = sorted([Fraction(a), Fraction(b)])
    return f"{frac(low)} and {frac(high)}"


def _quad(a: int, b: int, c: int, x: str = "x") -> str:
    return linear([(a, f"{x}²"), (b, x), (c, "")])


def _root_wrong(p: Fraction, q: Fraction) -> list[str]:
    options = [
        _roots_text(-p, -q),
        _roots_text(p, -q) if p != -q else _roots_text(p + 1, q),
        _roots_text(-p, q) if -p != q else _roots_text(p, q + 1),
        _roots_text(p * 2, q),
        _roots_text(p + 1, q - 1),
        _roots_text(p, q + 2),
        _roots_text(p - 2, q),
    ]
    out: list[str] = []
    right = _roots_text(p, q)

    for option in options:
        if option != right and option not in out:
            out.append(option)

    return out[:3]


def quadratic_factorisation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind in (0, 1):
        p = r(1, 9) * (1 if kind == 0 else rng.choice([1, -1]))
        q = r(1, 9) * (1 if kind == 0 else rng.choice([1, -1]))

        while p == q:
            q = r(1, 9) * rng.choice([1, -1])

        b, c = -(p + q), p * q
        return Problem(
            f"Solve {_quad(1, b, c)} = 0. What are the roots?",
            _roots_text(p, q),
            [
                simple(
                    "If two brackets multiply to 0, one of them must be 0. So factorise, then set "
                    "each bracket equal to 0."
                ),
                f"Two numbers that multiply to {c} and add to {b}: {-p} and {-q}.",
                f"(x {'-' if p > 0 else '+'} {abs(p)})(x {'-' if q > 0 else '+'} {abs(q)}) = 0.",
                f"x = {p} or x = {q}.",
            ],
            distractors=_root_wrong(Fraction(p), Fraction(q)),
            title="Solving by factorising",
        )

    if kind == 2:
        a, k = r(2, 6), r(1, 9) * rng.choice([1, -1])
        return Problem(
            f"Solve {a}x² = {linear([(a * k, 'x')])}. What are the roots?",
            _roots_text(0, k),
            [
                simple(
                    "Make one side 0, then factorise. Both terms contain x, so x is a common factor."
                ),
                f"Bring everything to one side: {a}x² {'-' if k > 0 else '+'} {abs(a * k)}x = 0.",
                f"Factorise: {a}x(x {'-' if k > 0 else '+'} {abs(k)}) = 0.",
                f"x = 0 or x = {k}. (Never divide by x: you would lose x = 0.)",
            ],
            distractors=[
                f"{k} only",
                _roots_text(0, -k),
                _roots_text(0, Fraction(k, a)) if a != 1 else _roots_text(1, k),
            ],
            title="A missing number term",
        )

    while True:
        m, n = r(2, 4), r(1, 5) * rng.choice([1, -1])
        s = r(1, 6) * rng.choice([1, -1])

        if math.gcd(m, abs(n)) == 1:
            break

    # (m x + n)(x + s) = 0
    a, b, c = m, m * s + n, n * s
    p, q = Fraction(-n, m), Fraction(-s)
    return Problem(
        f"Solve {_quad(a, b, c)} = 0. What are the roots?",
        _roots_text(p, q),
        [
            simple(
                f"Factorise with the a × c method: a × c = {a} × {_p(c)} = {a * c}. Find two "
                f"numbers that multiply to {a * c} and add to {b}: {m * s} and {n}. Split the "
                "middle term and group."
            ),
            f"Factorise: ({linear([(m, 'x'), (n, '')])})({linear([(1, 'x'), (s, '')])}) = 0.",
            f"x = {frac(p)} or x = {frac(q)}.",
        ],
        distractors=_root_wrong(p, q),
        title="Leading coefficient",
    )


def completing_the_square(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        h, c = r(1, 10), r(-9, 9)
        sign = rng.choice(["+", "-"])
        return Problem(
            f"What number must be added to both sides of x² {sign} {2 * h}x = {c} to "
            "complete the square?",
            h * h,
            [
                simple(
                    "x² + 2hx + h² = (x + h)², a perfect square. So the number to add is (half the "
                    "number in front of x)²."
                ),
                f"Half of {2 * h} is {h}.",
                f"Add {h}² = {h * h}.",
            ],
            title="The number to add",
        )

    if kind == 1:
        h, c = r(1, 8) * rng.choice([1, -1]), r(-15, 15)
        k = h * h - c
        sign = "-" if h > 0 else "+"
        return Problem(
            f"{_quad(1, -2 * h, c)} = 0 is rewritten as (x {sign} {abs(h)})² = k. What is k?",
            k,
            [
                simple(
                    "Expand the bracket to see what it gives, then adjust the number term so both "
                    "sides match."
                ),
                f"(x {sign} {abs(h)})² = {_quad(1, -2 * h, h * h)}.",
                (
                    f"So {_quad(1, -2 * h, c)} = (x {sign} {abs(h)})² - {h * h} "
                    f"{'+' if c >= 0 else '-'} {abs(c)}."
                ),
                f"(x {sign} {abs(h)})² = {h * h} - {_p(c)} = {k}.",
            ],
            title="Writing in completed-square form",
        )

    if kind == 2:
        h, root = r(-6, 6), r(1, 9)
        sign = "+" if h >= 0 else "-"
        return Problem(
            f"Solve (x {sign} {abs(h)})² = {root * root}. What are the roots?",
            _roots_text(-h + root, -h - root),
            [
                simple(
                    f"A number has two square roots, one positive and one negative: "
                    f"{root}² = {root * root} and (-{root})² = {root * root}. So use ±."
                ),
                f"Take square roots: x {sign} {abs(h)} = ±{root}.",
                f"x = {-h} + {root} = {-h + root} or x = {-h} - {root} = {-h - root}.",
            ],
            distractors=_root_wrong(Fraction(-h + root), Fraction(-h - root)),
            title="Square roots of both sides",
        )

    h = r(1, 6) * rng.choice([1, -1])
    d = rng.choice([2, 3, 5, 6, 7, 10, 11])
    c = h * h - d
    answer = f"x = {-h} ± √{d}"
    return Problem(
        f"Solve {_quad(1, 2 * h, c)} = 0 by completing the square.",
        answer,
        [
            simple(
                "Completing the square: move the number term to the right, add (half the x "
                "number)² to both sides, write the left as a bracket squared, then square-root "
                "both sides with ±."
            ),
            f"x² {'+' if h > 0 else '-'} {abs(2 * h)}x = {-c}.",
            f"Add {h * h}: (x {'+' if h > 0 else '-'} {abs(h)})² = {-c} + {h * h} = {d}.",
            f"x {'+' if h > 0 else '-'} {abs(h)} = ±√{d}, so {answer}.",
        ],
        distractors=[
            f"x = {h} ± √{d}",
            f"x = {-h} ± {d}",
            f"x = {-h} ± √{d + 2 * h * h}"
            if d + 2 * h * h != d
            else f"x = {-h} ± √{d + 1}",
        ],
        title="Irrational roots",
    )


def quadratic_formula(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a, b, c = r(1, 5), r(-9, 9), r(-9, 9)
        disc = b * b - 4 * a * c
        return Problem(
            f"For {_quad(a, b, c)} = 0, what is the value of b² - 4ac?",
            disc,
            [
                simple(
                    "Read off a (the number in front of x²), b (in front of x) and c (on its own), "
                    "keeping their signs. Use brackets around negative numbers."
                ),
                f"a = {a}, b = {b}, c = {c}.",
                f"b² - 4ac = {b * b} - 4 × {a} × {_p(c)} = {disc}.",
            ],
            title="The discriminant",
        )

    if kind == 1:
        a, b, c = r(1, 4), r(-8, 8), r(-9, 9)
        disc = b * b - 4 * a * c
        count = 2 if disc > 0 else 1 if disc == 0 else 0
        return Problem(
            f"How many real roots does {_quad(a, b, c)} = 0 have?",
            count,
            [
                simple(
                    "The discriminant b² - 4ac tells you how many roots: positive means 2, zero "
                    "means 1 (repeated), negative means none."
                ),
                f"b² - 4ac = {b * b} - {_p(4 * a * c)} = {disc}.",
                {
                    2: "It is positive, so there are 2 real roots.",
                    1: "It is zero, so there is 1 (repeated) root.",
                    0: "It is negative, so there are no real roots.",
                }[count],
            ],
            title="How many roots?",
        )

    if kind in (2, 3):
        h = r(1, 6) * rng.choice([1, -1])
        d = rng.choice([2, 3, 5, 6, 7, 10, 11, 13])
        c = h * h - d
        answer = f"x = {h} ± √{d}"
        return Problem(
            f"Use the formula to solve {_quad(1, -2 * h, c)} = 0.",
            answer,
            [
                simple(
                    "The quadratic formula: x = (-b ± √(b² - 4ac)) / (2a). Work out b² - 4ac first."
                ),
                f"a = 1, b = {-2 * h}, c = {c}.",
                f"b² - 4ac = {4 * h * h} - 4 × {_p(c)} = {4 * d} = 4 × {d}.",
                f"x = ({2 * h} ± 2√{d}) ÷ 2 = {h} ± √{d}.",
            ],
            distractors=[f"x = {-h} ± √{d}", f"x = {h} ± {d}", f"x = {h} ± 2√{d}"],
            title="Using the formula",
        )

    # Equal roots need k² = 4ac; choosing a and c as squares keeps k whole.
    k = r(1, 6)
    a = rng.choice([1, 4, 9, 16, 25])
    c = k * k
    kk = 2 * math.isqrt(a) * k
    return Problem(
        f"Find the positive value of k for which {a if a > 1 else ''}x² + kx + {c} = 0 has "
        "equal roots.",
        kk,
        [
            simple(
                "Equal roots happen when the part under the square root in the formula is 0."
            ),
            "Equal roots: b² - 4ac = 0.",
            f"k² = 4 × {a} × {c} = {4 * a * c}, so k = {kk}.",
        ],
        title="Equal roots",
    )


def forming_quadratics(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind in (0, 1):
        p = r(1, 9) * (1 if kind == 0 else rng.choice([1, -1]))
        q = r(1, 9) * (1 if kind == 0 else rng.choice([1, -1]))

        while q == p:
            q = r(1, 9) * rng.choice([1, -1])

        s, prod = p + q, p * q
        answer = f"{_quad(1, -s, prod)} = 0"
        wrong = [
            f"{_quad(1, s, prod)} = 0",
            f"{_quad(1, -s, -prod)} = 0",
            f"{_quad(1, s, -prod)} = 0",
        ]
        return Problem(
            f"Which equation has roots {p} and {q}?",
            answer,
            [
                simple(
                    f"Roots {p} and {q} come from (x - {_p(p)})(x - {_p(q)}) = 0. Expanding always "
                    "gives this pattern:"
                ),
                "x² - (sum of roots)x + (product of roots) = 0.",
                f"Sum = {s}, product = {prod}: {answer}.",
            ],
            distractors=[w for w in wrong if w != answer][:3],
            title="From roots to equation",
        )

    if kind == 2:
        a, b, c = r(2, 6), r(-9, 9), r(-12, 12)

        while c == 0:
            c = r(-12, 12)

        which = rng.choice(["sum", "product"])
        value = Fraction(-b, a) if which == "sum" else Fraction(c, a)
        return Problem(
            f"What is the {which} of the roots of {_quad(a, b, c)} = 0? Give a fraction "
            "or whole number.",
            frac(value),
            [
                simple(
                    f"Read off a = {a}, b = {b}, c = {c}. Then use the rules below."
                ),
                "Sum of roots = -b/a; product of roots = c/a.",
                f"{which.capitalize()} = {frac(value)}.",
            ],
            title="Sum and product of roots",
        )

    n = r(2, 5)
    m = r(1, n - 1) * rng.choice([1, -1])

    while math.gcd(abs(m), n) != 1:
        m = r(1, n - 1) * rng.choice([1, -1])

    q = r(1, 6) * rng.choice([1, -1])
    # roots m/n and q: (n x - m)(x - q) = 0
    a, b, c = n, -(n * q + m), m * q
    answer = f"{_quad(a, b, c)} = 0"
    wrong = [
        f"{_quad(a, -b, c)} = 0",
        f"{_quad(a, b, -c)} = 0",
        f"{_quad(a, -b, -c)} = 0",
    ]
    return Problem(
        f"Which equation has roots {frac(Fraction(m, n))} and {q}?",
        answer,
        [
            simple(
                "Each root r gives a bracket (x - r). Multiplying through clears the fraction."
            ),
            f"(x - {_p(frac(Fraction(m, n)))})(x - {_p(q)}) = 0; multiply by {n} to clear the fraction.",
            f"({linear([(n, 'x'), (-m, '')])})({linear([(1, 'x'), (-q, '')])}) = 0, which is {answer}.",
        ],
        distractors=[w for w in wrong if w != answer][:3],
        title="Fractional roots",
    )


def quadratic_graphs(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        k = r(1, 10)
        answer = f"x = {k} and x = -{k}"
        return Problem(
            f"Where does the graph of y = x² - {k * k} cross the x-axis?",
            answer,
            [
                simple(
                    "The graph crosses the x-axis where y = 0. Put y = 0 and solve."
                ),
                f"Set y = 0: x² = {k * k}.",
                f"x = ±{k}.",
            ],
            distractors=[
                f"x = {k * k} and x = -{k * k}",
                f"x = {k} only",
                f"x = 0 and x = {k}",
            ],
            title="Crossing the x-axis",
        )

    if kind == 1:
        a, h, c = r(1, 3), r(-6, 6), r(-9, 9)

        while h == 0:
            h = r(-6, 6)

        b = -2 * a * h
        answer = f"x = {h}"
        return Problem(
            f"What is the equation of the line of symmetry of y = {_quad(a, b, c)}?",
            answer,
            [
                simple(
                    f"The parabola is the same on both sides of a vertical line. Read off a = {a} and "
                    f"b = {b}."
                ),
                "The line of symmetry is x = -b/(2a).",
                f"x = -({b}) ÷ {2 * a} = {h}.",
            ],
            distractors=[f"x = {-h}", f"y = {h}", f"x = {b}"],
            title="Line of symmetry",
        )

    if kind in (2, 3):
        h, k = r(-6, 6), r(-9, 9)
        a = 1 if kind == 2 else rng.choice([2, 3])
        b, c = -2 * a * h, a * h * h + k
        return Problem(
            f"What is the minimum value of y = {_quad(a, b, c)}?",
            k,
            [
                simple(
                    "The lowest point is on the line of symmetry, x = -b/(2a). Find that x, then put "
                    "it into the equation to get y."
                ),
                f"The minimum is at x = -b/(2a) = {h}.",
                (
                    f"y = {a if a > 1 else ''}({h})²"
                    + (f" {'+' if b >= 0 else '-'} {abs(b)} × {_p(h)}" if b else "")
                    + (f" {'+' if c >= 0 else '-'} {abs(c)}" if c else "")
                    + f" = {k}."
                ),
            ],
            title="Minimum value",
        )

    a = r(1, 4) * rng.choice([1, -1])
    b, c = r(-6, 6), r(-9, 9)
    answer = "Maximum" if a < 0 else "Minimum"
    return Problem(
        f"Does the graph of y = {_quad(a, b, c)} have a maximum or a minimum point?",
        answer,
        [
            simple(
                "Look at the number in front of x². Positive: U-shape with a lowest point. "
                "Negative: upside-down U with a highest point."
            ),
            f"The coefficient of x² is {a}.",
            "Negative: the curve opens downwards, so it has a maximum."
            if a < 0
            else "Positive: the curve opens upwards, so it has a minimum.",
        ],
        distractors=["Minimum" if a < 0 else "Maximum", "Both", "Neither"],
        title="Maximum or minimum?",
    )


def quadratic_applications(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        s, k = r(2, 12), r(1, 5)
        area = (s + k) ** 2
        return Problem(
            f"A square's side is increased by {k} cm, and its area becomes {area} cm². "
            "What was the original side, in cm?",
            s,
            [
                simple(
                    f"Let the original side be s. The new side is s + {k}, and area = side × side."
                ),
                f"(s + {k})² = {area}, so s + {k} = {s + k}.",
                f"s = {s} cm.",
            ],
            shown=f"{s} cm",
            title="A growing square",
        )

    if kind == 1:
        w, d = r(2, 15), r(1, 8)
        area = w * (w + d)
        return Problem(
            f"A rectangle has length {d} m more than its width and area {area} m². What "
            "is its width, in m?",
            w,
            [
                simple(
                    f"Let the width be w. The length is w + {d}, and area = length × width. A width "
                    "cannot be negative."
                ),
                f"w(w + {d}) = {area}, so w² + {d}w - {area} = 0.",
                f"(w - {w})(w + {w + d}) = 0, and the width must be positive: w = {w}.",
            ],
            shown=f"{w} m",
            title="Rectangle problems",
        )

    if kind == 2:
        n = r(3, 15)
        return Problem(
            f"The sum of a positive number and its square is {n + n * n}. What is the number?",
            n,
            [
                simple(
                    "Let the number be n. Its square is n². Write the sum as an equation and make one "
                    "side 0."
                ),
                f"n² + n - {n + n * n} = 0.",
                f"(n - {n})(n + {n + 1}) = 0, and n is positive, so n = {n}.",
            ],
            title="Number problems",
        )

    if kind == 3:
        u = rng.choice([10, 15, 20, 25, 30, 40])
        t = Fraction(u, 5)
        return Problem(
            f"A ball's height is h = {u}t - 5t² metres after t seconds. After how many "
            "seconds does it land (h = 0, t > 0)?",
            dstr(t),
            [
                simple(
                    "The ball is on the ground when h = 0. Both terms contain t, so take out 5t as a "
                    "common factor. t = 0 is when it was thrown."
                ),
                f"5t({dstr(t)} - t) = 0 → t = 0 or t = {dstr(t)}.",
                f"It lands after {dstr(t)} s.",
            ],
            shown=f"{dstr(t)} s",
            title="Projectiles",
        )

    a, b = r(3, 12), r(3, 12)

    while a == b:
        b = r(3, 12)

    big, small = max(a, b), min(a, b)
    return Problem(
        f"Two positive numbers differ by {big - small}, and their product is {big * small}. "
        "What is the larger number?",
        big,
        [
            simple(
                f"If the smaller number is n, the larger is n + {big - small}. Multiply them, make "
                "one side 0 and solve. The numbers are positive."
            ),
            f"Let the smaller be n: n(n + {big - small}) = {big * small}.",
            f"{_quad(1, big - small, -big * small, 'n')} = 0 → (n - {small})(n + {big}) = 0.",
            f"n = {small}, so the larger is {big}.",
        ],
        title="Product and difference",
    )


GENERATORS = {
    "sss1_bases_fractions": _wrap(bases_fractions, "Fractions in other bases"),
    "sss1_unknown_base": _wrap(unknown_base, "Unknown base"),
    "sss1_modular_arithmetic": _wrap(modular_arithmetic, "Modular arithmetic"),
    "sss1_modular_applications": _wrap(modular_applications, "Modular arithmetic"),
    "sss1_laws_of_indices": _wrap(laws_of_indices, "Indices"),
    "sss1_indicial_equations": _wrap(indicial_equations, "Indicial equations"),
    "sss1_logarithms": _wrap(logarithms, "Logarithms"),
    "sss1_laws_of_logarithms": _wrap(laws_of_logarithms, "Laws of logarithms"),
    "sss1_log_calculations": _wrap(log_calculations, "Logarithm tables"),
    "sss1_change_of_subject_advanced": _wrap(
        change_of_subject_advanced, "Change of subject"
    ),
    "sss1_quadratic_factorisation": _wrap(
        quadratic_factorisation, "Quadratic equations"
    ),
    "sss1_completing_the_square": _wrap(completing_the_square, "Completing the square"),
    "sss1_quadratic_formula": _wrap(quadratic_formula, "Quadratic formula"),
    "sss1_forming_quadratics": _wrap(forming_quadratics, "Forming quadratics"),
    "sss1_quadratic_graphs": _wrap(quadratic_graphs, "Quadratic graphs"),
    "sss1_quadratic_applications": _wrap(quadratic_applications, "Quadratic problems"),
}
