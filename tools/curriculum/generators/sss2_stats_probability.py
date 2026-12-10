"""Generated examples and questions: SS2 grouped data, cumulative frequency,
quartiles, dispersion and probability."""

from __future__ import annotations

import random
from fractions import Fraction

from ..qlib import Problem, dstr, frac, simple
from .sss2_geometry_trig import _root, _tidy, _val, _wrap


def _classes(rng: random.Random, count: int) -> tuple[int, list[tuple[int, int]]]:
    width = rng.choice([5, 10, 10, 4, 20])
    start = width * rng.randint(0, 6)
    return width, [
        (start + i * width, start + (i + 1) * width - 1) for i in range(count)
    ]


def _cls(pair: tuple[int, int]) -> str:
    return f"{pair[0]}-{pair[1]}"


def _list(values) -> str:
    return ", ".join(str(v) for v in values)


def _ratio(num: int, den: int) -> str:
    """'6/36 = 1/6', or just '1/6' when it is already in lowest terms."""

    value = Fraction(num, den)
    text = f"{num}/{den}"
    return text if value.denominator == den else f"{text} = {frac(value)}"


def _ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


# ------------------------------------------------------------- grouped mean


def grouped_mean(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(10, 60)
        total = n * r(5, 60) + rng.choice(
            [0, 0, n // 2 if n % 2 == 0 else 0, r(1, n - 1)]
        )
        mean = Fraction(total, n)
        answer, note, work = _val(mean)
        return Problem(
            f"For a grouped distribution, Σfx = {total} and Σf = {n}. What is the mean?{note}",
            answer,
            [
                simple(
                    "Σfx is the total of all the values, and Σf is how many values there are. The mean is the total shared equally."
                ),
                "Mean = Σfx ÷ Σf.",
                f"Mean = {total} ÷ {n} = {work}.",
            ],
            title="Mean from the totals",
        )

    if kind == 1:
        width = rng.choice([5, 10, 20])
        start = width * r(1, 5)
        marks = [start + i * width for i in range(3)]
        freqs = [r(1, 12) for _ in marks]
        fx = [m * f for m, f in zip(marks, freqs, strict=True)]
        mean = Fraction(sum(fx), sum(freqs))
        answer, note, work = _val(mean)
        return Problem(
            f"Class marks {_list(marks)} have frequencies {_list(freqs)}. What is the mean?{note}",
            answer,
            [
                simple(
                    "Use each class mark (the middle of the class) to stand for every value in that class."
                ),
                f"Σfx = {' + '.join(f'{m} × {f}' for m, f in zip(marks, freqs, strict=True))} = {sum(fx)}; Σf = {sum(freqs)}.",
                f"Mean = {sum(fx)} ÷ {sum(freqs)} = {work}.",
            ],
            title="Mean from class marks",
        )

    if kind == 2:
        a = r(2, 12) * 5
        n = rng.choice([20, 25, 40, 50, 60, 80])
        sfd = r(-60, 90)
        while sfd == 0:
            sfd = r(-60, 90)
        mean = a + Fraction(sfd, n)
        answer, note, work = _val(mean, 2)
        return Problem(
            f"Using an assumed mean A = {a}, a grouped distribution has Σfd = {sfd} and Σf = {n}, where d = x - A. What is the mean?{note}",
            answer,
            [
                simple(
                    "The assumed mean A is a guess near the middle. Σfd ÷ Σf corrects the guess."
                ),
                "Mean = A + Σfd ÷ Σf.",
                f"Mean = {a} + ({sfd}) ÷ {n} = {a} + ({dstr(Fraction(sfd, n)) if Fraction(sfd, n) * 10000 % 1 == 0 else frac(Fraction(sfd, n))}) = {work}.",
            ],
            title="Using an assumed mean",
        )

    width, classes = _classes(rng, r(3, 5))
    freqs = [r(2, 15) for _ in classes]
    marks = [Fraction(lo + hi, 2) for lo, hi in classes]
    fx = [m * f for m, f in zip(marks, freqs, strict=True)]
    mean = sum(fx) / sum(freqs)
    answer, note, work = _val(mean)
    return Problem(
        f"Classes {_list(_cls(c) for c in classes)} have frequencies {_list(freqs)}. What is the mean?{note}",
        answer,
        [
            simple(
                "The class mark is the middle of the class. Multiply each one by its frequency, add, and divide by the total frequency."
            ),
            f"Class marks: {_list(dstr(m) for m in marks)}.",
            f"Σfx = {dstr(sum(fx))} and Σf = {sum(freqs)}.",
            f"Mean = {dstr(sum(fx))} ÷ {sum(freqs)} = {work}.",
        ],
        title="Mean of grouped data",
    )


# ------------------------------------------------------- median and mode


def grouped_median_mode(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    width, classes = _classes(rng, r(4, 6))

    if kind in (0, 1):
        while True:
            freqs = [r(2, 20) for _ in classes]
            if kind == 1 and freqs.count(max(freqs)) == 1:
                break
            n = sum(freqs)
            if kind == 0 and n % 2 == 0:
                running = 0
                for i, f in enumerate(freqs):
                    running += f
                    if running >= n // 2:
                        break
                if running != n // 2:
                    break
        if kind == 1:
            mode = classes[freqs.index(max(freqs))]
            others = [_cls(c) for c in classes if c != mode]
            return Problem(
                f"Classes {_list(_cls(c) for c in classes)} have frequencies {_list(freqs)}. Which is the modal class?",
                _cls(mode),
                [
                    simple("The modal class is the class with the most values in it."),
                    "The modal class has the highest frequency.",
                    f"The highest frequency is {max(freqs)}, for {_cls(mode)}.",
                ],
                distractors=rng.sample(others, min(3, len(others))),
                title="The modal class",
            )
        cumulative, running = [], 0
        for f in freqs:
            running += f
            cumulative.append(running)
        idx = next(i for i, c in enumerate(cumulative) if c >= n // 2)
        others = [_cls(c) for c in classes if c != classes[idx]]
        return Problem(
            f"Classes {_list(_cls(c) for c in classes)} have frequencies {_list(freqs)}. Which class contains the median?",
            _cls(classes[idx]),
            [
                simple(
                    "The median is the middle value. Keep a running total of the frequencies until you pass the middle."
                ),
                f"N = {n}, so the median is about the {_ordinal(n // 2)} value.",
                f"Cumulative frequencies: {_list(cumulative)}. The {_ordinal(n // 2)} value is in {_cls(classes[idx])}.",
            ],
            distractors=rng.sample(others, min(3, len(others))),
            title="The median class",
        )

    lo, hi = rng.choice(classes[1:-1])
    lower = Fraction(2 * lo - 1, 2)

    if kind == 2:
        fm = r(12, 30)
        before, after = r(2, fm - 1), r(2, fm - 1)
        d1, d2 = fm - before, fm - after
        mode = lower + Fraction(d1, d1 + d2) * width
        answer, note, work = _val(mode, 2)
        return Problem(
            f"The modal class is {lo}-{hi} with frequency {fm}. The classes before and after it have frequencies {before} and {after}. "
            f"Find the mode.{note}",
            answer,
            [
                simple(
                    "L is the lower class boundary of the modal class. d₁ and d₂ compare its frequency with the classes either side."
                ),
                f"Mode = L + (d₁ ÷ (d₁ + d₂)) × c, with L = {dstr(lower)}, c = {width}.",
                f"d₁ = {fm} - {before} = {d1}, d₂ = {fm} - {after} = {d2}.",
                f"Mode = {dstr(lower)} + ({d1} ÷ {d1 + d2}) × {width} = {work}.",
            ],
            title="Mode by formula",
        )

    f = r(5, 25)
    n = 2 * r(20, 60)
    before = r(max(0, n // 2 - f + 1), n // 2 - 1)
    median = lower + Fraction(n // 2 - before, f) * width
    answer, note, work = _val(median, 2)
    return Problem(
        f"For grouped data, N = {n}, the median class is {lo}-{hi}, the frequencies before it total {before}, and the median class has frequency {f}. "
        f"Find the median.{note}",
        answer,
        [
            simple(
                "L is the lower class boundary of the median class, F is the total before it, f is its frequency and c is the class width."
            ),
            f"Median = L + ((N/2 - F) ÷ f) × c, with L = {dstr(lower)}, c = {width}.",
            f"Median = {dstr(lower)} + (({n // 2} - {before}) ÷ {f}) × {width} = {work}.",
        ],
        title="Median by formula",
    )


# ------------------------------------------------- cumulative frequency


def cumulative_frequency(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    _width, classes = _classes(rng, r(4, 6))
    freqs = [r(2, 25) for _ in classes]
    cumulative, running = [], 0
    for f in freqs:
        running += f
        cumulative.append(running)
    i = r(1, len(classes) - 1)

    if kind == 0:
        return Problem(
            f"Frequencies are {_list(freqs)}. What is the cumulative frequency of class number {i + 1}?",
            cumulative[i],
            [
                simple(
                    "Start with the first frequency, then keep adding the next one."
                ),
                "Cumulative frequency is the running total.",
                f"{' + '.join(map(str, freqs[: i + 1]))} = {cumulative[i]}.",
            ],
            title="Running totals",
        )

    if kind == 1:
        return Problem(
            f"Cumulative frequencies are {_list(cumulative)} for classes {_list(_cls(c) for c in classes)}. How many values are in the class {_cls(classes[i])}?",
            freqs[i],
            [
                simple(
                    "Cumulative frequency is a running total, so taking away the one before gives back each frequency."
                ),
                "Each frequency is a cumulative frequency minus the one before it.",
                f"{cumulative[i]} - {cumulative[i - 1]} = {freqs[i]}.",
            ],
            title="Frequencies from cumulative frequencies",
        )

    boundary = Fraction(2 * classes[i][1] + 1, 2)
    if kind == 2:
        return Problem(
            f"Cumulative frequencies are {_list(cumulative)} for classes {_list(_cls(c) for c in classes)}. How many values are less than {dstr(boundary)}?",
            cumulative[i],
            [
                simple(
                    "The cumulative frequency up to a class tells you how many values are below its upper boundary."
                ),
                f"{dstr(boundary)} is the upper class boundary of {_cls(classes[i])}.",
                f"The cumulative frequency there is {cumulative[i]}.",
            ],
            title="Reading a cumulative frequency",
        )

    above = cumulative[-1] - cumulative[i - 1]
    edge = Fraction(2 * classes[i][0] - 1, 2)
    return Problem(
        f"Cumulative frequencies are {_list(cumulative)} for classes {_list(_cls(c) for c in classes)}. How many values are greater than {dstr(edge)}?",
        above,
        [
            simple("Values above = total - values below."),
            f"Values below {dstr(edge)}: the cumulative frequency of {_cls(classes[i - 1])}, which is {cumulative[i - 1]}.",
            f"Values above: {cumulative[-1]} - {cumulative[i - 1]} = {above}.",
        ],
        title="Values above a boundary",
    )


# ----------------------------------------------- quartiles and percentiles


def quartiles_percentiles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(2, 30) * 20
        ask, share = rng.choice(
            [
                ("lower quartile", Fraction(1, 4)),
                ("upper quartile", Fraction(3, 4)),
                ("median", Fraction(1, 2)),
            ]
            + [
                (f"{_ordinal(p)} percentile", Fraction(p, 100))
                for p in (10, 20, 30, 40, 60, 70, 80, 90)
            ]
        )
        value = share * n
        return Problem(
            f"An ogive is drawn for {n} values. At what cumulative frequency do you read the {ask}?",
            value,
            [
                simple(
                    "Find the right fraction of the total frequency, go across to the curve, then down to read the value."
                ),
                f"The {ask} is {frac(share)} of the way through the data.",
                f"{frac(share)} × {n} = {dstr(value)}.",
            ],
            title="Reading an ogive",
        )

    if kind == 1:
        q1 = r(10, 60)
        q3 = q1 + r(5, 40)
        if rng.random() < 0.5:
            return Problem(
                f"From an ogive, Q₁ = {q1} and Q₃ = {q3}. What is the interquartile range?",
                q3 - q1,
                [
                    simple(
                        "The interquartile range is the spread of the middle half of the data."
                    ),
                    "Interquartile range = Q₃ - Q₁.",
                    f"{q3} - {q1} = {q3 - q1}.",
                ],
                title="Interquartile range",
            )
        semi = Fraction(q3 - q1, 2)
        return Problem(
            f"From an ogive, Q₁ = {q1} and Q₃ = {q3}. What is the semi-interquartile range?",
            semi,
            [
                simple(
                    "The semi-interquartile range is half of the interquartile range."
                ),
                "Semi-interquartile range = (Q₃ - Q₁) ÷ 2.",
                f"({q3} - {q1}) ÷ 2 = {dstr(semi)}.",
            ],
            title="Semi-interquartile range",
        )

    if kind == 2:
        n = rng.choice([7, 11, 15])
        data = sorted(rng.sample(range(1, 60), n))
        shown = data[:]
        rng.shuffle(shown)
        k = (n + 1) // 4
        q1, q3 = data[k - 1], data[n - k]
        ask = rng.choice(["lower quartile", "upper quartile", "interquartile range"])
        value = {
            "lower quartile": q1,
            "upper quartile": q3,
            "interquartile range": q3 - q1,
        }[ask]
        return Problem(
            f"Find the {ask} of {_list(shown)}.",
            value,
            [
                simple(
                    "Put the data in order first. Q₁ is a quarter of the way through and Q₃ is three quarters of the way through."
                ),
                f"In order: {_list(data)}.",
                f"With n = {n}, Q₁ is the {_ordinal(k)} value ({q1}) and Q₃ is the {_ordinal(n + 1 - k)} value ({q3}).",
                f"The {ask} is {value}."
                if ask != "interquartile range"
                else f"IQR = {q3} - {q1} = {q3 - q1}.",
            ],
            title="Quartiles of a list",
        )

    width, classes = _classes(rng, 5)
    while True:
        freqs = [r(3, 25) for _ in classes]
        n = sum(freqs)
        if n % 4 == 0:
            break
    upper = rng.random() < 0.5
    target = 3 * n // 4 if upper else n // 4
    running = 0
    for idx, f in enumerate(freqs):
        if running + f >= target:
            break
        running += f
    lower = Fraction(2 * classes[idx][0] - 1, 2)
    value = lower + Fraction(target - running, freqs[idx]) * width
    answer, note, work = _val(value, 2)
    name = "Q₃" if upper else "Q₁"
    return Problem(
        f"Classes {_list(_cls(c) for c in classes)} have frequencies {_list(freqs)}. Use the formula to find {name}.{note}",
        answer,
        [
            simple(
                "Use the same formula as the median, with the quartile's position instead of N/2."
            ),
            f"N = {n}, so {name} is the {_ordinal(target)} value, in class {_cls(classes[idx])} (F = {running} before it, f = {freqs[idx]}).",
            f"{name} = L + ((position - F) ÷ f) × c = {dstr(lower)} + (({target} - {running}) ÷ {freqs[idx]}) × {width} = {work}.",
        ],
        title="Quartiles of grouped data",
    )


# ------------------------------------------------------------- dispersion


def _data_with_mean(rng: random.Random, n: int, spread: int) -> list[int]:
    while True:
        data = [rng.randint(1, spread) for _ in range(n)]
        if sum(data) % n == 0 and len(set(data)) > 2:
            return data


def dispersion(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))

    if kind == 0:
        data = rng.sample(range(1, 99), rng.randint(5, 8))
        return Problem(
            f"What is the range of {_list(data)}?",
            max(data) - min(data),
            [
                simple(
                    "The range shows how spread out the data is: from the smallest to the largest."
                ),
                "Range = largest - smallest.",
                f"{max(data)} - {min(data)} = {max(data) - min(data)}.",
            ],
            title="Range",
        )

    data = _data_with_mean(rng, rng.randint(4, 6), 20)
    n = len(data)
    mean = sum(data) // n
    deviations = [x - mean for x in data]

    if kind == 1:
        md = Fraction(sum(abs(d) for d in deviations), n)
        answer, note, work = _val(md, 2)
        return Problem(
            f"What is the mean deviation of {_list(data)}?{note}",
            answer,
            [
                simple(
                    "Mean deviation is the average distance from the mean, ignoring minus signs."
                ),
                f"Mean = {sum(data)} ÷ {n} = {mean}.",
                f"|x - mean|: {_list(abs(d) for d in deviations)}; their total is {sum(abs(d) for d in deviations)}.",
                f"Mean deviation = {sum(abs(d) for d in deviations)} ÷ {n} = {work}.",
            ],
            title="Mean deviation",
        )

    squares = [d * d for d in deviations]
    variance = Fraction(sum(squares), n)

    if kind == 2:
        answer, note, work = _val(variance, 2)
        return Problem(
            f"What is the variance of {_list(data)}?{note}",
            answer,
            [
                simple(
                    "Variance is the average of the squared distances from the mean."
                ),
                f"Mean = {sum(data)} ÷ {n} = {mean}.",
                f"(x - mean)²: {_list(squares)}; total {sum(squares)}.",
                f"Variance = {sum(squares)} ÷ {n} = {work}.",
            ],
            title="Variance",
        )

    answer, note, work = _root(variance, 2)
    return Problem(
        f"What is the standard deviation of {_list(data)}?{note}",
        answer,
        [
            simple("Standard deviation is the square root of the variance."),
            f"Mean = {sum(data)} ÷ {n} = {mean}.",
            f"(x - mean)²: {_list(squares)}; variance = {sum(squares)} ÷ {n} = {dstr(variance) if variance * 10000 % 1 == 0 else frac(variance)}.",
            f"Standard deviation = {work}.",
        ],
        title="Standard deviation",
    )


# ---------------------------------------------------------- probability

COLOURS = ["red", "blue", "green", "yellow", "white", "black"]
DIE_EVENTS = [
    ("an even number", {2, 4, 6}),
    ("an odd number", {1, 3, 5}),
    ("a prime number", {2, 3, 5}),
    ("a multiple of 3", {3, 6}),
    ("a number greater than 4", {5, 6}),
    ("a number less than 3", {1, 2}),
    ("a number greater than 1", {2, 3, 4, 5, 6}),
    ("a factor of 6", {1, 2, 3, 6}),
    ("a perfect square", {1, 4}),
    ("a 6", {6}),
]


def _bag(rng: random.Random, count: int) -> list[tuple[str, int]]:
    return [(c, rng.randint(2, 12)) for c in rng.sample(COLOURS, count)]


def _bag_text(bag: list[tuple[str, int]]) -> str:
    parts = [f"{n} {c}" for c, n in bag]
    return ", ".join(parts[:-1]) + f" and {parts[-1]}"


def _plural(name: str) -> str:
    """'a multiple of 3' -> 'Multiples of 3'; 'an even number' -> 'Even numbers'."""

    words = name.split()[1:]
    words[0 if "of" in words else -1] += "s"
    text = " ".join(words)
    return text[0].upper() + text[1:]


def _number_events(n: int) -> list[tuple[str, set[int]]]:
    nums = range(1, n + 1)
    primes = {
        x for x in nums if x > 1 and all(x % d for d in range(2, int(x**0.5) + 1))
    }
    return [
        ("a prime number", primes),
        ("a perfect square", {x for x in nums if int(x**0.5) ** 2 == x}),
        ("a multiple of 3", {x for x in nums if x % 3 == 0}),
        ("a multiple of 4", {x for x in nums if x % 4 == 0}),
        ("a multiple of 5", {x for x in nums if x % 5 == 0}),
        ("an even number", {x for x in nums if x % 2 == 0}),
        ("a factor of 24", {x for x in nums if 24 % x == 0}),
    ]


def theoretical_probability(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))

    if kind == 0:
        bag = _bag(rng, rng.randint(2, 3))
        colour, count = rng.choice(bag)
        total = sum(n for _, n in bag)
        p = Fraction(count, total)
        return Problem(
            f"A bag holds {_bag_text(bag)} balls. One is picked at random. What is the probability that it is {colour}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "Probability = favourable outcomes ÷ total outcomes, when each ball is equally likely."
                ),
                f"There are {total} balls and {count} are {colour}.",
                f"P({colour}) = {_ratio(count, total)}.",
            ],
            title="Picking from a bag",
        )

    if kind == 1:
        if rng.random() < 0.5:
            name, event = rng.choice(DIE_EVENTS)
            p = Fraction(len(event), 6)
            return Problem(
                f"A fair die is thrown. What is the probability of {name}? Give a fraction in lowest terms.",
                frac(p),
                [
                    simple(
                        "A die has 6 equally likely outcomes. Count the ones that fit the event."
                    ),
                    f"Favourable outcomes: {_list(sorted(event))} ({len(event)} of 6).",
                    f"P = {_ratio(len(event), 6)}.",
                ],
                title="Throwing one die",
            )
        n = rng.choice([10, 12, 15, 20, 25, 30, 40, 50])
        name, event = rng.choice([e for e in _number_events(n) if e[1]])
        p = Fraction(len(event), n)
        return Problem(
            f"Cards numbered 1 to {n} are shuffled and one is drawn. What is the probability that it shows {name}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "Each card is equally likely. Count the numbers that fit, then divide by how many cards there are."
                ),
                f"Favourable numbers: {_list(sorted(event))} ({len(event)} of {n}).",
                f"P = {_ratio(len(event), n)}.",
            ],
            title="Numbered cards",
        )

    if kind == 2:
        pairs = [(a, b) for a in range(1, 7) for b in range(1, 7)]
        choice = rng.choice(["total", "at_least", "double", "product", "difference"])
        if choice == "total":
            t = rng.randint(3, 11)
            event = [p for p in pairs if sum(p) == t]
            name = f"the total is {t}"
        elif choice == "at_least":
            t = rng.randint(8, 11)
            event = [p for p in pairs if sum(p) >= t]
            name = f"the total is at least {t}"
        elif choice == "double":
            event = [p for p in pairs if p[0] == p[1]]
            name = "both dice show the same number"
        elif choice == "product":
            t = rng.choice([4, 6, 12])
            event = [p for p in pairs if p[0] * p[1] == t]
            name = f"the product is {t}"
        else:
            t = rng.randint(1, 4)
            event = [p for p in pairs if abs(p[0] - p[1]) == t]
            name = f"the difference between the scores is {t}"
        p = Fraction(len(event), 36)
        return Problem(
            f"Two fair dice are thrown. What is the probability that {name}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "List or draw a 6 by 6 table of the two dice, then count the boxes that fit."
                ),
                "There are 6 × 6 = 36 equally likely outcomes.",
                f"Favourable: {', '.join(f'({a}, {b})' for a, b in event)}: {len(event)} outcomes.",
                f"P = {_ratio(len(event), 36)}.",
            ],
            title="Throwing two dice",
        )

    events = [
        ("a king", 4),
        ("a red card", 26),
        ("a heart", 13),
        ("a picture card (jack, queen or king)", 12),
        ("a red picture card", 6),
        ("not a heart", 39),
        ("an ace or a king", 8),
        ("a black 7", 2),
        ("a number card from 2 to 10", 36),
        ("a diamond above 7 (8, 9, 10, jack, queen, king)", 6),
        ("the ace of spades", 1),
        ("not a picture card", 40),
    ]
    name, count = rng.choice(events)
    p = Fraction(count, 52)
    return Problem(
        f"A card is drawn from a well-shuffled pack of 52 playing cards. What is the probability that it is {name}? Give a fraction in lowest terms.",
        frac(p),
        [
            simple("Count the cards that fit, then divide by 52."),
            "A pack has 4 suits of 13 cards: 26 red, 26 black, and 12 picture cards.",
            f"Favourable cards: {count}. P = {_ratio(count, 52)}.",
        ],
        title="Playing cards",
    )


