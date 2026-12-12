"""Generated examples and questions: JSS1 number topics."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import (
    Extra,
    both,
    commas,
    dstr,
    frac,
    levels,
    pick_distinct,
    ranged,
    simple,
    spread,
    sup,
    words,
    worked,
)

PLACE_NAMES = [
    "ones",
    "tens",
    "hundreds",
    "thousands",
    "ten thousands",
    "hundred thousands",
    "millions",
    "ten millions",
    "hundred millions",
    "billions",
    "ten billions",
    "hundred billions",
]


def _number_with_digit(rng: random.Random, digits: int) -> int:
    first = rng.randint(1, 9)
    rest = [rng.randint(0, 9) for _ in range(digits - 1)]
    return int(str(first) + "".join(map(str, rest)))


GROUP_NAMES = ["", "thousand", "million", "billion", "trillion"]


def _group_readings(groups: list[str]) -> list[str]:
    """One step per non-zero group: '918 thousand: nine hundred and eighteen
    thousand.'"""

    lines = []

    for index, group in enumerate(groups):
        name = GROUP_NAMES[len(groups) - 1 - index]
        value = int(group)

        if value == 0:
            continue

        said = words(value) + (f" {name}" if name else "")
        label = f"The {name}s group" if name else "The units group"
        lines.append(f"{label} is {group}. Say it as: {said}.")

    return lines


def _figures_working(n: int) -> list[str]:
    """Working for writing a number given in words as figures."""

    groups = commas(n).split(",")
    names = [GROUP_NAMES[len(groups) - 1 - index] for index in range(len(groups))]
    parts = []

    for name, group in zip(names, groups, strict=True):
        value = int(group)
        label = f"{name}s" if name else "units"
        said = words(value) if value else "nothing"
        parts.append(f"{label}: {said} = {group}")

    return [
        both(
            "Big numbers are said in groups of three digits. Find each group in "
            "the words, from the biggest: " + "; ".join(parts) + ".",
            "Read off each group: " + "; ".join(parts) + ".",
        ),
        both(
            "Every group after the first must have exactly three digits, so "
            "fill gaps with zeros. Put the groups side by side: "
            + " | ".join(groups)
            + ".",
            "Write the groups side by side, three digits each after the first: "
            + " | ".join(groups)
            + ".",
        ),
        f"Without the separators, that is {n}.",
    ]


def _place_working(text: str, position: int) -> list[str]:
    """Working for naming the place of one digit in a number."""

    digit = text[position]
    place = len(text) - 1 - position
    after = text[position + 1 :]
    return [
        both(
            "Places are named from the right: ones, tens, hundreds, thousands, "
            "ten thousands, hundred thousands, millions, and so on.",
            "Count places from the right, starting at ones.",
        ),
        (
            f"The {digit} has {len(after)} digit{'s' if len(after) != 1 else ''} "
            f"after it ({after or 'none'}), so it is in place {place + 1}, counting "
            f"from the right (place 1 is the ones)."
        ),
        f"Place {place + 1} from the right is the {PLACE_NAMES[place]} place.",
    ]


def _named_digit(text: str, position: int, low: int, high: int) -> tuple[str, int]:
    """Make the digit at (or near) ``position`` one a question can name.

    Learners read "digit number 9" as "the digit 9", so questions name the
    digit itself ("the 5"), which only works if it appears once and is not 0.
    The nearest such position between ``low`` and ``high`` is used. If there is
    none, the digit at ``position`` is changed to one the number lacks. No
    random numbers are drawn, so the rest of the generator is unchanged.
    """

    for spot in sorted(range(low, high + 1), key=lambda p: (abs(p - position), p)):
        if text[spot] != "0" and text.count(text[spot]) == 1:
            return text, spot

    others = text[:position] + text[position + 1 :]
    missing = [d for d in "123456789" if d not in others]

    if not missing:
        raise ValueError(f"No digit can be named uniquely in {text}")

    return text[:position] + missing[0] + text[position + 1 :], position


