"""Generated examples and questions: SS2 circle geometry, the sine and
cosine rules, elevation from two positions and compass bearings."""

from __future__ import annotations

import math
import random
from dataclasses import replace
from fractions import Fraction

from ..qlib import Problem, article, build, dec, dstr, frac, simple

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _terminates(value: Fraction, places: int) -> bool:
    return (value * 10**places).denominator == 1


def _tidy(maker):
    """Write exact fractional answers as decimals and re-roll a problem whose
    rounded answer ends in a trailing zero, such as 14.0 or 38.10."""

    def make(rng: random.Random, level: float) -> Problem:
        while True:
            problem = maker(rng, level)

            if isinstance(problem.answer, Fraction):
                if not _terminates(problem.answer, 4):
                    raise ValueError(f"inexact answer for {problem.prompt!r}")
                problem = replace(problem, answer=dstr(problem.answer))

            text = str(problem.answer)
            if not ("." in text and text.endswith("0")):
                return problem

    return make


def _val(value: Fraction, places: int = 1) -> tuple[str | Fraction, str, str]:
    """(answer, note for the prompt, working). Values that are exact to the
    given places are kept exact; others are rounded."""

    value = Fraction(value)

    if _terminates(value, places):
        return value, "", dstr(value)

    rounded = dec(value, places)
    note = f" Give your answer correct to {places} decimal place{'s' if places > 1 else ''}."
    shown = dstr(value) if _terminates(value, 6) else f"{dec(value, places + 3)}…"
    return rounded, note, f"{shown} ≈ {rounded}"


def _root(square: Fraction, places: int = 1) -> tuple[str | int, str, str]:
    """(answer, note, working) for √square, rounded half up without floats."""

    square = Fraction(square)
    if (
        square.denominator == 1
        and math.isqrt(square.numerator) ** 2 == square.numerator
    ):
        return math.isqrt(square.numerator), "", str(math.isqrt(square.numerator))
    scale = 10**places
    whole = (math.isqrt(math.floor(square * 4 * scale * scale)) + 1) // 2
    text = dstr(Fraction(whole, scale))
    if "." not in text:
        text += "." + "0" * places
    elif len(text.split(".")[1]) < places:
        text += "0" * (places - len(text.split(".")[1]))
    note = f" Give your answer correct to {places} decimal place{'s' if places > 1 else ''}."
    return (
        text,
        note,
        f"√{dstr(square) if _terminates(square, 6) else frac(square)} ≈ {text}",
    )


def _trig(name: str, angle: int) -> Fraction:
    """A four-figure table value, as a learner would read it."""

    raw = getattr(math, name)(math.radians(angle))
    return Fraction(dec(Fraction(raw), 4))


def _show(value: Fraction) -> str:
    return dstr(value) if _terminates(value, 4) else f"{dec(value, 3)}…"


def _tv(value: Fraction) -> str:
    return dstr(value)


def _pts(rng: random.Random, count: int) -> list[str]:
    return rng.sample(LETTERS, count)


# ----------------------------------------------------------------- chords


def _pair(rng: random.Random) -> tuple[int, int, int]:
    """(distance from centre, half chord, radius), scaled."""

    a, b, c = rng.choice(TRIPLES)
    k = rng.randint(1, 4) if c < 20 else rng.randint(1, 2)
    if rng.random() < 0.5:
        a, b = b, a
    return a * k, b * k, c * k


SAME_RADIUS = {
    5: [(3, 4), (4, 3)],
    10: [(6, 8), (8, 6)],
    13: [(5, 12), (12, 5)],
    15: [(9, 12), (12, 9)],
    17: [(8, 15), (15, 8)],
    25: [(7, 24), (24, 7), (15, 20), (20, 15)],
    26: [(10, 24), (24, 10)],
    29: [(20, 21), (21, 20)],
}


def chord_properties(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))
    d, half, radius = _pair(rng)

    if kind == 0:
        return Problem(
            f"A chord is {d} cm from the centre of a circle of radius {radius} cm. How long is the chord, in cm?",
            2 * half,
            [
                simple(
                    "The radius, half the chord and the distance from the centre make a right-angled triangle. The radius is the longest side."
                ),
                "The perpendicular from the centre bisects the chord.",
                f"Half the chord = √({radius}² - {d}²) = √{radius**2 - d**2} = {half} cm.",
                f"The chord is 2 × {half} = {2 * half} cm.",
            ],
            title="Length of a chord",
        )

    if kind == 1:
        return Problem(
            f"A chord of length {2 * half} cm is drawn in a circle of radius {radius} cm. How far is the chord from the centre, in cm?",
            d,
            [
                simple(
                    "The radius, half the chord and the distance from the centre make a right-angled triangle. Use Pythagoras."
                ),
                f"The perpendicular from the centre bisects the chord, so each half is {half} cm.",
                f"Distance = √({radius}² - {half}²) = √{radius**2 - half**2} = {d} cm.",
            ],
            title="Distance of a chord from the centre",
        )

    if kind == 2:
        return Problem(
            f"A chord of length {2 * half} cm is {d} cm from the centre of a circle. What is the radius, in cm?",
            radius,
            [
                simple(
                    "The radius, half the chord and the distance from the centre make a right-angled triangle. The radius is the longest side."
                ),
                f"Half the chord is {half} cm, and it meets the perpendicular from the centre at a right angle.",
                f"Radius = √({half}² + {d}²) = √{half**2 + d**2} = {radius} cm.",
            ],
            title="Radius from a chord",
        )

    radius = rng.choice(list(SAME_RADIUS))
    (d1, h1), (d2, h2) = rng.sample(SAME_RADIUS[radius], 2)
    k = rng.choice([1, 2]) if radius < 20 else 1
    radius, d1, h1, d2, h2 = radius * k, d1 * k, h1 * k, d2 * k, h2 * k
    same = rng.random() < 0.5
    gap = abs(d1 - d2) if same else d1 + d2
    side = "on the same side of" if same else "on opposite sides of"
    return Problem(
        f"Two parallel chords of lengths {2 * h1} cm and {2 * h2} cm lie {side} the centre of a circle of radius "
        f"{radius} cm. How far apart are they, in cm?",
        gap,
        [
            simple(
                "Find how far each chord is from the centre using Pythagoras, then decide whether to add or take away the distances."
            ),
            f"Distance of the {2 * h1} cm chord from the centre = √({radius}² - {h1}²) = {d1} cm.",
            f"Distance of the {2 * h2} cm chord from the centre = √({radius}² - {h2}²) = {d2} cm.",
            (
                f"Same side: {max(d1, d2)} - {min(d1, d2)} = {gap} cm."
                if same
                else f"Opposite sides: {d1} + {d2} = {gap} cm."
            ),
        ],
        title="Parallel chords",
    )