def addition_rule(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.5:
            p = Fraction(r(1, 99), 100)
            event = rng.choice(
                [
                    "it rains tomorrow",
                    "a bus is late",
                    "a seed germinates",
                    "a team wins its match",
                    "a light bulb fails",
                ]
            )
            return Problem(
                f"The probability that {event} is {dstr(p)}. What is the probability that it does not happen?",
                1 - p,
                [
                    simple(
                        "An event either happens or it does not, so the two probabilities add up to 1."
                    ),
                    "P(not A) = 1 - P(A).",
                    f"1 - {dstr(p)} = {dstr(1 - p)}.",
                ],
                title="Complementary events",
            )
        p = Fraction(r(1, 11), 12)
        while p.denominator == 1:
            p = Fraction(r(1, 11), 12)
        return Problem(
            f"The probability that Kemi is chosen is {frac(p)}. What is the probability that she is not chosen? Give a fraction in lowest terms.",
            frac(1 - p),
            [
                simple(
                    "An event either happens or it does not, so the two probabilities add up to 1."
                ),
                "P(not A) = 1 - P(A).",
                f"1 - {frac(p)} = {frac(1 - p)}.",
            ],
            title="Complementary events",
        )

    if kind == 1:
        bag = _bag(rng, 3)
        (c1, n1), (c2, n2) = rng.sample(bag, 2)
        total = sum(n for _, n in bag)
        p = Fraction(n1 + n2, total)
        return Problem(
            f"A bag holds {_bag_text(bag)} beads. One is picked at random. What is the probability that it is {c1} or {c2}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "Mutually exclusive events cannot happen together, so P(A or B) = P(A) + P(B)."
                ),
                "A bead cannot be both colours, so the events are mutually exclusive: add.",
                f"P = {n1}/{total} + {n2}/{total} = {_ratio(n1 + n2, total)}.",
            ],
            title="Mutually exclusive events",
        )

    if kind == 2:
        n = rng.choice([12, 15, 20, 24, 30, 36, 40, 50])
        (na, a), (nb, b) = rng.sample(_number_events(n), 2)
        both = a & b
        union = a | b
        p = Fraction(len(union), n)
        return Problem(
            f"A number is chosen at random from 1 to {n}. What is the probability that it is {na} or {nb}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "When events can happen together, take away the overlap once so it is not counted twice."
                ),
                f"{_plural(na)}: {len(a)}. {_plural(nb)}: {len(b)}. Both: {len(both)}{' (' + _list(sorted(both)) + ')' if both else ''}.",
                f"P(A or B) = P(A) + P(B) - P(A and B) = ({len(a)} + {len(b)} - {len(both)})/{n} = {_ratio(len(union), n)}.",
            ],
            title="Events that overlap",
        )

    if rng.random() < 0.5:
        ranks = [
            ("a queen", 4),
            ("a king", 4),
            ("an ace", 4),
            ("a 7", 4),
            ("a picture card", 12),
        ]
        suits = [
            ("a club", 13),
            ("a heart", 13),
            ("a red card", 26),
            ("a black card", 26),
        ]
        (rn, rc), (sn, sc) = rng.choice(ranks), rng.choice(suits)
        overlap = rc * sc // 52
        p = Fraction(rc + sc - overlap, 52)
        return Problem(
            f"A card is drawn from a pack of 52. What is the probability that it is {rn} or {sn}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "Some cards are in both groups. Take away the overlap once so it is not counted twice."
                ),
                f"P({rn[2:] if rn.startswith('a ') else rn[3:]}) = {rc}/52 and P({sn[2:]}) = {sc}/52; {overlap} {'card is' if overlap == 1 else 'cards are'} both.",
                f"P = ({rc} + {sc} - {overlap})/52 = {_ratio(rc + sc - overlap, 52)}.",
            ],
            title="Cards that overlap",
        )
    while True:
        pa, pb, pab = (
            Fraction(r(2, 8), 10),
            Fraction(r(2, 8), 10),
            Fraction(r(1, 5), 10),
        )
        p = pa + pb - pab
        if pab < min(pa, pb) and p < 1:
            break
    return Problem(
        f"P(A) = {dstr(pa)}, P(B) = {dstr(pb)} and P(A and B) = {dstr(pab)}. What is P(A or B)?",
        p,
        [
            simple(
                "Adding P(A) and P(B) counts the overlap twice, so take it away once."
            ),
            "P(A or B) = P(A) + P(B) - P(A and B).",
            f"{dstr(pa)} + {dstr(pb)} - {dstr(pab)} = {dstr(p)}.",
        ],
        title="The addition rule",
    )