def large_numbers(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)

    for index, digits in enumerate((6, 7, 8, 9, 10, 10, 11, 12)):
        n = _number_with_digit(rng, digits)

        if index % 2 == 0:
            groups = commas(n).split(",")
            x.example(
                "Writing a number in words",
                worked(
                    f"Write {commas(n)} in words.",
                    [
                        both(
                            "Split the digits into groups of three, starting from "
                            "the right. The commas already do this: "
                            + " | ".join(groups)
                            + ".",
                            "The commas split it into groups of three: "
                            + " | ".join(groups)
                            + ".",
                        ),
                        simple(
                            "Name each group. From the right, the groups are "
                            "units, thousands, millions, billions, trillions."
                        ),
                        *_group_readings(groups),
                        both(
                            "Put the parts together, from left to right. Do not "
                            "say anything for a group that is all zeros.",
                            "Put the parts together, from left to right.",
                        ),
                    ],
                    words(n) + ".",
                ),
                ed[index],
            )
        else:
            text = str(n)
            position = rng.randint(1, len(text) - 1)
            digit = text[position]

            while digit == "0":
                position = rng.randint(1, len(text) - 1)
                digit = text[position]

            text, position = _named_digit(text, position, 1, len(text) - 1)
            n = int(text)
            digit = text[position]
            place = len(text) - 1 - position
            value = int(digit) * 10**place
            x.example(
                "The value of a digit",
                worked(
                    f"In {commas(n)}, what is the value of the digit {digit}?",
                    [
                        simple(
                            "Each place is worth ten times the place on its right. "
                            "Name the places from the right: ones, tens, hundreds, "
                            "thousands, and so on."
                        ),
                        (
                            f"Counting from the right, that {digit} is in the "
                            f"{PLACE_NAMES[place]} place."
                        ),
                        (
                            f"So it stands for {digit} {PLACE_NAMES[place]}. "
                            f"Its value is {digit} × {commas(10**place)} = "
                            f"{commas(value)}."
                        ),
                    ],
                    f"{commas(value)} ({words(value)}).",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.9)

    # Words to figures.
    for index in range(3):
        n = _number_with_digit(rng, 7 + 2 * index)
        x.short(
            f"Write '{words(n)}' in figures. Give the number without commas.",
            n,
            qd[index],
            _figures_working(n),
        )

    # Place names.
    for index in range(3):
        n = _number_with_digit(rng, 9 + index)
        text, position = _named_digit(
            str(n), rng.randint(0, len(str(n)) - 2), 0, len(str(n)) - 2
        )
        n = int(text)
        place = len(text) - 1 - position
        wrong = [
            PLACE_NAMES[p]
            for p in (place - 1, place + 1, place + 3, place - 3)
            if 0 <= p < len(PLACE_NAMES)
        ]
        x.choice(
            f"In {commas(n)}, which place is the digit {text[position]} in?",
            PLACE_NAMES[place],
            wrong,
            qd[3 + index],
            rng,
            _place_working(text, position),
        )

    # Comparing.
    for index in range(3):
        a = _number_with_digit(rng, 9 + index)
        text = list(str(a))
        spot = rng.randint(2, len(text) - 1)
        text[spot] = str((int(text[spot]) + rng.randint(1, 8)) % 10)
        b = int("".join(text))
        bigger = max(a, b)
        first_diff = next(i for i, (p, q) in enumerate(zip(str(a), str(b))) if p != q)
        x.choice(
            f"Which is greater: {commas(a)} or {commas(b)}?",
            commas(bigger),
            [commas(min(a, b))],
            qd[6 + index],
            rng,
            [
                both(
                    "Both numbers have the same number of digits, so compare "
                    "them digit by digit from the left.",
                    "Same number of digits: compare from the left.",
                ),
                (
                    f"The first {first_diff} digits are the same. Digit number "
                    f"{first_diff + 1} is {str(a)[first_diff]} in {commas(a)} and "
                    f"{str(b)[first_diff]} in {commas(b)}."
                ),
                (
                    f"{max(str(a)[first_diff], str(b)[first_diff])} is bigger, so "
                    f"{commas(bigger)} is the greater number."
                ),
            ],
        )

    # Values of digits, with commas.
    for index in range(3):
        n = _number_with_digit(rng, 10 + index)
        text = str(n)
        position = rng.randint(0, 4)

        while text[position] == "0":
            position += 1

        text, position = _named_digit(text, position, 0, max(position, 4))
        n = int(text)
        place = len(text) - 1 - position
        value = int(text[position]) * 10**place
        x.short(
            f"In {commas(n)}, what is the value of the digit {text[position]}? "
            "Write it in figures, with commas.",
            commas(value),
            qd[9 + index],
            [
                *_place_working(text, position),
                (
                    f"So the {text[position]} stands for {text[position]} "
                    f"{PLACE_NAMES[place]}: {text[position]} × {commas(10**place)} "
                    f"= {commas(value)}."
                ),
            ],
        )

    return x


def _factors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def factors_multiples(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.15, 0.8)
    numbers = pick_distinct(rng, lambda: rng.choice(range(12, 97)), 8)

    for index, n in enumerate(numbers):
        if index % 2 == 0:
            pairs = [(d, n // d) for d in _factors(n) if d * d <= n]
            pair_text = ", ".join(f"{a} × {b}" for a, b in pairs)
            x.example(
                f"Factors of {n}",
                worked(
                    f"List all the factors of {n}.",
                    [
                        both(
                            "Factors come in pairs that multiply to give the "
                            f"number. Try 1, 2, 3, and so on, and see which "
                            f"divide {n} exactly.",
                            f"Find the pairs that multiply to {n}, trying 1, 2, 3, "
                            "and so on.",
                        ),
                        f"The pairs that work are: {pair_text}.",
                        simple(
                            "Stop when the number you are trying is bigger than "
                            "its partner. After that, the pairs only repeat."
                        ),
                        "Write every number from the pairs in order, smallest first.",
                    ],
                    ", ".join(map(str, _factors(n))) + ".",
                ),
                ed[index],
            )
        else:
            k = rng.randint(3, 9)
            multiple = k * rng.randint(7, 15)
            x.example(
                f"Multiples of {k}",
                worked(
                    f"Write the first five multiples of {k}, and say whether "
                    f"{multiple} is a multiple of {k}.",
                    [
                        simple(
                            f"A multiple of {k} is what you get when you multiply "
                            f"{k} by 1, 2, 3, and so on. It is like counting in "
                            f"{k}s."
                        ),
                        (
                            "The first five are "
                            + ", ".join(f"{k} × {i} = {k * i}" for i in range(1, 6))
                            + "."
                        ),
                        (
                            f"To test {multiple}, divide it by {k}: {multiple} ÷ {k}"
                            f" = {multiple // k}, with nothing left over."
                        ),
                        f"So {multiple} = {k} × {multiple // k}. It is a multiple of {k}.",
                    ],
                    ", ".join(str(k * i) for i in range(1, 6))
                    + f"; yes, {multiple} is a multiple of {k}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.85)
    count_numbers = sorted(pick_distinct(rng, lambda: rng.choice(range(12, 121)), 4))

    for index, n in enumerate(count_numbers):
        pairs = [(d, n // d) for d in _factors(n) if d * d <= n]
        factors = _factors(n)
        x.short(
            f"How many factors does {n} have?",
            len(factors),
            qd[index],
            [
                both(
                    "Factors come in pairs that multiply to give the number. Try "
                    f"1, 2, 3, and so on, and keep the ones that divide {n} exactly.",
                    f"Find the factor pairs of {n}.",
                ),
                "The pairs are: " + ", ".join(f"{a} × {b}" for a, b in pairs) + ".",
                "So the factors are " + ", ".join(map(str, factors)) + ".",
                (
                    f"Count them: there are {len(factors)}."
                    + (
                        f" ({pairs[-1][0]} × {pairs[-1][0]} counts only once.)"
                        if pairs[-1][0] == pairs[-1][1]
                        else ""
                    )
                ),
            ],
        )

    for index, level in enumerate(levels(4)):
        k = ranged(rng, level, (3, 6), (12, 19))
        m = ranged(rng, level, (4, 6), (11, 15))
        x.short(
            f"What is the {m}th multiple of {k}?",
            k * m,
            qd[4 + index],
            [
                simple(
                    f"The multiples of {k} are {k} × 1, {k} × 2, {k} × 3, and so "
                    f"on. The {m}th one is {k} × {m}."
                ),
                f"{k} × {m} = {k * m}.",
            ],
        )

    for index, k in enumerate(rng.sample([3, 4, 6, 7, 8, 9, 11, 12], 4)):
        candidates = [k * rng.randint(5, 20) + offset for offset in (0, 1, 2, 3)]
        answer = str(candidates[0])
        x.choice(
            f"Which of these is a multiple of {k}?",
            answer,
            [str(c) for c in candidates[1:]],
            qd[8 + index],
            rng,
            [
                both(
                    f"A multiple of {k} divides by {k} with nothing left over. "
                    f"Divide each number by {k}.",
                    f"Divide each by {k} and look for no remainder.",
                ),
                *[
                    (
                        f"{c} ÷ {k} = {c // k} remainder {c % k}."
                        if c % k
                        else f"{c} ÷ {k} = {c // k} exactly."
                    )
                    for c in sorted(candidates)
                ],
                f"Only {answer} leaves nothing over, so it is the multiple of {k}.",
            ],
        )

    return x


def _prime_factors(n: int) -> list[int]:
    result = []
    d = 2

    while n > 1:
        while n % d == 0:
            result.append(d)
            n //= d
        d += 1

    return result


def _division_chain(n: int) -> str:
    """'98 ÷ 2 = 49, 49 ÷ 7 = 7, 7 ÷ 7 = 1': how n breaks into primes."""

    parts = []

    for p in _prime_factors(n):
        parts.append(f"{n} ÷ {p} = {n // p}")
        n //= p

    return ", ".join(parts)


def _index_form(factors: list[int]) -> str:
    parts = []

    for p in sorted(set(factors)):
        count = factors.count(p)
        parts.append(f"{p}{sup(count)}" if count > 1 else str(p))

    return " × ".join(parts)


def _power_story(factors: list[int]) -> str:
    """'2 appears 3 times, so write 2³; 5 appears once, so write 5'."""

    parts = []

    for p in sorted(set(factors)):
        count = factors.count(p)

        if count == 1:
            parts.append(f"{p} appears once, so write {p}")
        else:
            parts.append(f"{p} appears {count} times, so write {p}{sup(count)}")

    return "; ".join(parts)


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def _smooth(n: int) -> bool:
    return not _is_prime(n) and max(_prime_factors(n)) <= 13


def prime_factorisation(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)
    numbers = pick_distinct(
        rng, lambda: rng.choice([n for n in range(24, 400) if _smooth(n)]), 8
    )

    for index, n in enumerate(sorted(numbers)):
        factors = _prime_factors(n)
        steps = []
        value = n

        for p in factors:
            steps.append(f"{value} ÷ {p} = {value // p}")
            value //= p

        x.example(
            f"Prime factors of {n}",
            worked(
                f"Write {n} as a product of prime factors, in index form.",
                [
                    simple(
                        "Divide by the smallest prime that goes in exactly. "
                        "Try 2 first, then 3, then 5, then 7, and so on."
                    ),
                    both(
                        "Keep dividing until you reach 1: " + "; ".join(steps) + ".",
                        "Divide by the smallest prime each time, until you reach "
                        "1: " + "; ".join(steps) + ".",
                    ),
                    "The primes you divided by are the prime factors: "
                    + f"{n} = "
                    + " × ".join(map(str, factors))
                    + ".",
                    both(
                        "Index form is a short way to write a prime that repeats. "
                        "Count how many times each prime appears and write that "
                        "count as a small power: " + _power_story(factors) + ".",
                        "Write repeated primes as powers: "
                        + _power_story(factors)
                        + ".",
                    )
                    if len(set(factors)) < len(factors)
                    else "No prime repeats, so no powers are needed.",
                ],
                _index_form(factors) + ".",
            ),
            ed[index],
        )

    qd = spread(12, 0.15, 0.85)
    primes = [p for p in range(2, 100) if _is_prime(p)]

    for index in range(4):
        p = rng.choice(primes[4:])
        others = [p + 1, p + 3, p - 1] if p > 3 else [4, 6, 9]
        others = [o for o in others if not _is_prime(o)] + [
            o for o in (21, 27, 33, 39, 49, 51, 57, 63, 77, 87, 91) if o != p
        ]
        rng.shuffle(others)
        checks = []

        for o in sorted(others[:3]):
            d = _prime_factors(o)[0]
            checks.append(f"{o} = {d} × {o // d}, so {o} is not prime.")

        tried = [q for q in primes if q * q <= p]
        x.choice(
            "Which of these numbers is prime?",
            str(p),
            map(str, others[:3]),
            qd[index],
            rng,
            [
                simple(
                    "A prime number has exactly two factors: 1 and itself. If a "
                    "number can be written as a smaller number times another, it "
                    "is not prime."
                ),
                *checks,
                (
                    f"{p} does not divide exactly by "
                    + ", ".join(map(str, tried))
                    + f" (the primes up to the one whose square passes {p}), so "
                    f"its only factors are 1 and {p}. It is prime."
                ),
            ],
        )

    targets = pick_distinct(
        rng, lambda: rng.choice([n for n in range(30, 500) if _smooth(n)]), 8
    )

    for index, n in enumerate(sorted(targets)):
        factors = _prime_factors(n)

        if index < 4:
            x.short(
                f"What is the largest prime factor of {n}?",
                max(factors),
                qd[4 + index],
                [
                    simple(
                        "Break the number into primes: divide by the smallest prime "
                        "that goes in exactly, again and again, until you reach 1."
                    ),
                    _division_chain(n) + ".",
                    f"So {n} = " + " × ".join(map(str, factors)) + ".",
                    f"The largest of these primes is {max(factors)}.",
                ],
            )
        else:
            correct = _index_form(factors)
            wrong = []

            for p in sorted(set(factors)):
                changed = factors + [p]
                wrong.append(_index_form(changed))
                break

            wrong.append(" × ".join(map(str, sorted(set(factors)))) + " × 1")
            other = factors[:-1] + [factors[-1] + 1]
            wrong.append(_index_form(other) if other != factors else "1 × " + correct)
            x.choice(
                f"Which is {n} written as a product of primes in index form?",
                correct,
                wrong,
                qd[4 + index],
                rng,
                [
                    simple(
                        "Divide by the smallest prime that goes in exactly, again "
                        "and again, until you reach 1."
                    ),
                    _division_chain(n) + ".",
                    f"So {n} = " + " × ".join(map(str, factors)) + ".",
                    (
                        "Write repeated primes as powers: "
                        + _power_story(factors)
                        + "."
                        if len(set(factors)) < len(factors)
                        else "No prime repeats, so no powers are needed."
                    ),
                ],
            )

    return x


def _primes_of(n: int) -> str:
    return " × ".join(map(str, _prime_factors(n)))


def _hcf_steps(numbers: list[int], lead: str | None = None) -> list:
    """Working for the HCF of two or three numbers, by prime factors."""

    named = ", ".join(map(str, numbers[:-1])) + f" and {numbers[-1]}"
    factor_lists = [_prime_factors(n) for n in numbers]
    shared = []

    for p in sorted(set(factor_lists[0])):
        count = min(factors.count(p) for factors in factor_lists)
        shared += [p] * count

    answer = math.gcd(*numbers)
    steps = [lead] if lead else []
    steps.append(
        both(
            "Break each number into primes (keep dividing by the smallest prime "
            "that goes in): "
            + "; ".join(f"{n} = {_primes_of(n)}" for n in numbers)
            + ".",
            "; ".join(f"{n} = {_primes_of(n)}" for n in numbers) + ".",
        )
    )

    if shared:
        steps.append(
            both(
                "The HCF is made of the primes that are in every list, as many "
                "times as every list has them: " + ", ".join(map(str, shared)) + ".",
                "Primes in every list: " + ", ".join(map(str, shared)) + ".",
            )
        )
        if len(shared) > 1:
            steps.append(" × ".join(map(str, shared)) + f" = {answer}.")
    else:
        steps.append("No prime is in every list, so the HCF is 1.")

    steps.append(
        "Check: "
        + ", ".join(f"{n} ÷ {answer} = {n // answer}" for n in numbers)
        + f". Each divides exactly, so the HCF of {named} is {answer}."
    )
    return steps


def _lcm_steps(numbers: list[int], lead: str | None = None) -> list:
    """Working for the LCM of two or three numbers, by prime factors."""

    named = ", ".join(map(str, numbers[:-1])) + f" and {numbers[-1]}"
    factor_lists = [_prime_factors(n) for n in numbers]
    needed = []
    reasons = []

    for p in sorted({q for factors in factor_lists for q in factors}):
        count = max(factors.count(p) for factors in factor_lists)
        needed += [p] * count
        reasons.append(f"{p} ({_times(count)})")

    answer = math.lcm(*numbers)
    steps = [lead] if lead else []
    steps += [
        both(
            "Break each number into primes: "
            + "; ".join(f"{n} = {_primes_of(n)}" for n in numbers)
            + ".",
            "; ".join(f"{n} = {_primes_of(n)}" for n in numbers) + ".",
        ),
        both(
            "The LCM needs every prime, as many times as the number that has it "
            "most: " + ", ".join(reasons) + ".",
            "Take each prime the most times it appears: " + ", ".join(reasons) + ".",
        ),
        " × ".join(map(str, needed)) + f" = {answer}.",
        "Check: "
        + ", ".join(f"{answer} ÷ {n} = {answer // n}" for n in numbers)
        + f". It divides by each, so the LCM of {named} is {answer}.",
    ]
    return steps


def hcf(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)

    def pair(level: float) -> tuple[int, int]:
        h = ranged(rng, level, (2, 5), (9, 18))
        a, b = pick_distinct(rng, lambda: ranged(rng, level, (2, 4), (5, 9)), 2)

        while math.gcd(a, b) != 1:
            a, b = pick_distinct(rng, lambda: ranged(rng, level, (2, 4), (5, 9)), 2)

        return h * a, h * b

    for index, level in enumerate(levels(8)):
        a, b = pair(level)
        h = math.gcd(a, b)

        if index < 4:
            fa = _factors(a)
            fb = _factors(b)
            common = [d for d in fa if d in fb]
            x.example(
                f"HCF of {a} and {b} by listing factors",
                worked(
                    f"Find the HCF of {a} and {b}.",
                    [
                        both(
                            f"List the factors of {a}. These are the numbers that "
                            f"divide {a} exactly: " + ", ".join(map(str, fa)) + ".",
                            f"Factors of {a}: " + ", ".join(map(str, fa)) + ".",
                        ),
                        both(
                            f"List the factors of {b} the same way: "
                            + ", ".join(map(str, fb))
                            + ".",
                            f"Factors of {b}: " + ", ".join(map(str, fb)) + ".",
                        ),
                        both(
                            "Find the numbers that are in both lists: "
                            + ", ".join(map(str, common))
                            + ". These are the common factors.",
                            "Common factors: " + ", ".join(map(str, common)) + ".",
                        ),
                        both(
                            f"Pick the biggest common factor. It is {h}.",
                            f"The highest is {h}.",
                        ),
                        (
                            f"Check: {a} ÷ {h} = {a // h} and {b} ÷ {h} = {b // h}. "
                            f"Both divide exactly, so {h} is a factor of both."
                        ),
                    ],
                    f"the HCF of {a} and {b} is {h}.",
                ),
                ed[index],
            )
        else:
            pa, pb = _prime_factors(a), _prime_factors(b)
            shared = []
            rest = list(pb)

            for p in pa:
                if p in rest:
                    shared.append(p)
                    rest.remove(p)

            if len(shared) == 1:
                match = f"Only one prime is in both lists: {shared[0]}."
                multiply = f"There is nothing else to multiply, so the HCF is {h}."
            else:
                match = (
                    "Match the primes that are in both lists, one pair at a time: "
                    + ", ".join(map(str, shared))
                    + "."
                )
                multiply = (
                    "Multiply the matched primes together: "
                    + " × ".join(map(str, shared))
                    + f" = {h}."
                )

            x.example(
                f"HCF of {a} and {b} by prime factors",
                worked(
                    f"Use prime factors to find the HCF of {a} and {b}.",
                    [
                        both(
                            f"Break {a} into primes. Keep dividing by the smallest "
                            f"prime that goes in: {_division_chain(a)}. "
                            f"So {a} = " + " × ".join(map(str, pa)) + ".",
                            f"{a} = " + " × ".join(map(str, pa)) + ".",
                        ),
                        both(
                            f"Break {b} into primes the same way: "
                            f"{_division_chain(b)}. "
                            f"So {b} = " + " × ".join(map(str, pb)) + ".",
                            f"{b} = " + " × ".join(map(str, pb)) + ".",
                        ),
                        match,
                        multiply,
                        (
                            f"Check: {a} ÷ {h} = {a // h} and {b} ÷ {h} = {b // h}. "
                            "Both divide exactly."
                        ),
                    ],
                    f"the HCF of {a} and {b} is {h}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.2, 0.9)

    for index, level in enumerate(levels(8)):
        a, b = pair(level)
        x.short(
            f"What is the HCF of {a} and {b}?",
            math.gcd(a, b),
            qd[index],
            _hcf_steps([a, b]),
        )

    for index in range(2):
        h = rng.choice([3, 4, 5, 6])
        trio = pick_distinct(rng, lambda h=h: h * rng.randint(2, 12), 3)

        while math.gcd(*trio) != h:
            trio = pick_distinct(rng, lambda h=h: h * rng.randint(2, 12), 3)

        answer = math.gcd(*trio)
        x.short(
            f"What is the HCF of {trio[0]}, {trio[1]} and {trio[2]}?",
            answer,
            qd[8 + index],
            _hcf_steps(list(trio)),
        )

    a, b = pair(0.8)
    h = math.gcd(a, b)
    x.short(
        f"Two ropes are {a} m and {b} m long. They are cut into pieces of equal "
        "length, as long as possible, with nothing left over. How long is each "
        "piece, in m?",
        h,
        qd[10],
        _hcf_steps(
            [a, b],
            simple(
                "Each piece must divide both lengths exactly, and be as long as "
                f"possible. That is the HCF of {a} and {b}."
            ),
        ),
    )
    a, b = pair(1.0)
    h = math.gcd(a, b)
    x.short(
        f"A teacher shares {a} pencils and {b} rulers equally among as many "
        "pupils as possible, with none left over. How many pupils get them?",
        h,
        qd[11],
        _hcf_steps(
            [a, b],
            simple(
                f"The number of pupils must divide both {a} and {b} exactly, and "
                "be as big as possible. That is the HCF."
            ),
        ),
    )
    return x


def _times(count: int) -> str:
    return {1: "once", 2: "twice"}.get(count, f"{count} times")


def _lcm_story(pa: list[int], pb: list[int], a: int, b: int) -> str:
    parts = []

    for p in sorted(set(pa) | set(pb)):
        ca, cb = pa.count(p), pb.count(p)

        if ca and cb:
            parts.append(
                f"{p} is in {a} {_times(ca)} and in {b} {_times(cb)}, so take it "
                f"{_times(max(ca, cb))}"
            )
        else:
            where, count = (a, ca) if ca else (b, cb)
            parts.append(f"{p} is only in {where}, so take it {_times(count)}")

    return "; ".join(parts)


def _primes_text(n: int, factors: list[int]) -> str:
    if len(factors) == 1:
        return f"{n} is already a prime"

    return f"{n} = " + " × ".join(map(str, factors))


def lcm(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)

    def pair(level: float) -> tuple[int, int]:
        return tuple(pick_distinct(rng, lambda: ranged(rng, level, (2, 6), (8, 18)), 2))

    for index, level in enumerate(levels(8)):
        a, b = pair(level)
        value = a * b // math.gcd(a, b)

        if index < 4:
            count = value // a + 1
            ma = [a * i for i in range(1, min(count, 12) + 1)]
            mb = [b * i for i in range(1, value // b + 1)]
            x.example(
                f"LCM of {a} and {b} by listing multiples",
                worked(
                    f"Find the LCM of {a} and {b}.",
                    [
                        both(
                            f"List the multiples of {a}. Count in {a}s: "
                            + ", ".join(map(str, ma))
                            + ", ...",
                            f"Multiples of {a}: " + ", ".join(map(str, ma)) + ", ...",
                        ),
                        both(
                            f"List the multiples of {b}. Count in {b}s: "
                            + ", ".join(map(str, mb))
                            + ", ...",
                            f"Multiples of {b}: " + ", ".join(map(str, mb)) + ", ...",
                        ),
                        both(
                            f"Find the first (smallest) number that is in both "
                            f"lists. It is {value}.",
                            f"The first number in both lists is {value}.",
                        ),
                        (
                            f"Check: {value} ÷ {a} = {value // a} and {value} ÷ {b} "
                            f"= {value // b}. Both divide exactly."
                        ),
                    ],
                    f"the LCM of {a} and {b} is {value}.",
                ),
                ed[index],
            )
        else:
            pa, pb = _prime_factors(a), _prime_factors(b)
            primes = sorted(set(pa) | set(pb))
            x.example(
                f"LCM of {a} and {b} by prime factors",
                worked(
                    f"Use prime factors to find the LCM of {a} and {b}.",
                    [
                        (
                            f"Break each number into primes: {_primes_text(a, pa)}"
                            f", and {_primes_text(b, pb)}."
                        ),
                        both(
                            "The LCM must contain all the primes of each number. "
                            "For each prime, count the most times it appears in "
                            "one number: " + _lcm_story(pa, pb, a, b) + ".",
                            "Take each prime the most times it appears in either "
                            "number: " + _lcm_story(pa, pb, a, b) + ".",
                        ),
                        (
                            "Multiply them together: "
                            + " × ".join(
                                str(p)
                                for p in primes
                                for _ in range(max(pa.count(p), pb.count(p)))
                            )
                            + f" = {value}."
                        ),
                        (
                            f"Check: {value} ÷ {a} = {value // a} and {value} ÷ {b} "
                            f"= {value // b}. Both divide exactly."
                        ),
                    ],
                    f"the LCM of {a} and {b} is {value}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.2, 0.9)

    for index, level in enumerate(levels(8)):
        a, b = pair(level)
        x.short(
            f"What is the LCM of {a} and {b}?",
            a * b // math.gcd(a, b),
            qd[index],
            _lcm_steps([a, b]),
        )

    for index in range(2):
        trio = pick_distinct(rng, lambda: rng.randint(2, 12), 3)
        value = math.lcm(*trio)
        x.short(
            f"What is the LCM of {trio[0]}, {trio[1]} and {trio[2]}?",
            value,
            qd[8 + index],
            _lcm_steps(list(trio)),
        )

    a, b = pick_distinct(rng, lambda: rng.choice([6, 8, 9, 10, 12, 15, 18]), 2)
    x.short(
        f"One bell rings every {a} minutes and another every {b} minutes. They "
        "ring together at 8:00 a.m. After how many minutes do they next ring "
        "together?",
        math.lcm(a, b),
        qd[10],
        _lcm_steps(
            [a, b],
            simple(
                f"They ring together again after a time that is a multiple of both "
                f"{a} and {b}. The first such time is the LCM."
            ),
        ),
    )
    a, b = pick_distinct(rng, lambda: rng.randint(4, 12), 2)
    x.short(
        f"Buns come in packs of {a} and sausages in packs of {b}. What is the "
        "smallest number of each you can buy to have equal numbers?",
        math.lcm(a, b),
        qd[11],
        _lcm_steps(
            [a, b],
            simple(
                f"Buns come {a} at a time and sausages {b} at a time, so the number "
                f"must be a multiple of both. The smallest is the LCM."
            ),
        ),
    )
    return x


def _fraction_pair(rng: random.Random, low: int = 2, high: int = 12) -> Fraction:
    d = rng.randint(low, high)
    n = rng.randint(1, d - 1)
    return Fraction(n, d)


def equivalent_fractions(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.15, 0.8)

    for index in range(8):
        f = pick_distinct(rng, lambda: _fraction_pair(rng), 1)[0]
        k = rng.randint(2, 9)

        if index % 2 == 0:
            x.example(
                "Making an equivalent fraction",
                worked(
                    f"Fill the gap: {frac(f)} = ?/{f.denominator * k}.",
                    [
                        both(
                            "Look at the bottom numbers (denominators) first. What "
                            f"was {f.denominator} multiplied by to get "
                            f"{f.denominator * k}? {f.denominator * k} ÷ "
                            f"{f.denominator} = {k}, so it was multiplied by {k}.",
                            f"The denominator was multiplied by {f.denominator * k} "
                            f"÷ {f.denominator} = {k}.",
                        ),
                        both(
                            "To keep the fraction the same size, do the same to the "
                            f"top number (numerator): {f.numerator} × {k} = "
                            f"{f.numerator * k}.",
                            f"Multiply the numerator by {k} too: {f.numerator} × {k} "
                            f"= {f.numerator * k}.",
                        ),
                    ],
                    f"{frac(f)} = {f.numerator * k}/{f.denominator * k}, so the "
                    f"missing number is {f.numerator * k}.",
                ),
                ed[index],
            )
        else:
            n, d = f.numerator * k, f.denominator * k
            g = math.gcd(n, d)
            x.example(
                "Lowest terms",
                worked(
                    f"Reduce {n}/{d} to its lowest terms.",
                    [
                        simple(
                            "A fraction is in its lowest terms when no number "
                            "except 1 divides both the top and the bottom."
                        ),
                        both(
                            f"Find the biggest number that divides both {n} and "
                            f"{d}. That is their HCF, which is {g}.",
                            f"The HCF of {n} and {d} is {g}.",
                        ),
                        (
                            f"Divide the top and the bottom by {g}: {n} ÷ {g} = "
                            f"{n // g} and {d} ÷ {g} = {d // g}."
                        ),
                        (
                            f"Check: no number except 1 divides both {n // g} and "
                            f"{d // g}, so we are done."
                        ),
                    ],
                    f"{n}/{d} = {frac(f)}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.85)
    made = []

    for level in levels(12):
        item = (
            _fraction_pair(rng, 2, ranged(rng, level, (4, 6), (12, 15))),
            ranged(rng, level, (2, 3), (7, 12)),
        )

        while item in made:
            item = (_fraction_pair(rng, 2, 15), rng.randint(2, 12))

        made.append(item)

    for index, (f, k) in enumerate(made):
        n, d = f.numerator * k, f.denominator * k

        if index % 2 == 0:
            x.short(
                f"Fill the gap: {frac(f)} = ?/{d}. Type the missing number.",
                n,
                qd[index],
                _fill_gap_steps(f, k),
            )
        else:
            x.short(
                f"Write {n}/{d} in its lowest terms. Give a fraction like 2/3.",
                frac(f),
                qd[index],
                _lowest_terms_steps(n, d),
            )

    return x


def _fill_gap_steps(f: Fraction, k: int) -> list:
    d = f.denominator * k
    return [
        both(
            "Look at the bottom numbers (denominators) first. What was "
            f"{f.denominator} multiplied by to get {d}? {d} ÷ {f.denominator} = "
            f"{k}, so it was multiplied by {k}.",
            f"The denominator was multiplied by {d} ÷ {f.denominator} = {k}.",
        ),
        both(
            "To keep the fraction the same size, do the same to the top number "
            f"(numerator): {f.numerator} × {k} = {f.numerator * k}.",
            f"Multiply the numerator by {k} too: {f.numerator} × {k} = "
            f"{f.numerator * k}.",
        ),
        f"Check: divide the top and bottom of {f.numerator * k}/{d} by {k} and you get back {frac(f)}.",
    ]


def _lowest_terms_steps(n: int, d: int) -> list:
    g = math.gcd(n, d)
    return [
        simple(
            "A fraction is in its lowest terms when no number except 1 divides "
            "both the top and the bottom."
        ),
        both(
            f"Find the biggest number that divides both {n} and {d}. That is "
            f"their HCF, which is {g}.",
            f"The HCF of {n} and {d} is {g}.",
        ),
        (
            f"Divide the top and the bottom by {g}: {n} ÷ {g} = {n // g} and "
            f"{d} ÷ {g} = {d // g}."
        ),
        (
            f"Check: no number except 1 divides both {n // g} and {d // g}, so "
            f"{n}/{d} = {n // g}/{d // g}."
        ),
    ]


def _compare_steps(fractions: list[Fraction]) -> list:
    """Working for comparing or ordering fractions over a common bottom."""

    denominators = sorted({f.denominator for f in fractions})
    common = math.lcm(*denominators)
    tops = {f: f.numerator * common // f.denominator for f in fractions}
    ordered = sorted(fractions)

    if len(denominators) == 1:
        steps = [
            both(
                f"The bottom numbers are all {common}, so the pieces are the same "
                "size. The fraction with more pieces (the bigger top number) is "
                "bigger.",
                f"Same denominator ({common}): compare the numerators.",
            )
        ]
    else:
        named = ", ".join(map(str, denominators[:-1])) + f" and {denominators[-1]}"
        steps = [
            simple(
                "The bottom numbers are different, so the pieces are different "
                "sizes. We cannot compare them yet. First make the bottom numbers "
                "the same."
            ),
            both(
                f"Use the LCM of {named}, which is {common}, as the new bottom number.",
                f"Write each over the LCM of {named}, which is {common}.",
            ),
            *(_rename(f, common) for f in fractions),
        ]

    steps.append(
        both(
            "Now compare the top numbers, smallest first: "
            + ", ".join(f"{tops[f]} (for {frac(f)})" for f in ordered)
            + ".",
            "Numerators in order: "
            + ", ".join(f"{tops[f]} (for {frac(f)})" for f in ordered)
            + ".",
        )
    )
    return steps


def _rename(f: Fraction, common: int) -> str:
    k = common // f.denominator

    if k == 1:
        return f"{frac(f)} already has {common} at the bottom, so it stays {frac(f)}."

    return (
        f"For {frac(f)}: {f.denominator} × {k} = {common}, so multiply the top "
        f"and bottom by {k}. {frac(f)} = {f.numerator * k}/{common}."
    )


def comparing_fractions(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)

    for index in range(8):
        a, b = pick_distinct(rng, lambda: _fraction_pair(rng, 3, 12), 2)
        common = math.lcm(a.denominator, b.denominator)
        bigger = max(a, b)
        x.example(
            f"Comparing {frac(a)} and {frac(b)}",
            worked(
                f"Which is larger, {frac(a)} or {frac(b)}?",
                [
                    simple(
                        "The bottom numbers are different, so the pieces are "
                        "different sizes. We cannot compare them yet. First make "
                        "the bottom numbers the same."
                    ),
                    both(
                        f"Use the LCM of {a.denominator} and {b.denominator}, "
                        f"which is {common}, as the new bottom number.",
                        f"Write both over the LCM of {a.denominator} and "
                        f"{b.denominator}, which is {common}.",
                    ),
                    _rename(a, common),
                    _rename(b, common),
                    both(
                        "Now the pieces are the same size, so the fraction with "
                        f"more pieces is bigger. Compare the tops: "
                        f"{max(a, b).numerator * common // max(a, b).denominator} "
                        f"is more than "
                        f"{min(a, b).numerator * common // min(a, b).denominator}.",
                        "Compare the numerators: "
                        f"{max(a, b).numerator * common // max(a, b).denominator} "
                        f"is more than "
                        f"{min(a, b).numerator * common // min(a, b).denominator}.",
                    ),
                ],
                f"{frac(bigger)} is larger.",
            ),
            ed[index],
        )

    qd = spread(12, 0.2, 0.9)

    for index, level in enumerate(levels(8)):
        if level < 0.3:
            d = rng.randint(5, 12)
            a, b = (
                Fraction(n, d)
                for n in pick_distinct(rng, lambda d=d: rng.randint(1, d - 1), 2)
            )
        elif level < 0.5:
            n = rng.randint(1, 4)
            a, b = (
                Fraction(n, d)
                for d in pick_distinct(rng, lambda n=n: rng.randint(n + 1, 12), 2)
            )
        else:
            a, b = pick_distinct(rng, lambda: _fraction_pair(rng, 3, 15), 2)

            while abs(a - b) > Fraction(1, 4):
                a, b = pick_distinct(rng, lambda: _fraction_pair(rng, 3, 15), 2)

        x.choice(
            f"Which is larger: {frac(a)} or {frac(b)}?",
            frac(max(a, b)),
            [frac(min(a, b))],
            qd[index],
            rng,
            _compare_steps([a, b]),
        )

    for index in range(4):
        trio = pick_distinct(rng, lambda: _fraction_pair(rng, 3, 12), 3)
        ordered = sorted(trio)
        answer = ", ".join(map(frac, ordered))
        wrong = [
            ", ".join(map(frac, reversed(ordered))),
            ", ".join(map(frac, sorted(trio, key=lambda f: f.denominator))),
            ", ".join(map(frac, sorted(trio, key=lambda f: f.numerator))),
            ", ".join(map(frac, [ordered[1], ordered[0], ordered[2]])),
        ]
        x.choice(
            "Put these fractions in order, smallest first: "
            + ", ".join(map(frac, trio))
            + ".",
            answer,
            [w for w in wrong if w != answer],
            qd[8 + index],
            rng,
            _compare_steps(list(trio)),
        )

    return x


NICE_DENOMINATORS = [2, 4, 5, 8, 10, 20, 25, 50]


def _power_of_ten(d: int) -> int:
    power = 10

    while power % d:
        power *= 10

    return power


def _decimal_steps(f: Fraction) -> str:
    power = _power_of_ten(f.denominator)
    k = power // f.denominator
    value = f.numerator * k

    if k == 1:
        return (
            f"The bottom is already {power}. {frac(f)} = {dstr(f)}, because "
            f"{value} {PLACE_WORDS[power]} is {dstr(f)}."
        )

    return (
        f"An easy way: make the bottom {power}. {f.denominator} × {k} = {power}, "
        f"so multiply the top and bottom by {k}: {frac(f)} = {value}/{power}. "
        f"{value} {PLACE_WORDS[power]} is written {dstr(f)}."
    )


PLACE_WORDS = {10: "tenths", 100: "hundredths", 1000: "thousandths"}


def _simplify_step(raw: Fraction | tuple) -> str:
    """Words for reducing n/d (given unreduced as a Fraction-like pair)."""

    n, d = raw if isinstance(raw, tuple) else (raw.numerator, raw.denominator)
    g = math.gcd(n, d)

    if g == 1:
        return f"No number except 1 divides both {n} and {d}, so {n}/{d} is already in its lowest terms."

    return (
        f"Simplify. The HCF of {n} and {d} is {g}. Divide the top and bottom by "
        f"{g}: {n} ÷ {g} = {n // g} and {d} ÷ {g} = {d // g}. So {n}/{d} = "
        f"{n // g}/{d // g}."
    )


def _percent_steps(percent: Fraction) -> list[str]:
    if percent.denominator == 1:
        return [_simplify_step((percent.numerator, 100))]

    scaled = percent * 10
    return [
        (
            f"The top has a decimal point. Multiply the top and bottom by 10 to "
            f"remove it: {dstr(percent)}/100 = {scaled.numerator}/1000."
        ),
        _simplify_step((scaled.numerator, 1000)),
    ]


def _decimal_to_fraction_steps(decimal: float) -> list[str]:
    text = f"{decimal:g}"
    places = len(text.split(".")[1])
    power = 10**places
    n = round(decimal * power)
    return [
        simple(
            f"Count the digits after the decimal point in {text}. There "
            f"{'is' if places == 1 else 'are'} {places}, so the last digit is in "
            f"the {PLACE_WORDS[power][:-1]}s place."
        ),
        f"So {text} = {n} {PLACE_WORDS[power]} = {n}/{power}.",
        _simplify_step((n, power)),
    ]


def fractions_decimals_percentages(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.15, 0.8)

    def nice() -> Fraction:
        d = rng.choice(NICE_DENOMINATORS)
        return Fraction(rng.randint(1, d - 1), d)

    items = pick_distinct(rng, nice, 20)
    items[8:] = sorted(items[8:], key=lambda f: (f.denominator > 10, f.denominator))

    for index, f in enumerate(items[:8]):
        decimal = f.numerator / f.denominator
        percent = f * 100
        kind = index % 3

        if kind == 0:
            x.example(
                "Fraction to decimal and percentage",
                worked(
                    f"Write {frac(f)} as a decimal and as a percentage.",
                    [
                        both(
                            "A fraction is a division: the top number divided by "
                            f"the bottom number. So {frac(f)} = {f.numerator} ÷ "
                            f"{f.denominator}.",
                            f"{frac(f)} = {f.numerator} ÷ {f.denominator}.",
                        ),
                        _decimal_steps(f),
                        both(
                            "Per cent means out of 100, so to change a decimal "
                            f"to a percentage, multiply by 100: {decimal:g} × 100"
                            f" = {float(percent):g}%.",
                            f"Multiply by 100 for a percentage: {decimal:g} × 100 = {float(percent):g}%.",
                        ),
                    ],
                    f"{decimal:g} and {float(percent):g}%.",
                ),
                ed[index],
            )
        elif kind == 1:
            x.example(
                "Percentage to fraction",
                worked(
                    f"Write {float(percent):g}% as a fraction in its lowest terms.",
                    [
                        both(
                            f"Per cent means out of 100. So {float(percent):g}% "
                            f"means {float(percent):g} out of 100, which is "
                            f"{float(percent):g}/100.",
                            f"{float(percent):g}% = {float(percent):g}/100.",
                        ),
                        *_percent_steps(percent),
                    ],
                    f"{frac(f)}.",
                ),
                ed[index],
            )
        else:
            x.example(
                "Decimal to fraction",
                worked(
                    f"Write {decimal:g} as a fraction in its lowest terms.",
                    _decimal_to_fraction_steps(decimal),
                    f"{frac(f)}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.85)

    for index, f in enumerate(items[8:]):
        decimal = f.numerator / f.denominator
        percent = float(f * 100)
        kind = index % 3

        if kind == 0:
            x.short(
                f"Write {frac(f)} as a decimal.",
                f"{decimal:g}",
                qd[index],
                [
                    both(
                        "A fraction is a division: the top number divided by the "
                        f"bottom number. So {frac(f)} = {f.numerator} ÷ "
                        f"{f.denominator}.",
                        f"{frac(f)} = {f.numerator} ÷ {f.denominator}.",
                    ),
                    _decimal_steps(f),
                ],
            )
        elif kind == 1:
            x.short(
                f"Write {frac(f)} as a percentage. Give the number only, without "
                "the % sign.",
                f"{percent:g}",
                qd[index],
                [
                    simple(f"First change {frac(f)} to a decimal."),
                    _decimal_steps(f),
                    both(
                        "Per cent means out of 100, so to change a decimal to a "
                        f"percentage, multiply by 100: {decimal:g} × 100 = "
                        f"{percent:g}%.",
                        f"Multiply by 100: {decimal:g} × 100 = {percent:g}%.",
                    ),
                ],
            )
        else:
            x.short(
                f"Write {percent:g}% as a fraction in its lowest terms.",
                frac(f),
                qd[index],
                [
                    both(
                        f"Per cent means out of 100. So {percent:g}% means "
                        f"{percent:g} out of 100, which is {percent:g}/100.",
                        f"{percent:g}% = {percent:g}/100.",
                    ),
                    *_percent_steps(f * 100),
                ],
            )

    return x


def fraction_types(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.15, 0.8)

    for index in range(8):
        d = rng.randint(2, 12)
        whole = rng.randint(1, 9)
        n = rng.randint(1, d - 1)
        value = Fraction(whole * d + n, d)

        if math.gcd(n, d) != 1:
            n = 1
            value = Fraction(whole * d + 1, d)

        if index % 2 == 0:
            x.example(
                "Improper fraction to mixed number",
                worked(
                    f"Write {value.numerator}/{d} as a mixed number.",
                    [
                        simple(
                            f"{value.numerator}/{d} means {value.numerator} pieces, "
                            f"where {d} pieces make one whole."
                        ),
                        both(
                            f"Find how many wholes: divide {value.numerator} by "
                            f"{d}. {value.numerator} ÷ {d} = {whole} remainder "
                            f"{n}, because {whole} × {d} = {whole * d} and "
                            f"{value.numerator} - {whole * d} = {n}.",
                            f"{value.numerator} ÷ {d} = {whole} remainder {n}.",
                        ),
                        both(
                            f"So we have {whole} whole{'s' if whole > 1 else ''} "
                            f"and {n} piece{'s' if n > 1 else ''} left over. The "
                            f"left-over pieces make the fraction {n}/{d}.",
                            f"The remainder goes over {d}: {whole} {n}/{d}.",
                        ),
                    ],
                    f"{whole} {n}/{d}.",
                ),
                ed[index],
            )
        else:
            x.example(
                "Mixed number to improper fraction",
                worked(
                    f"Write {whole} {n}/{d} as an improper fraction.",
                    [
                        both(
                            f"Each whole is {d}/{d}, so {whole} whole"
                            f"{'s' if whole > 1 else ''} = {whole} × {d} = "
                            f"{whole * d} pieces (each piece is 1/{d}).",
                            f"Wholes to pieces: {whole} × {d} = {whole * d}.",
                        ),
                        both(
                            f"Add the {n} extra piece{'s' if n > 1 else ''}: "
                            f"{whole * d} + {n} = {whole * d + n} pieces.",
                            f"Add the numerator: {whole * d} + {n} = {whole * d + n}.",
                        ),
                        simple(f"Keep the same bottom number, {d}."),
                    ],
                    f"{whole * d + n}/{d}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.85)
    kinds = ["proper fraction", "improper fraction", "mixed number"]

    for index in range(4):
        d = rng.randint(3, 12)
        examples = {
            "proper fraction": f"{rng.randint(1, d - 1)}/{d}",
            "improper fraction": f"{d + rng.randint(1, d)}/{d}",
            "mixed number": f"{rng.randint(1, 9)} {1}/{d}",
        }
        kind = kinds[index % 3]
        reason = {
            "proper fraction": "The top number is smaller than the bottom "
            "number, so it is less than one whole.",
            "improper fraction": "The top number is bigger than the bottom "
            "number, so it is more than one whole.",
            "mixed number": "It has a whole number written in front of a fraction.",
        }[kind]
        x.choice(
            f"What kind of fraction is {examples[kind]}?",
            kind,
            [k for k in kinds if k != kind],
            qd[index],
            rng,
            [
                simple(
                    "A proper fraction has a smaller top than bottom (like 3/4). "
                    "An improper fraction has a bigger top than bottom (like 7/4). "
                    "A mixed number is a whole number and a fraction (like 1 3/4)."
                ),
                f"Look at {examples[kind]}. {reason}",
                f"So it is {'an' if kind[0] in 'aeiou' else 'a'} {kind}.",
            ],
        )

    seen = set()

    for index in range(8):
        d = rng.randint(2, 12)
        whole = rng.randint(1, 12)
        n = rng.randint(1, d - 1)

        while math.gcd(n, d) != 1 or (d, whole, n) in seen:
            d = rng.randint(2, 12)
            whole = rng.randint(1, 12)
            n = rng.randint(1, d - 1)

        seen.add((d, whole, n))

        if index % 2 == 0:
            x.short(
                f"Write {whole * d + n}/{d} as a mixed number, with a space, for "
                "example 2 1/3.",
                f"{whole} {n}/{d}",
                qd[4 + index],
                [
                    both(
                        f"Find how many wholes: divide {whole * d + n} by {d}. "
                        f"{whole * d + n} ÷ {d} = {whole} remainder {n}, because "
                        f"{whole} × {d} = {whole * d} and {whole * d + n} - "
                        f"{whole * d} = {n}.",
                        f"{whole * d + n} ÷ {d} = {whole} remainder {n}.",
                    ),
                    both(
                        f"So there {'are' if whole > 1 else 'is'} {whole} whole"
                        f"{'s' if whole > 1 else ''} and {n} piece"
                        f"{'s' if n > 1 else ''} left over. The left-over pieces "
                        f"make the fraction {n}/{d}.",
                        f"The remainder goes over {d}: {whole} {n}/{d}.",
                    ),
                ],
            )
        else:
            x.short(
                f"Write {whole} {n}/{d} as an improper fraction.",
                f"{whole * d + n}/{d}",
                qd[4 + index],
                [
                    both(
                        f"Each whole is {d}/{d}, so {whole} whole"
                        f"{'s' if whole > 1 else ''} = {whole} × {d} = "
                        f"{whole * d} pieces (each piece is 1/{d}).",
                        f"Wholes to pieces: {whole} × {d} = {whole * d}.",
                    ),
                    both(
                        f"Add the {n} extra piece{'s' if n > 1 else ''}: "
                        f"{whole * d} + {n} = {whole * d + n} pieces.",
                        f"Add the numerator: {whole * d} + {n} = {whole * d + n}.",
                    ),
                    simple(f"Keep the same bottom number, {d}."),
                ],
            )

    return x


def _binary_steps(n: int) -> list[str]:
    steps = []
    value = n

    while value:
        steps.append(f"{value} ÷ 2 = {value // 2} remainder {value % 2}")
        value //= 2

    return steps


def _binary_sum(n: int) -> str:
    digits = bin(n)[2:]
    parts = [
        str(2 ** (len(digits) - 1 - i))
        for i, digit in enumerate(digits)
        if digit == "1"
    ]
    return " + ".join(parts) + f" = {n}"


def base_ten_to_base_two(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)
    numbers = sorted(pick_distinct(rng, lambda: rng.randint(5, 200), 8))

    for index, n in enumerate(numbers):
        x.example(
            f"{n} in base two",
            worked(
                f"Write {n} (base ten) in base two.",
                [
                    simple(
                        "Divide by 2. Write down the answer and the remainder. "
                        "The remainder is always 0 (even) or 1 (odd)."
                    ),
                    both(
                        "Keep dividing the answer by 2 until the answer is 0: "
                        + "; ".join(_binary_steps(n))
                        + ".",
                        "Divide by 2 again and again, keeping the remainders: "
                        + "; ".join(_binary_steps(n))
                        + ".",
                    ),
                    both(
                        "Read the remainders from the bottom up, starting with "
                        f"the last one: {bin(n)[2:]}.",
                        f"Read the remainders from the bottom up: {bin(n)[2:]}.",
                    ),
                    (
                        "Check by adding the place values under each 1: "
                        + _binary_sum(n)
                        + "."
                    ),
                ],
                f"{n} = {bin(n)[2:]} (base two).",
            ),
            ed[index],
        )

    qd = spread(12, 0.2, 0.9)
    numbers = sorted(pick_distinct(rng, lambda: rng.randint(3, 255), 12))

    for index, n in enumerate(numbers):
        x.short(
            f"Write {n} (base ten) in base two. Type the digits only.",
            bin(n)[2:],
            qd[index],
            [
                both(
                    "Divide by 2 again and again until the answer is 0, writing "
                    "down each remainder (0 or 1): "
                    + "; ".join(_binary_steps(n))
                    + ".",
                    "Divide by 2 repeatedly: " + "; ".join(_binary_steps(n)) + ".",
                ),
                f"Read the remainders from the bottom up: {bin(n)[2:]}.",
                "Check by adding the place values under each 1: "
                + _binary_sum(n)
                + ".",
            ],
        )

    return x


def _from_binary_steps(n: int) -> list:
    digits = bin(n)[2:]
    values = [str(2 ** (len(digits) - 1 - i)) for i in range(len(digits))]
    return [
        both(
            "Write the place values over the digits. Start with 1 on the right "
            "and double each time as you go left: " + ", ".join(values) + ".",
            "Place values: " + ", ".join(values) + ".",
        ),
        "Multiply each digit by its place value: "
        + " + ".join(f"{digit} × {values[i]}" for i, digit in enumerate(digits))
        + ".",
        both(
            "A 0 adds nothing, so only the places with a 1 count: "
            + _binary_sum(n)
            + ".",
            "Add them: " + _binary_sum(n) + ".",
        ),
    ]


def base_two_to_base_ten(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)
    numbers = sorted(pick_distinct(rng, lambda: rng.randint(5, 250), 8))

    for index, n in enumerate(numbers):
        digits = bin(n)[2:]
        terms = [
            f"{digit} × {2 ** (len(digits) - 1 - i)}" for i, digit in enumerate(digits)
        ]
        x.example(
            f"{digits} (base two) in base ten",
            worked(
                f"Change {digits} (base two) to base ten.",
                [
                    both(
                        "Write the place values over the digits. Start with 1 on "
                        "the right and double each time as you go left: "
                        + ", ".join(
                            str(2 ** (len(digits) - 1 - i)) for i in range(len(digits))
                        )
                        + ".",
                        "Place values: "
                        + ", ".join(
                            str(2 ** (len(digits) - 1 - i)) for i in range(len(digits))
                        )
                        + ".",
                    ),
                    (
                        "Multiply each digit by its place value: "
                        + " + ".join(terms)
                        + "."
                    ),
                    both(
                        "A 0 adds nothing, so only the places with a 1 count: "
                        + _binary_sum(n)
                        + ".",
                        "Add them: " + _binary_sum(n) + ".",
                    ),
                ],
                f"{digits} (base two) = {n} (base ten).",
            ),
            ed[index],
        )

    qd = spread(12, 0.2, 0.9)
    numbers = sorted(pick_distinct(rng, lambda: rng.randint(3, 511), 12))

    for index, n in enumerate(numbers):
        x.short(
            f"Change {bin(n)[2:]} (base two) to base ten.",
            n,
            qd[index],
            _from_binary_steps(n),
        )

    return x


def _order_negatives(ordered: list[int]) -> str:
    negatives = [n for n in ordered if n < 0]

    if not negatives:
        return "There are no negative numbers here."

    if len(negatives) == 1:
        return f"The only negative number is {negatives[0]}. It is the smallest."

    return both(
        "The negative numbers are smallest. The further a negative number is "
        "from 0, the smaller it is (owing ₦20 is worse than owing ₦5). So the "
        "negatives in order are " + ", ".join(map(str, negatives)) + ".",
        "Negatives first; the further from 0, the smaller: "
        + ", ".join(map(str, negatives))
        + ".",
    )


def _order_rest(ordered: list[int]) -> str:
    rest = [n for n in ordered if n >= 0]

    if not rest:
        return "There are no other numbers."

    return "Then come the numbers that are 0 or bigger, smallest first: " + (
        ", ".join(map(str, rest)) + "."
    )


def _steps_between(a: int, b: int, shown_low: str) -> list[str]:
    low, high = min(a, b), max(a, b)
    steps = [f"Count from the smaller number, {low}, up to the larger, {high}."]

    if low < 0 < high:
        steps.append(
            f"From {low} up to 0 is {-low} steps. From 0 up to {high} is {high} "
            f"steps. Together: {-low} + {high} = {high - low}."
        )
    else:
        steps.append(f"{high} - {shown_low} = {high - low}.")

    return steps


def _greater_reason(a: int, b: int) -> str:
    big, small = max(a, b), min(a, b)

    if small < 0 <= big:
        return f"{big} is not negative and {small} is, so {big} is to the right. {big} is greater."

    if big < 0:
        return (
            f"Both are negative. {big} is closer to 0 than {small}, so it is "
            f"further right (owing ₦{-big} is better than owing ₦{-small}). "
            f"{big} is greater."
        )

    return f"{big} is to the right of {small}, so {big} is greater."


def number_line(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.15, 0.8)

    for index in range(8):
        values = pick_distinct(rng, lambda: rng.randint(-20, 20), 5)
        ordered = sorted(values)

        if index % 2 == 0:
            x.example(
                "Ordering integers",
                worked(
                    "Arrange in order, smallest first: "
                    + ", ".join(map(str, values))
                    + ".",
                    [
                        simple(
                            "Picture a number line. Numbers get bigger as you go "
                            "right and smaller as you go left."
                        ),
                        _order_negatives(ordered),
                        _order_rest(ordered),
                    ],
                    ", ".join(map(str, ordered)) + ".",
                ),
                ed[index],
            )
        else:
            a, b = values[:2]

            if min(a, b) >= 0:
                a = -a - 1

            low = min(a, b)
            shown_low = f"({low})" if low < 0 else str(low)
            x.example(
                "Steps on a number line",
                worked(
                    f"How many steps are there from {a} to {b} on a number line?",
                    _steps_between(a, b, shown_low),
                    f"{abs(a - b)} steps.",
                ),
                ed[index],
            )

    qd = spread(12, 0.15, 0.85)

    for index in range(4):
        a, b = pick_distinct(rng, lambda: rng.randint(-30, 15), 2)
        x.choice(
            f"Which is greater: {a} or {b}?",
            str(max(a, b)),
            [str(min(a, b))],
            qd[index],
            rng,
            [
                simple(
                    "Picture a number line. Numbers get bigger as you go right "
                    "and smaller as you go left."
                ),
                _greater_reason(a, b),
            ],
        )

    for index in range(4):
        values = pick_distinct(rng, lambda: rng.randint(-25, 25), 4)
        x.short(
            "What is the smallest of these numbers: "
            + ", ".join(map(str, values))
            + "?",
            min(values),
            qd[4 + index],
            [
                simple(
                    "Picture a number line. The smallest number is the one "
                    "furthest to the left."
                ),
                _order_negatives(sorted(values)),
                f"So the smallest is {min(values)}.",
            ],
        )

    for index in range(4):
        a = rng.randint(-15, -1)
        b = rng.randint(1, 20)
        x.short(
            f"At night the temperature is {a} °C. By noon it is {b} °C. By how "
            "many degrees has it risen?",
            b - a,
            qd[8 + index],
            [
                simple(
                    "A rise in temperature is the number of steps from the "
                    "start to the end on a thermometer (a number line)."
                ),
                *_steps_between(a, b, f"({a})"),
            ],
        )

    return x


def _land(a: int, b: int) -> str:
    end = a + b

    if a != 0 and end != 0 and (a < 0 < end or end < 0 < a):
        return (
            f"From {a} it takes {abs(a)} steps to reach 0. The other "
            f"{abs(b) - abs(a)} steps take you to {end}."
        )

    return f"You land on {end}."


def add_subtract_integers(rng: random.Random) -> Extra:
    x = Extra()
    ed = spread(8, 0.2, 0.85)

    def show(n: int) -> str:
        return f"({n})" if n < 0 else str(n)

    for index in range(8):
        a = rng.randint(-20, 20)
        b = rng.randint(-20, 20)

        while b == 0:
            b = rng.randint(-20, 20)

        if index % 2 == 0:
            x.example(
                "Adding integers",
                worked(
                    f"Work out {a} + {show(b)}.",
                    [
                        f"Start at {a} on the number line.",
                        both(
                            "Adding a positive number moves you right. Adding a "
                            "negative number moves you left. So move "
                            f"{abs(b)} steps to the {'right' if b > 0 else 'left'}.",
                            f"Move {abs(b)} steps to the "
                            f"{'right' if b > 0 else 'left'}.",
                        ),
                        _land(a, b),
                    ],
                    f"{a + b}.",
                ),
                ed[index],
            )
        else:
            x.example(
                "Subtracting integers",
                worked(
                    f"Work out {a} - {show(b)}.",
                    [
                        both(
                            "Subtracting a negative number is the same as adding "
                            "the positive number. The two minus signs make a plus.",
                            "Subtracting a negative is the same as adding.",
                        ),
                        f"So {a} - {show(b)} = {a} + {-b}.",
                        f"Start at {a}. Adding {-b} moves you {-b} steps to the right.",
                        _land(a, -b),
                    ]
                    if b < 0
                    else [
                        simple(
                            "Taking away a positive number moves you to the left "
                            "on the number line."
                        ),
                        f"Start at {a} and move {b} steps to the left.",
                        _land(a, -b),
                    ],
                    f"{a - b}.",
                ),
                ed[index],
            )

    qd = spread(12, 0.2, 0.9)
    seen = set()

    for index, level in enumerate(levels(12)):
        size = ranged(rng, level, (9, 12), (40, 60))
        a = rng.randint(-size, size)
        b = rng.randint(-size, size)

        # Every question uses at least one negative number.
        while b == 0 or (a >= 0 and b >= 0) or (a, b, index < 6) in seen:
            a = rng.randint(-size, size)
            b = rng.randint(-size, size)

        seen.add((a, b, index < 6))

        if index < 6:
            x.short(
                f"Work out {a} + {show(b)}.",
                a + b,
                qd[index],
                [
                    f"Start at {a} on the number line.",
                    both(
                        "Adding a positive number moves you right. Adding a "
                        f"negative number moves you left. So move {abs(b)} steps "
                        f"to the {'right' if b > 0 else 'left'}.",
                        f"Move {abs(b)} steps to the {'right' if b > 0 else 'left'}.",
                    ),
                    _land(a, b),
                ],
            )
        else:
            x.short(
                f"Work out {a} - {show(b)}.",
                a - b,
                qd[index],
                [
                    both(
                        "Subtracting a negative number is the same as adding "
                        "the positive number. The two minus signs make a plus.",
                        "Subtracting a negative is the same as adding.",
                    ),
                    f"So {a} - {show(b)} = {a} + {-b}.",
                    f"Start at {a}. Adding {-b} moves you {-b} steps to the right.",
                    _land(a, -b),
                ]
                if b < 0
                else [
                    simple(
                        "Taking away a positive number moves you to the left on "
                        "the number line."
                    ),
                    f"Start at {a} and move {b} steps to the left.",
                    _land(a, -b),
                ],
            )

    return x


GENERATORS = {
    "jss1_large_numbers": large_numbers,
    "jss1_factors_multiples": factors_multiples,
    "jss1_prime_factorisation": prime_factorisation,
    "jss1_hcf": hcf,
    "jss1_lcm": lcm,
    "jss1_equivalent_fractions": equivalent_fractions,
    "jss1_comparing_fractions": comparing_fractions,
    "jss1_fractions_decimals_percentages": fractions_decimals_percentages,
    "jss1_fraction_types": fraction_types,
    "jss1_base_ten_to_base_two": base_ten_to_base_two,
    "jss1_base_two_to_base_ten": base_two_to_base_ten,
    "jss1_number_line": number_line,
    "jss1_add_subtract_integers": add_subtract_integers,
}

__all__ = ["GENERATORS"]