# ------------------------------------------------------- angle at the centre


def angle_at_centre(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b, c = _pts(rng, 3)

    if kind == 0:
        if rng.random() < 0.5:
            theta = 2 * r(20, 85)
            return Problem(
                f"O is the centre of a circle. Angle {a}O{b} = {theta}°. {c} is on the major arc. What is angle {a}{c}{b}, in degrees?",
                theta // 2,
                [
                    simple(
                        "Both angles stand on the same arc. The one at the centre is twice the one at the edge."
                    ),
                    "The angle at the centre is twice the angle at the circumference.",
                    f"Angle {a}{c}{b} = {theta} ÷ 2 = {theta // 2}°.",
                ],
                title="Angle at the centre",
            )
        x = r(15, 85)
        return Problem(
            f"{a}, {b} and {c} are on a circle with centre O, and {c} is on the major arc. Angle {a}{c}{b} = {x}°. What is angle {a}O{b}, in degrees?",
            2 * x,
            [
                simple(
                    "Both angles stand on the same arc. The one at the edge is half the one at the centre."
                ),
                "The angle at the centre is twice the angle at the circumference.",
                f"Angle {a}O{b} = 2 × {x} = {2 * x}°.",
            ],
            title="Angle at the centre",
        )

    if kind == 1:
        x = r(12, 78)
        return Problem(
            f"{a}{b} is a diameter of a circle and {c} is on the circle. Angle {a}{b}{c} = {x}°. What is angle {b}{a}{c}, in degrees?",
            90 - x,
            [
                simple(
                    "A diameter goes through the centre. The angle it makes at the edge is always 90°."
                ),
                f"The angle in a semicircle is 90°, so angle {a}{c}{b} = 90°.",
                f"Angle {b}{a}{c} = 180 - 90 - {x} = {90 - x}°.",
            ],
            title="Angle in a semicircle",
        )

    if kind == 2:
        if rng.random() < 0.5:
            reflex = 2 * r(95, 165)
            return Problem(
                f"O is the centre of a circle. The reflex angle {a}O{b} is {reflex}°. {c} is on the minor arc {a}{b}. What is angle {a}{c}{b}, in degrees?",
                reflex // 2,
                [
                    simple(
                        "When C is on the small arc, its angle stands on the big (reflex) angle at the centre, so it is half of that."
                    ),
                    f"{c} is on the minor arc, so angle {a}{c}{b} is half the reflex angle at the centre.",
                    f"Angle {a}{c}{b} = {reflex} ÷ 2 = {reflex // 2}°.",
                ],
                title="Reflex angle at the centre",
            )
        theta = 2 * r(25, 85)
        return Problem(
            f"O is the centre of a circle. Angle {a}O{b} = {theta}°. {c} is on the minor arc {a}{b}. What is angle {a}{c}{b}, in degrees?",
            180 - theta // 2,
            [
                simple(
                    "A reflex angle is more than 180°. The angles round the centre add up to 360°."
                ),
                f"The reflex angle {a}O{b} = 360 - {theta} = {360 - theta}°.",
                f"Angle {a}{c}{b} = {360 - theta} ÷ 2 = {180 - theta // 2}°.",
            ],
            title="Reflex angle at the centre",
        )

    x = r(15, 75)
    minor = rng.random() < 0.5
    answer = 90 + x if minor else 90 - x
    return Problem(
        f"O is the centre of a circle through {a} and {b}, and angle O{a}{b} = {x}°. {c} is on the {'minor' if minor else 'major'} arc. "
        f"What is angle {a}{c}{b}, in degrees?",
        answer,
        [
            simple(
                "Two radii make an isosceles triangle with the centre, so its two base angles are equal."
            ),
            f"O{a} = O{b} (radii), so angle O{b}{a} = {x}° and angle {a}O{b} = 180 - 2 × {x} = {180 - 2 * x}°.",
            (
                f"{c} is on the minor arc, so angle {a}{c}{b} = (360 - {180 - 2 * x}) ÷ 2 = {answer}°."
                if minor
                else f"Angle {a}{c}{b} = {180 - 2 * x} ÷ 2 = {answer}°."
            ),
        ],
        title="Using radii and the centre",
    )


# ------------------------------------------------- same segment and cyclic


def _quad_name(rng: random.Random) -> str:
    start = rng.randint(0, len(LETTERS) - 4)
    return LETTERS[start : start + 4]


def same_segment_cyclic(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    name = _quad_name(rng)
    p, q, s, t = name

    if kind == 0:
        x = r(40, 140)
        if rng.random() < 0.5:
            return Problem(
                f"{name} is a cyclic quadrilateral with angle {p} = {x}°. What is angle {s}, in degrees?",
                180 - x,
                [
                    simple(
                        "A cyclic quadrilateral has all four corners on the circle."
                    ),
                    "Opposite angles of a cyclic quadrilateral add up to 180°.",
                    f"Angle {s} = 180 - {x} = {180 - x}°.",
                ],
                title="Opposite angles",
            )
        y = r(20, 80)
        return Problem(
            f"{p}, {q}, {s} and {t} lie on a circle, with {s} and {t} on the same side of {p}{q}. Angle {p}{s}{q} = {y}°. What is angle {p}{t}{q}, in degrees?",
            y,
            [
                simple("Points on the same side of a chord are in the same segment."),
                "Angles in the same segment, standing on the same chord, are equal.",
                f"Angle {p}{t}{q} = {y}°.",
            ],
            title="Angles in the same segment",
        )

    if kind == 1:
        x = r(50, 130)
        e = rng.choice([v for v in LETTERS if v not in name])
        return Problem(
            f"{name} is a cyclic quadrilateral. Side {q}{s} is extended to {e}. Angle {p} = {x}°. What is the exterior angle {t}{s}{e}, in degrees?",
            x,
            [
                simple(
                    "An exterior angle is made by extending one side of the quadrilateral."
                ),
                "The exterior angle of a cyclic quadrilateral equals the interior opposite angle.",
                f"Angle {t}{s}{e} = angle {p} = {x}°.",
            ],
            title="Exterior angle of a cyclic quadrilateral",
        )

    if kind == 2:
        while True:
            m, n = r(1, 4), r(1, 4)
            x = r(10, 50)
            e1 = r(-20, 40)
            first = m * x + e1
            second = 180 - first
            e2 = second - n * x
            if 20 < first < 160 and -30 <= e2 <= 60 and (m, e1) != (n, e2):
                break

        def expr(k: int, e: int) -> str:
            lead = "x" if k == 1 else f"{k}x"
            return lead if e == 0 else f"{lead} + {e}" if e > 0 else f"{lead} - {-e}"

        return Problem(
            f"In a cyclic quadrilateral, two opposite angles are ({expr(m, e1)})° and ({expr(n, e2)})°. What is x?",
            x,
            [
                simple("Write the angle rule as an equation in x, then solve it."),
                "Opposite angles add up to 180°.",
                f"{expr(m + n, e1 + e2)} = 180, so {m + n}x = {180 - e1 - e2} and x = {x}.",
            ],
            title="Forming an equation",
        )

    a, c = r(25, 70), r(25, 70)
    return Problem(
        f"{name} is a cyclic quadrilateral. Angle {q}{p}{s} = {a}° and angle {p}{s}{q} = {c}°. What is angle {p}{t}{s}, in degrees?",
        a + c,
        [
            simple(
                "Use one angle fact at a time, and say the reason for each angle you find."
            ),
            f"In triangle {p}{q}{s}: angle {p}{q}{s} = 180 - {a} - {c} = {180 - a - c}°.",
            f"Angles {q} and {t} are opposite, so angle {p}{t}{s} = 180 - {180 - a - c} = {a + c}°.",
        ],
        title="Combining angle facts",
    )


# -------------------------------------------------------------- tangents


def tangent_properties(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b, p = _pts(rng, 3)

    if kind == 0:
        radius, t, d = _pair(rng)
        if rng.random() < 0.5:
            return Problem(
                f"A point {p} is {d} cm from the centre of a circle of radius {radius} cm. How long is the tangent from {p} to the circle, in cm?",
                t,
                [
                    simple(
                        "The radius meets the tangent at 90°, so use Pythagoras. The line to the centre is the longest side."
                    ),
                    "The tangent is perpendicular to the radius at the point of contact.",
                    f"Tangent = √({d}² - {radius}²) = √{d**2 - radius**2} = {t} cm.",
                ],
                title="Length of a tangent",
            )
        return Problem(
            f"The tangent from a point {p} to a circle of radius {radius} cm is {t} cm long. How far is {p} from the centre, in cm?",
            d,
            [
                simple(
                    "The line from the point to the centre is the longest side of the right-angled triangle."
                ),
                "The radius, the tangent and the line to the centre make a right-angled triangle.",
                f"Distance = √({radius}² + {t}²) = √{radius**2 + t**2} = {d} cm.",
            ],
            title="Distance from the centre",
        )

    if kind == 1:
        x = r(20, 150)
        if rng.random() < 0.5:
            return Problem(
                f"Two tangents from {p} touch a circle, centre O, at {a} and {b}. Angle {a}{p}{b} = {x}°. What is angle {a}O{b}, in degrees?",
                180 - x,
                [
                    simple(
                        "The shape made by the two tangents and two radii has four angles that add up to 360°."
                    ),
                    f"Angles O{a}{p} and O{b}{p} are 90°.",
                    f"In quadrilateral O{a}{p}{b}: angle {a}O{b} = 360 - 90 - 90 - {x} = {180 - x}°.",
                ],
                title="Two tangents",
            )
        return Problem(
            f"Two tangents from {p} touch a circle, centre O, at {a} and {b}. Angle {a}O{b} = {x}°. What is angle {a}{p}{b}, in degrees?",
            180 - x,
            [
                simple(
                    "The shape made by the two tangents and two radii has four angles that add up to 360°."
                ),
                f"Angles O{a}{p} and O{b}{p} are 90°.",
                f"Angle {a}{p}{b} = 360 - 90 - 90 - {x} = {180 - x}°.",
            ],
            title="Two tangents",
        )

    if kind == 2:
        if rng.random() < 0.5:
            x = r(46, 85)
            return Problem(
                f"Tangents {p}{a} and {p}{b} touch a circle at {a} and {b}. Angle {p}{a}{b} = {x}°. What is angle {a}{p}{b}, in degrees?",
                180 - 2 * x,
                [
                    simple(
                        "Two tangents from one point are the same length, so the triangle they make with the chord is isosceles."
                    ),
                    f"Tangents from one point are equal, so {p}{a} = {p}{b} and angle {p}{b}{a} = {x}°.",
                    f"Angle {a}{p}{b} = 180 - 2 × {x} = {180 - 2 * x}°.",
                ],
                title="Equal tangents",
            )
        y = 2 * r(10, 80)
        return Problem(
            f"Tangents {p}{a} and {p}{b} touch a circle at {a} and {b}. Angle {a}{p}{b} = {y}°. What is angle {p}{a}{b}, in degrees?",
            90 - y // 2,
            [
                simple(
                    "Two tangents from one point are the same length, so the base angles of the triangle are equal."
                ),
                f"{p}{a} = {p}{b}, so triangle {p}{a}{b} is isosceles.",
                f"Angle {p}{a}{b} = (180 - {y}) ÷ 2 = {90 - y // 2}°.",
            ],
            title="Equal tangents",
        )

    radius, t, d = _pair(rng)
    return Problem(
        f"Tangents {p}{a} and {p}{b} touch a circle, centre O and radius {radius} cm, at {a} and {b}. O{p} = {d} cm. "
        f"What is the area of the kite O{a}{p}{b}, in cm²?",
        radius * t,
        [
            simple(
                "The two tangents, two radii and the line to the centre make two equal right-angled triangles."
            ),
            f"{p}{a} = √({d}² - {radius}²) = {t} cm.",
            f"Triangle O{a}{p} has area ½ × {radius} × {t} = {dstr(Fraction(radius * t, 2))} cm².",
            f"The kite is two such triangles: {radius * t} cm².",
        ],
        title="Kite formed by tangents",
    )


# ------------------------------------------------------- alternate segment


def alternate_segment(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b, c, d = _pts(rng, 4)

    if kind == 0:
        x = r(25, 85)
        return Problem(
            f"The tangent at {a} makes an angle of {x}° with the chord {a}{b}. {c} is on the circle in the alternate segment. What is angle {a}{c}{b}, in degrees?",
            x,
            [
                simple(
                    "The alternate segment is the part of the circle on the other side of the chord."
                ),
                "The angle between a tangent and a chord equals the angle in the alternate segment.",
                f"Angle {a}{c}{b} = {x}°.",
            ],
            title="Alternate segment theorem",
        )

    if kind == 1:
        x = r(20, 85)
        return Problem(
            f"The tangent at {a} makes an angle of {x}° with the chord {a}{b}. What angle does {a}{b} subtend at the centre O, in degrees?",
            2 * x,
            [
                simple(
                    "Use the alternate segment theorem first, then the other angle facts."
                ),
                f"The angle in the alternate segment is {x}°.",
                f"The angle at the centre is twice that: 2 × {x} = {2 * x}°.",
            ],
            title="Tangent, chord and centre",
        )

    if kind == 2:
        x, y = r(30, 80), r(30, 80)
        return Problem(
            f"{a}, {b} and {c} lie on a circle. The tangent at {a} makes an angle of {x}° with {a}{b}, and {c} is in the alternate segment. "
            f"Angle {a}{b}{c} = {y}°. What is angle {b}{a}{c}, in degrees?",
            180 - x - y,
            [
                simple(
                    "The tangent-chord angle equals the angle in the other segment. Then use angles in a triangle."
                ),
                f"By the alternate segment theorem, angle {a}{c}{b} = {x}°.",
                f"Angle {b}{a}{c} = 180 - {x} - {y} = {180 - x - y}°.",
            ],
            title="Alternate segment in a triangle",
        )

    x = r(20, 80)
    return Problem(
        f"The tangent at {a} makes an angle of {x}° with the chord {a}{b}. {d} is on the minor arc {a}{b}, on the same side as this angle. "
        f"What is angle {a}{d}{b}, in degrees?",
        180 - x,
        [
            simple(
                "Use the alternate segment theorem, then opposite angles of a cyclic quadrilateral add up to 180°."
            ),
            f"A point {c} in the alternate segment has angle {a}{c}{b} = {x}°.",
            f"{a}{d}{b}{c} is cyclic, so angle {a}{d}{b} = 180 - {x} = {180 - x}°.",
        ],
        title="Using a cyclic quadrilateral",
    )


# -------------------------------------------------------------- sine rule

ANGLES = [20, 25, 30, 35, 40, 42, 45, 48, 50, 55, 58, 60, 64, 65, 70, 72, 75, 80, 85]


def _sin_note(*angles: int) -> str:
    return "(" + ", ".join(f"sin {x}° = {_tv(_trig('sin', x))}" for x in angles) + ")"


def sine_rule(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        A, B = rng.sample(ANGLES, 2)
        a = r(5, 30)
        sa, sb = _trig("sin", A), _trig("sin", B)
        value = a * sb / sa
        answer, note, work = _val(value)
        return Problem(
            f"In triangle ABC, A = {A}°, B = {B}° and a = {a} cm. Find b, in cm.{note} {_sin_note(A, B)}",
            answer,
            [
                simple(
                    "We know a side with its opposite angle, and the angle opposite the side we want, so use the sine rule."
                ),
                "Sine rule: b/sin B = a/sin A, so b = a sin B / sin A.",
                f"b = {a} × {_tv(sb)} ÷ {_tv(sa)} = {work} cm.",
            ],
            title="Finding a side",
        )

    if kind == 1:
        if rng.random() < 0.5:
            while True:
                a, b = r(3, 20), r(2, 30)
                if b < 2 * a:
                    break
            value = Fraction(b, 2 * a)
            return Problem(
                f"In triangle XYZ, x = {a} cm, y = {b} cm and X = 30°. What is sin Y? Give a fraction in lowest terms. (sin 30° = 0.5)",
                frac(value),
                [
                    simple(
                        "To find an angle, use the sine rule upside down: sin of each angle ÷ its opposite side."
                    ),
                    "Sine rule: sin Y / y = sin X / x.",
                    f"sin Y = {b} × 0.5 ÷ {a} = {frac(value)}.",
                ],
                title="Finding the sine of an angle",
            )
        while True:
            a, b = r(5, 25), r(2, 24)
            if b < a:
                break
        value = Fraction(b, a)
        return Problem(
            f"In triangle PQR, angle P = 90°, p = {a} cm and q = {b} cm. What is sin Q? Give a fraction in lowest terms.",
            frac(value),
            [
                simple(
                    "To find an angle, use the sine rule upside down: sin of each angle ÷ its opposite side."
                ),
                "Sine rule: sin Q / q = sin P / p, and sin 90° = 1.",
                f"sin Q = {b} × 1 ÷ {a} = {frac(value)}.",
            ],
            title="Finding the sine of an angle",
        )

    if kind == 2:
        while True:
            A, C = rng.sample(ANGLES, 2)
            B = 180 - A - C
            if 15 <= B <= 130 and B not in (90, A):
                break
        a = r(6, 40)
        sa, sb = _trig("sin", A), _trig("sin", B)
        value = a * sb / sa
        answer, note, work = _val(value)
        return Problem(
            f"In triangle ABC, A = {A}°, C = {C}° and a = {a} cm. Find b, in cm.{note} {_sin_note(A, B)}",
            answer,
            [
                simple(
                    "The sine rule needs the angle opposite each side. The three angles add up to 180°, so find the missing one first."
                ),
                f"First find B: 180 - {A} - {C} = {B}°.",
                f"b = a sin B / sin A = {a} × {_tv(sb)} ÷ {_tv(sa)} = {work} cm.",
            ],
            title="Finding the third angle first",
        )

    A = rng.choice(ANGLES + [30, 45, 60, 90, 120, 150])
    a = r(4, 30)
    sa = _trig("sin", A)
    value = a / (2 * sa)
    answer, note, work = _val(value)
    return Problem(
        f"In triangle ABC, a = {a} cm and A = {A}°. Find the radius of the circle through A, B and C, in cm.{note} (sin {A}° = {_tv(sa)})",
        answer,
        [
            simple(
                "The circumradius R is the radius of the circle through all three corners of the triangle."
            ),
            "The sine rule extends to a/sin A = 2R, where R is the circumradius.",
            f"R = {a} ÷ (2 × {_tv(sa)}) = {work} cm.",
        ],
        title="The circumradius",
    )


# ------------------------------------------------------------ cosine rule

TRIANGLES_120 = [
    (3, 5, 7),
    (7, 8, 13),
    (5, 16, 19),
    (11, 24, 31),
    (7, 33, 37),
    (13, 35, 43),
]
TRIANGLES_60 = [
    (3, 8, 7),
    (5, 8, 7),
    (5, 21, 19),
    (16, 21, 19),
    (7, 15, 13),
    (8, 15, 13),
    (11, 35, 31),
    (24, 35, 31),
]


def cosine_rule(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        b, c = rng.sample(range(3, 16), 2)
        A, cos_a = rng.choice(
            [(60, Fraction(1, 2)), (120, Fraction(-1, 2)), (90, Fraction(0))]
        )
        square = b * b + c * c - 2 * b * c * cos_a
        answer, note, work = _root(square)
        return Problem(
            f"In triangle ABC, b = {b} cm, c = {c} cm and A = {A}°. Find a, in cm.{note} (cos {A}° = {dstr(cos_a)})",
            answer,
            [
                simple(
                    "We know two sides and the angle between them, so use the cosine rule."
                ),
                "Cosine rule: a² = b² + c² - 2bc cos A.",
                f"a² = {b * b} + {c * c} - 2 × {b} × {c} × {'(' + dstr(cos_a) + ')' if cos_a < 0 else dstr(cos_a)} = {square}.",
                f"a = {work} cm.",
            ],
            title="Finding a side",
        )

    if kind == 1:
        while True:
            sides = sorted(rng.sample(range(3, 16), 3))
            if (
                sides[0] + sides[1] > sides[2]
                and sides[0] ** 2 + sides[1] ** 2 != sides[2] ** 2
            ):
                break
        x, y, z = sides
        value = Fraction(x * x + y * y - z * z, 2 * x * y)
        return Problem(
            f"A triangle has sides {x} cm, {y} cm and {z} cm. What is the cosine of the angle opposite the {z} cm side? Give a fraction in lowest terms.",
            frac(value),
            [
                simple(
                    "We know all three sides, so use the cosine rule turned round to find the angle."
                ),
                f"cos C = (a² + b² - c²) / 2ab with c = {z}.",
                f"cos C = ({x * x} + {y * y} - {z * z}) / (2 × {x} × {y}) = {x * x + y * y - z * z}/{2 * x * y}"
                + ("." if value.denominator == 2 * x * y else f" = {frac(value)}."),
            ],
            title="Finding the cosine of an angle",
        )

    if kind == 2:
        k = r(1, 3)
        if rng.random() < 0.5:
            x, y, z = (v * k for v in rng.choice(TRIANGLES_120))
            ask, angle, side = "largest angle", 120, z
        else:
            x, y, z = (v * k for v in rng.choice(TRIANGLES_60))
            ask, angle, side = f"angle opposite the {z * 1} cm side", 60, z
        value = Fraction(x * x + y * y - side * side, 2 * x * y)
        return Problem(
            f"A triangle has sides {x} cm, {y} cm and {z} cm. What is the {ask}, in degrees?",
            angle,
            [
                simple(
                    "We know all three sides, so use the cosine rule turned round. A negative cosine means an obtuse angle."
                ),
                f"cos θ = ({x}² + {y}² - {side}²) / (2 × {x} × {y}) = {x * x + y * y - side * side}/{2 * x * y} = {frac(value)}.",
                f"cos θ = {frac(value)}, so θ = {angle}°.",
            ],
            title="Finding an angle",
        )

    b, c = rng.sample(range(4, 25), 2)
    A = rng.choice([25, 35, 40, 50, 55, 65, 70, 75, 100, 110, 130, 140])
    cos_a = _trig("cos", A)
    square = b * b + c * c - 2 * b * c * cos_a
    answer, note, work = _root(square)
    return Problem(
        f"In triangle ABC, b = {b} cm, c = {c} cm and A = {A}°. Find a, in cm.{note} (cos {A}° = {_tv(cos_a)})",
        answer,
        [
            simple(
                "We know two sides and the angle between them, so use the cosine rule."
            ),
            "Cosine rule: a² = b² + c² - 2bc cos A.",
            f"a² = {b * b} + {c * c} - 2 × {b} × {c} × {'(' + _tv(cos_a) + ')' if cos_a < 0 else _tv(cos_a)} = {dstr(square)}.",
            f"a = {work} cm.",
        ],
        title="Finding a side with any angle",
    )


# --------------------------------------------------- triangle applications


def triangle_applications(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b = rng.sample(range(4, 21), 2)
        C = rng.choice([30, 150, 90])
        s = {30: Fraction(1, 2), 150: Fraction(1, 2), 90: Fraction(1)}[C]
        area = Fraction(a * b, 2) * s
        return Problem(
            f"Find the area of a triangle with sides {a} cm and {b} cm and an included angle of {C}°, in cm². (sin {C}° = {dstr(s)})",
            area,
            [
                simple(
                    "We know two sides and the angle between them, so use area = ½ab sin C."
                ),
                "Area = ½ab sin C.",
                f"Area = ½ × {a} × {b} × {dstr(s)} = {dstr(area)} cm².",
            ],
            title="Area with the included angle",
        )

    if kind == 1:
        a, b = rng.sample(range(4, 21), 2)
        C = rng.choice([35, 40, 50, 55, 65, 70, 75, 110, 125, 140])
        s = _trig("sin", C)
        if rng.random() < 0.5:
            area = Fraction(a * b, 2) * s
            answer, note, work = _val(area)
            return Problem(
                f"Find the area of a triangle with sides {a} cm and {b} cm and an included angle of {C}°, in cm².{note} (sin {C}° = {_tv(s)})",
                answer,
                [
                    simple(
                        "We know two sides and the angle between them, so use area = ½ab sin C."
                    ),
                    "Area = ½ab sin C.",
                    f"Area = ½ × {a} × {b} × {_tv(s)} = {work} cm².",
                ],
                title="Area with the included angle",
            )
        area = a * b * s
        answer, note, work = _val(area)
        return Problem(
            f"A parallelogram has sides {a} cm and {b} cm with an angle of {C}° between them. What is its area, in cm²?{note} (sin {C}° = {_tv(s)})",
            answer,
            [
                simple(
                    "A parallelogram is two equal triangles, so its area is twice ½ab sin C."
                ),
                "A diagonal cuts it into two equal triangles, so area = ab sin C.",
                f"Area = {a} × {b} × {_tv(s)} = {work} cm².",
            ],
            title="Area of a parallelogram",
        )

    if kind == 2:
        p, q = rng.sample(range(2, 15), 2)
        angle, cos_v = rng.choice([(60, Fraction(1, 2)), (120, Fraction(-1, 2))])
        square = p * p + q * q - 2 * p * q * cos_v
        answer, note, work = _root(square)
        return Problem(
            f"Two straight roads leave a junction at {angle}° to each other. Town P is {p} km along one road and town Q is {q} km along the other. "
            f"How far apart are the towns, in km?{note} (cos {angle}° = {dstr(cos_v)})",
            answer,
            [
                simple(
                    "Draw the two paths from the start. We know two sides and the angle between them, so use the cosine rule."
                ),
                "Cosine rule: PQ² = p² + q² - 2pq cos θ.",
                f"PQ² = {p * p} + {q * q} - 2 × {p} × {q} × {'(' + dstr(cos_v) + ')' if cos_v < 0 else dstr(cos_v)} = {square}.",
                f"PQ = {work} km.",
            ],
            title="Distance between towns",
        )

    while True:
        a, b = r(3, 20), r(3, 20)
        if (a * b) % 4 == 0 and a != b:
            break
    area = a * b // 4
    obtuse = rng.random() < 0.5
    return Problem(
        f"A triangle has area {area} cm², with sides {a} cm and {b} cm around an {'obtuse' if obtuse else 'acute'} angle C. "
        f"What is angle C, in degrees? (sin 30° = sin 150° = 0.5)",
        150 if obtuse else 30,
        [
            simple("Put the numbers into area = ½ab sin C, then solve for sin C."),
            f"½ × {a} × {b} × sin C = {area}, so sin C = {area} ÷ {dstr(Fraction(a * b, 2))} = 0.5.",
            f"sin C = 0.5 gives C = 30° or 150°; C is {'obtuse' if obtuse else 'acute'}, so C = {150 if obtuse else 30}°.",
        ],
        title="Finding an angle from the area",
    )


# -------------------------------------------------- elevation and depression

ROOT3 = Fraction(1732, 1000)


def elevation_two_positions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    thing = rng.choice(["building", "tower", "pole", "mast", "tree"])

    if kind == 0:
        if rng.random() < 0.5:
            h = r(8, 90)
            return Problem(
                f"The angle of elevation of the top of {article(h)} {h} m {thing} from a point on level ground is 45°. How far is the point from the foot of the {thing}, in m?",
                h,
                [
                    simple(
                        "In the right-angled triangle, tan (angle) = height ÷ distance along the ground."
                    ),
                    "tan 45° = height ÷ distance = 1.",
                    f"So the distance equals the height: {h} m.",
                ],
                title="Elevation of 45°",
            )
        d = r(10, 80)
        angle = rng.choice([25, 32, 35, 38, 40, 50, 52, 55, 58, 62])
        t = _trig("tan", angle)
        answer, note, work = _val(d * t)
        return Problem(
            f"From a point {d} m from the foot of a {thing}, the angle of elevation of its top is {angle}°. How tall is the {thing}, in m?{note} (tan {angle}° = {_tv(t)})",
            answer,
            [
                simple(
                    "In the right-angled triangle, tan (angle) = height ÷ distance along the ground."
                ),
                "tan θ = height ÷ distance, so height = distance × tan θ.",
                f"Height = {d} × {_tv(t)} = {work} m.",
            ],
            title="Height from one position",
        )

    if kind == 1:
        eye = Fraction(r(12, 18), 10)
        d = r(8, 60)
        if rng.random() < 0.5:
            return Problem(
                f"A girl's eyes are {dstr(eye)} m above level ground. She stands {d} m from a {thing} and sees its top at an angle of elevation of 45°. "
                f"How tall is the {thing}, in m?",
                eye + d,
                [
                    simple(
                        "The angle is measured from eye level, so find the height above the eyes, then add the eye height."
                    ),
                    f"Above her eye level, the {thing} rises {d} × tan 45° = {d} m.",
                    f"Height = {d} + {dstr(eye)} = {dstr(eye + d)} m.",
                ],
                title="Allowing for eye level",
            )
        angle = rng.choice([28, 34, 36, 42, 48, 54, 56])
        t = _trig("tan", angle)
        height = eye + d * t
        answer, note, work = _val(height)
        return Problem(
            f"A boy's eyes are {dstr(eye)} m above level ground. He stands {d} m from a {thing} and sees its top at an angle of elevation of {angle}°. "
            f"How tall is the {thing}, in m?{note} (tan {angle}° = {_tv(t)})",
            answer,
            [
                simple(
                    "The angle is measured from eye level, so find the height above the eyes, then add the eye height."
                ),
                f"Above eye level: {d} × {_tv(t)} = {dstr(d * t)} m.",
                f"Height = {dstr(d * t)} + {dstr(eye)} = {work} m.",
            ],
            title="Allowing for eye level",
        )

    if kind == 2:
        g = r(5, 60) * 2
        height = g * ROOT3 / 2
        answer, note, work = _val(height, 2)
        return Problem(
            f"From a point on level ground, the angle of elevation of the top of a {thing} is 30°. After walking {g} m towards it, the angle becomes 60°. "
            f"What is the height of the {thing}, in m?{note} Use √3 = 1.732.",
            answer,
            [
                simple(
                    "Two right-angled triangles share the same height. Write each ground distance using h, then use the gap between them."
                ),
                "Let the height be h. From the far point the distance is h√3; from the near point it is h/√3.",
                f"h√3 - h/√3 = {g}, so 2h/√3 = {g} and h = {g}√3/2.",
                f"h = {g} × 1.732 ÷ 2 = {work} m.",
            ],
            title="Two positions on level ground",
        )

    h = r(20, 150)
    pair = rng.choice([(45, 30), (60, 30), (60, 45)])
    near = {45: Fraction(h), 60: h * ROOT3 / 3, 30: h * ROOT3}
    near_d = {45: f"{h}", 60: f"{h}/√3 = {h}√3/3", 30: f"{h}√3"}
    side = rng.choice(["the same side", "opposite sides"])
    gap = (
        near[pair[1]] - near[pair[0]]
        if side == "the same side"
        else near[pair[1]] + near[pair[0]]
    )
    answer, note, work = _val(gap, 1)
    working = f"{_show(near[pair[1]])} {'-' if side == 'the same side' else '+'} {_show(near[pair[0]])} = {work}"
    return Problem(
        f"From the top of {article(h)} {h} m cliff, the angles of depression of two boats are {pair[0]}° and {pair[1]}°. The boats are on "
        f"{side} of the cliff, in line with its foot. How far apart are the boats, in m?{note} Use √3 = 1.732.",
        answer,
        [
            simple(
                "The angle of depression from the top equals the angle of elevation from the ground."
            ),
            "Distance from the foot = height ÷ tan(angle of depression).",
            f"Distances: {near_d[pair[0]]} m (at {pair[0]}°) and {near_d[pair[1]]} m (at {pair[1]}°).",
            f"With √3 = 1.732, the gap = {working} m.",
        ],
        title="Depression from a height",
    )


# ------------------------------------------------------------ compass

POINTS = [
    "N",
    "NNE",
    "NE",
    "ENE",
    "E",
    "ESE",
    "SE",
    "SSE",
    "S",
    "SSW",
    "SW",
    "WSW",
    "W",
    "WNW",
    "NW",
    "NNW",
]


def _three(angle: Fraction | int) -> str:
    angle = Fraction(angle) % 360
    whole = int(angle)
    rest = dstr(angle - whole)[1:] if angle != whole else ""
    return f"{whole:03d}{rest}°"


def _compass(bearing: int) -> str:
    bearing %= 360
    if bearing == 0:
        return "N"
    if bearing < 90:
        return f"N{bearing}°E"
    if bearing == 90:
        return "E"
    if bearing < 180:
        return f"S{180 - bearing}°E"
    if bearing == 180:
        return "S"
    if bearing < 270:
        return f"S{bearing - 180}°W"
    if bearing == 270:
        return "W"
    return f"N{360 - bearing}°W"


def compass_bearings(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        i = r(1, 15)
        while i % 4 == 0:
            i = r(1, 15)
        angle = Fraction(45 * i, 2)
        wrong = []
        for other in (
            360 - angle,
            angle + 90,
            angle + 45,
            angle - Fraction(45, 2),
            angle + Fraction(45, 2),
        ):
            if _three(other) != _three(angle) and _three(other) not in wrong:
                wrong.append(_three(other))
        return Problem(
            f"What is the three-figure bearing of {POINTS[i]}?",
            _three(angle),
            [
                simple(
                    "Bearings are measured clockwise from north. Each step round the 16 points is 22.5°."
                ),
                "The 16 compass points are 22.5° apart, measured clockwise from N.",
                f"{POINTS[i]} is {i} × 22.5° = {dstr(angle)}°"
                + (
                    f", written {_three(angle)}."
                    if _three(angle) != f"{dstr(angle)}°"
                    else "."
                ),
            ],
            distractors=wrong[:3],
            title="Compass points as bearings",
        )

    if kind == 1:
        b = r(1, 359)
        while b % 90 == 0:
            b = r(1, 359)
        if rng.random() < 0.5:
            return Problem(
                f"Write {_compass(b)} as a three-figure bearing.",
                _three(b),
                [
                    simple(
                        "A compass bearing starts at N or S and turns towards E or W. Change it to an angle measured clockwise from N."
                    ),
                    f"{_compass(b)} means start facing {_compass(b)[0]} and turn {_compass(b)[1:-2]}° towards {_compass(b)[-1]}.",
                    f"Measured clockwise from N, that is {_three(b)}.",
                ],
                distractors=list(
                    dict.fromkeys(
                        [
                            _three(360 - b),
                            _three(b + 180),
                            _three(b + 90),
                            _three(b + 45),
                        ]
                    )
                )[:3],
                title="Compass bearings to three-figure bearings",
            )
        return Problem(
            f"Which compass bearing is the same as {_three(b)}?",
            _compass(b),
            [
                simple(
                    "A compass bearing starts from N or S, whichever is nearer, and turns towards E or W."
                ),
                "Find the quadrant, then measure the angle from N or S.",
                f"{_three(b)} is {_compass(b)}.",
            ],
            distractors=[_compass(360 - b), _compass(b + 180), _compass(180 - b)],
            title="Three-figure bearings to compass bearings",
        )

    if kind == 2:
        i, j = rng.sample(range(16), 2)
        diff = abs(i - j) * Fraction(45, 2)
        angle = min(diff, 360 - diff)
        return Problem(
            f"What is the smaller angle between the directions {POINTS[i]} and {POINTS[j]}, in degrees?",
            angle,
            [
                simple(
                    "Change both directions to three-figure bearings, then find the difference."
                ),
                f"{POINTS[i]} is {_three(i * Fraction(45, 2))} and {POINTS[j]} is {_three(j * Fraction(45, 2))}.",
                f"The difference is {dstr(diff)}°; the smaller angle is {dstr(angle)}°.",
            ],
            title="Angles between directions",
        )

    b = r(1, 359)
    while b % 90 == 0:
        b = r(1, 359)
    p, q = rng.sample([v for v in LETTERS if v not in "NSEW"], 2)
    back = (b + 180) % 360
    return Problem(
        f"The bearing of {q} from {p} is {_compass(b)}. What is the bearing of {p} from {q}, as a compass bearing?",
        _compass(back),
        [
            simple(
                "A back bearing is the way back: the opposite direction, 180° round."
            ),
            "The back bearing points the opposite way: swap N with S and E with W, keeping the angle.",
            f"So it is {_compass(back)}.",
        ],
        distractors=[_compass(360 - b), _compass(180 - b), _compass(b)],
        title="Back bearings",
    )


GENERATORS = {
    "sss2_chord_properties": _wrap(chord_properties, "Chord properties"),
    "sss2_angle_at_centre": _wrap(angle_at_centre, "Angle at the centre"),
    "sss2_same_segment_cyclic": _wrap(same_segment_cyclic, "Cyclic quadrilaterals"),
    "sss2_tangent_properties": _wrap(tangent_properties, "Tangents"),
    "sss2_alternate_segment": _wrap(alternate_segment, "Alternate segment"),
    "sss2_sine_rule": _wrap(_tidy(sine_rule), "The sine rule"),
    "sss2_cosine_rule": _wrap(_tidy(cosine_rule), "The cosine rule"),
    "sss2_triangle_applications": _wrap(
        _tidy(triangle_applications), "Triangle problems"
    ),
    "sss2_elevation_two_positions": _wrap(
        _tidy(elevation_two_positions), "Elevation and depression"
    ),
    "sss2_compass_bearings": _wrap(_tidy(compass_bearings), "Compass bearings"),
}