def multiplication_rule(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        side = rng.choice(["head", "tail"])
        name, event = rng.choice(DIE_EVENTS)
        p = Fraction(1, 2) * Fraction(len(event), 6)
        return Problem(
            f"A coin is tossed and a die is thrown. What is the probability of a {side} and {name}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "Independent events do not affect each other, so P(A and B) = P(A) × P(B)."
                ),
                "The events are independent, so multiply.",
                f"P = 1/2 × {len(event)}/6 = {frac(p)}.",
            ],
            title="Independent events",
        )

    bag = _bag(rng, 2)
    (c1, n1), (c2, n2) = bag
    total = n1 + n2

    if kind == 1:
        p = Fraction(n1 * n1, total * total)
        return Problem(
            f"A bag has {n1} {c1} and {n2} {c2} balls. One is taken, replaced, and another taken. What is the probability that both are {c1}? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "With replacement, the ball goes back, so the second draw has the same chances as the first."
                ),
                "With replacement, the draws are independent.",
                f"P = {n1}/{total} × {n1}/{total} = {frac(p)}.",
            ],
            title="With replacement",
        )

    if kind == 2:
        if rng.random() < 0.5:
            p = Fraction(n1 * (n1 - 1), total * (total - 1))
            return Problem(
                f"A bag has {n1} {c1} and {n2} {c2} sweets. Two are taken without replacement. What is the probability that both are {c1}? Give a fraction in lowest terms.",
                frac(p),
                [
                    simple(
                        "Without replacement, the first sweet is not put back, so there is one fewer for the second draw."
                    ),
                    "Without replacement, the second draw has one fewer sweet.",
                    f"P = {n1}/{total} × {n1 - 1}/{total - 1} = {frac(p)}.",
                ],
                title="Without replacement",
            )
        p = Fraction(2 * n1 * n2, total * (total - 1))
        return Problem(
            f"A bag has {n1} {c1} and {n2} {c2} sweets. Two are taken without replacement. What is the probability of one of each colour? Give a fraction in lowest terms.",
            frac(p),
            [
                simple(
                    "There are two orders, this colour then that one, or that then this. Find each and add them."
                ),
                f"{c1.capitalize()} then {c2}: {n1}/{total} × {n2}/{total - 1}. {c2.capitalize()} then {c1}: {n2}/{total} × {n1}/{total - 1}.",
                f"Add: 2 × {n1 * n2}/{total * (total - 1)} = {frac(p)}.",
            ],
            title="One of each",
        )

    pa, pb = Fraction(r(3, 9), 10), Fraction(r(2, 9), 10)
    ask = rng.choice(["both", "at least one", "exactly one", "neither"])
    value = {
        "both": pa * pb,
        "neither": (1 - pa) * (1 - pb),
        "at least one": 1 - (1 - pa) * (1 - pb),
        "exactly one": pa * (1 - pb) + (1 - pa) * pb,
    }[ask]
    steps = {
        "both": f"P(both) = {dstr(pa)} × {dstr(pb)} = {dstr(value)}.",
        "neither": f"P(neither) = {dstr(1 - pa)} × {dstr(1 - pb)} = {dstr(value)}.",
        "at least one": f"P(neither) = {dstr(1 - pa)} × {dstr(1 - pb)} = {dstr((1 - pa) * (1 - pb))}, so P(at least one) = 1 - {dstr((1 - pa) * (1 - pb))} = {dstr(value)}.",
        "exactly one": f"P = {dstr(pa)} × {dstr(1 - pb)} + {dstr(1 - pa)} × {dstr(pb)} = {dstr(pa * (1 - pb))} + {dstr((1 - pa) * pb)} = {dstr(value)}.",
    }[ask]
    return Problem(
        f"The probabilities that Ada and Bayo hit a target are {dstr(pa)} and {dstr(pb)}, independently. What is the probability that {ask if ask != 'neither' else 'neither'} hit{'s' if ask in ('at least one', 'exactly one') else ''} it?",
        value,
        [
            simple(
                "Independent events do not affect each other, so multiply the probabilities."
            ),
            "The two shots are independent, so multiply probabilities.",
            steps,
        ],
        title="Independent events with decimals",
    )


GENERATORS = {
    "sss2_grouped_mean": _wrap(_tidy(grouped_mean), "Mean of grouped data"),
    "sss2_grouped_median_mode": _wrap(
        _tidy(grouped_median_mode), "Median and mode of grouped data"
    ),
    "sss2_cumulative_frequency": _wrap(cumulative_frequency, "Cumulative frequency"),
    "sss2_quartiles_percentiles": _wrap(
        _tidy(quartiles_percentiles), "Quartiles and percentiles"
    ),
    "sss2_dispersion": _wrap(_tidy(dispersion), "Measures of dispersion"),
    "sss2_theoretical_probability": _wrap(theoretical_probability, "Probability"),
    "sss2_addition_rule": _wrap(_tidy(addition_rule), "The addition rule"),
    "sss2_multiplication_rule": _wrap(
        _tidy(multiplication_rule), "The multiplication rule"
    ),
}
