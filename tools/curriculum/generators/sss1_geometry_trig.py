"""Generated examples and questions: SS1 loci, plane geometry and
trigonometry."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, build, commas, dec, dstr, frac, simple

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _tidy(maker):
    """Re-roll a problem whose rounded answer ends in '.0'."""

    def make(rng: random.Random, level: float) -> Problem:
        while True:
            problem = maker(rng, level)

            if not str(problem.answer).endswith(".0"):
                return problem

    return make


def _cm(value: Fraction | int) -> str:
    return dstr(Fraction(value))


def _solve_step(coeff: int, const: int, value: int, letter: str) -> str:
    """'4x = 40, so x = 10.' with the coefficient made positive first."""

    if coeff < 0:
        coeff, const = -coeff, -const

    if coeff == 1:
        return f"{letter} = {const}."

    return f"{coeff}{letter} = {const}, so {letter} = {value}."


def _paren(text: str) -> str:
    return f"({text})" if text.startswith("-") else text


def _approx(value: Fraction) -> str:
    """'61.085 ≈ 61.1', or just '257.2' when nothing is rounded."""

    rounded = dec(value, 1)
    return rounded if Fraction(rounded) == value else f"{dstr(value)} ≈ {rounded}"


def _bearing(angle: int) -> str:
    return f"{angle % 360:03d}°"


# -------------------------------------------------------------------- loci


def loci(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        d = rng.choice([r(2, 15), Fraction(r(3, 29), 2)])
        if rng.random() < 0.5:
            return Problem(
                f"What is the locus of points {_cm(d)} cm from a fixed point O (in a plane)?",
                f"A circle, centre O, radius {_cm(d)} cm",
                [
                    simple(
                        "A locus is the set of all points that obey a rule. Picture every place the point could be."
                    ),
                    "Every point at a fixed distance from O lies on a circle round O.",
                    f"The radius is the distance: {_cm(d)} cm.",
                ],
                distractors=[
                    f"A circle, centre O, radius {_cm(2 * d)} cm",
                    f"A straight line {_cm(d)} cm from O",
                    f"A pair of parallel lines {_cm(d)} cm apart",
                ],
                title="Fixed distance from a point",
            )
        return Problem(
            f"A goat is tied to a post by a rope {_cm(d)} m long. What shape is the region it can graze?",
            f"A circular region, centre the post, radius {_cm(d)} m",
            [
                simple(
                    "The rope stops the goat going further than its length, but it can go anywhere closer."
                ),
                "The goat can reach every point not more than the rope's length from the post.",
                f"That is a circle of radius {_cm(d)} m and its inside.",
            ],
            distractors=[
                f"A circular region, centre the post, radius {_cm(d / 2)} m",
                f"A square region of side {_cm(d)} m",
                f"A strip {_cm(d)} m wide",
            ],
            title="Fixed distance from a point",
        )

    if kind == 1:
        d = rng.choice([r(2, 15), Fraction(r(3, 29), 2)])
        a, b = rng.sample(LETTERS, 2)
        if rng.random() < 0.5:
            return Problem(
                f"What is the locus of points {_cm(d)} cm from a straight line {a}{b} (in a plane, with {a}{b} extended both ways)?",
                f"A pair of lines parallel to {a}{b}, each {_cm(d)} cm from it",
                [
                    simple(
                        "A locus is the set of all points that obey a rule. Picture every place the point could be, on both sides."
                    ),
                    "Points at a fixed distance from a line lie on both sides of it.",
                    "So the locus is two lines parallel to it, one on each side.",
                ],
                distractors=[
                    f"One line parallel to {a}{b}, {_cm(d)} cm from it",
                    f"A circle of radius {_cm(d)} cm round {a}",
                    f"A pair of lines perpendicular to {a}{b}, {_cm(d)} cm apart",
                ],
                title="Fixed distance from a line",
            )
        return Problem(
            f"Points {a} and {b} are {_cm(2 * d)} cm apart. What is the locus of points equidistant from {a} and {b}?",
            f"The perpendicular bisector of {a}{b}",
            [
                simple(
                    "Being the same distance from two points means being exactly halfway across, all along a line."
                ),
                f"A point equally far from {a} and {b} lies on the line through the mid-point of {a}{b}, at right angles to it.",
                f"That line is the perpendicular bisector of {a}{b}.",
            ],
            distractors=[
                f"The line {a}{b}",
                f"A circle with diameter {a}{b}",
                f"A circle of radius {_cm(d)} cm round {a}",
            ],
            title="Equidistant from two points",
        )

    if kind == 2:
        p, q, s = rng.sample(LETTERS, 3)
        angle = r(20, 160)
        return Problem(
            f"Lines {p}{q} and {p}{s} meet at {p}, and angle {q}{p}{s} = {angle}°. "
            f"What is the locus of points inside angle {q}{p}{s} that are equidistant from the two lines?",
            f"The bisector of angle {q}{p}{s}",
            [
                simple(
                    "Being the same distance from two lines that meet means being in the middle of the angle between them."
                ),
                "Points equally far from two meeting lines lie on the line that halves the angle between them.",
                f"So the locus is the bisector of angle {q}{p}{s}, making {_cm(Fraction(angle, 2))}° with each line.",
            ],
            distractors=[
                f"The perpendicular bisector of {q}{s}",
                f"A line through {p} perpendicular to {p}{q}",
                f"A circle, centre {p}",
            ],
            title="Equidistant from two lines",
        )

    x, y = rng.sample(LETTERS, 2)
    gap = r(4, 16)
    if rng.random() < 0.5:
        radius = rng.choice(
            [Fraction(gap, 2) + rng.choice([-2, -1, 0, 1, 3]), Fraction(r(1, 12))]
        )
        if radius <= 0:
            radius = Fraction(gap, 2) + 1
        half = Fraction(gap, 2)
        count = 2 if radius > half else 1 if radius == half else 0
        compare = (
            "more than"
            if radius > half
            else "equal to"
            if radius == half
            else "less than"
        )
        reason = f"The radius, {_cm(radius)} cm, is {compare} {_cm(half)} cm"
        return Problem(
            f"Points {x} and {y} are {gap} cm apart. How many points are both {_cm(radius)} cm from {x} "
            f"and equidistant from {x} and {y}?",
            count,
            [
                simple(
                    "For two rules, draw both loci. The points that obey both are where the loci meet."
                ),
                f"Locus 1: a circle, centre {x}, radius {_cm(radius)} cm.",
                f"Locus 2: the perpendicular bisector of {x}{y}, which is {_cm(half)} cm from {x}.",
                f"{reason}, so they meet at {count} point{'s' if count != 1 else ''}.",
            ],
            title="Intersecting loci",
        )
    r1, r2 = r(2, 12), r(2, 12)
    count = (
        2
        if abs(r1 - r2) < gap < r1 + r2
        else 1
        if gap in (r1 + r2, abs(r1 - r2))
        else 0
    )
    if gap > r1 + r2:
        why = f"{r1} + {r2} = {r1 + r2}, less than {gap}, so the circles do not reach each other"
    elif gap == r1 + r2:
        why = f"{r1} + {r2} = {gap}, so the circles just touch"
    elif gap == abs(r1 - r2):
        why = f"The difference of the radii is {gap}, so one circle touches the other from inside"
    elif gap < abs(r1 - r2):
        why = f"The difference of the radii, {abs(r1 - r2)}, is more than {gap}, so one circle lies inside the other"
    else:
        why = f"{abs(r1 - r2)} < {gap} < {r1 + r2}, so the circles cross"
    return Problem(
        f"Points {x} and {y} are {gap} cm apart. How many points are {r1} cm from {x} and {r2} cm from {y}?",
        count,
        [
            simple(
                "For two rules, draw both loci. The points that obey both are where the loci meet."
            ),
            f"Locus 1: circle, centre {x}, radius {r1} cm. Locus 2: circle, centre {y}, radius {r2} cm.",
            f"{why}: {count} point{'s' if count != 1 else ''}.",
        ],
        title="Intersecting loci",
    )


# -------------------------------------------------------- triangle theorems


POLYGON_NAMES = {
    5: "pentagon",
    6: "hexagon",
    8: "octagon",
    9: "nonagon",
    10: "decagon",
    12: "dodecagon",
}


def triangle_theorems(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        if rng.random() < 0.5:
            a, b = r(25, 85), r(25, 85)
            return Problem(
                f"An exterior angle of a triangle is {a + b}°. One interior opposite angle is {a}°. "
                "What is the other interior opposite angle, in degrees?",
                b,
                [
                    simple(
                        "An exterior angle is made by extending one side of the triangle. The interior opposite angles are the two inside angles not next to it."
                    ),
                    "An exterior angle equals the sum of the two interior opposite angles.",
                    f"{a + b} - {a} = {b}°.",
                ],
                title="Exterior angle theorem",
            )
        base = r(20, 85)
        if rng.random() < 0.5:
            return Problem(
                f"In an isosceles triangle, each base angle is {base}°. What is the third angle, in degrees?",
                180 - 2 * base,
                [
                    simple(
                        "An isosceles triangle has two equal sides, and the two angles at the base of those sides (the base angles) are equal."
                    ),
                    "The angles of a triangle add up to 180°.",
                    f"180 - 2 × {base} = {180 - 2 * base}°.",
                ],
                title="Isosceles triangles",
            )
        apex = 180 - 2 * base
        return Problem(
            f"The angle between the equal sides of an isosceles triangle is {apex}°. "
            "What is each base angle, in degrees?",
            base,
            [
                simple(
                    "An isosceles triangle has two equal sides, and the two angles at the base of those sides (the base angles) are equal."
                ),
                "The base angles are equal and the three angles add up to 180°.",
                f"(180 - {apex}) ÷ 2 = {base}°.",
            ],
            title="Isosceles triangles",
        )

    if kind == 1:
        while True:
            parts = sorted(rng.sample(range(1, 10), 3))
            if 180 % sum(parts) == 0:
                break
        unit = 180 // sum(parts)
        ask = rng.choice(["largest", "smallest"])
        part = parts[-1] if ask == "largest" else parts[0]
        return Problem(
            f"The angles of a triangle are in the ratio {parts[0]} : {parts[1]} : {parts[2]}. "
            f"What is the {ask} angle, in degrees?",
            part * unit,
            [
                simple(
                    "When angles are in a ratio, think of them as parts. Add the parts, then share 180° equally among them."
                ),
                f"{' + '.join(map(str, parts))} = {sum(parts)} parts = 180°, so one part is {unit}°.",
                f"The {ask} angle is {part} × {unit} = {part * unit}°.",
            ],
            title="Angle sum of a triangle",
        )

    if kind == 2:
        n = rng.choice(list(POLYGON_NAMES) + [7, 11, 15, 18, 20, 24])
        name = POLYGON_NAMES.get(n, f"{n}-sided polygon")
        what = rng.choice(["sum", "interior", "exterior", "sides"])
        if what == "sum" or 360 % n:
            return Problem(
                f"What is the sum of the interior angles of {'an' if name[0] in 'aeiou' or name.startswith(('11', '18')) else 'a'} {name}, in degrees?",
                (n - 2) * 180,
                [
                    simple(
                        "A polygon with n sides can be split into n - 2 triangles from one corner, and each triangle has 180°."
                    ),
                    "Sum = (n - 2) × 180°.",
                    f"({n} - 2) × 180 = {commas((n - 2) * 180)}°.",
                ],
                title="Angles of polygons",
            )
        if what == "interior":
            return Problem(
                f"What is each interior angle of a regular {name}, in degrees?",
                180 - 360 // n,
                [
                    simple(
                        "At each corner, the interior and exterior angles make a straight line, 180°. The exterior angles of any polygon add up to 360°."
                    ),
                    f"Each exterior angle is 360 ÷ {n} = {360 // n}°.",
                    f"Interior = 180 - {360 // n} = {180 - 360 // n}°.",
                ],
                title="Angles of polygons",
            )
        if what == "exterior":
            return Problem(
                f"What is each exterior angle of a regular {name}, in degrees?",
                360 // n,
                [
                    simple(
                        "Walk all the way round a polygon and you turn through one full turn, 360°. Each turn is an exterior angle."
                    ),
                    "The exterior angles of any polygon add up to 360°.",
                    f"360 ÷ {n} = {360 // n}°.",
                ],
                title="Angles of polygons",
            )
        return Problem(
            f"Each interior angle of a regular polygon is {180 - 360 // n}°. How many sides does it have?",
            n,
            [
                simple(
                    "At each corner, the interior and exterior angles make a straight line, 180°. The exterior angles of any polygon add up to 360°."
                ),
                f"Each exterior angle is 180 - {180 - 360 // n} = {360 // n}°.",
                f"Number of sides = 360 ÷ {360 // n} = {n}.",
            ],
            title="Angles of polygons",
        )

    if kind == 3:
        while True:
            x = r(8, 30)
            k1, k2 = r(1, 4), r(1, 4)
            c1, c2 = r(-20, 30), r(-20, 30)
            first, second = k1 * x + c1, k2 * x + c2
            third = 180 - first - second
            if min(first, second, third) >= 15:
                break
        k3 = r(1, 3)
        c3 = third - k3 * x

        def term(k, c):
            return (
                f"{'' if k == 1 else k}x {'+' if c >= 0 else '-'} {abs(c)}"
                if c
                else f"{'' if k == 1 else k}x"
            )

        return Problem(
            f"The angles of a triangle are ({term(k1, c1)})°, ({term(k2, c2)})° and ({term(k3, c3)})°. What is x?",
            x,
            [
                simple(
                    "Write an equation using the fact below, then solve it like any equation."
                ),
                "The angles add up to 180°.",
                f"{k1 + k2 + k3}x {'+' if c1 + c2 + c3 >= 0 else '-'} {abs(c1 + c2 + c3)} = 180.",
                f"{k1 + k2 + k3}x = {180 - c1 - c2 - c3}, so x = {x}.",
            ],
            title="Angle sum with algebra",
        )

    while True:
        x = r(10, 35)
        k1, k2 = r(1, 3), r(1, 3)
        c1, c2 = r(-10, 25), r(-10, 25)
        a, b = k1 * x + c1, k2 * x + c2
        if a > 10 and b > 10 and a + b < 175:
            break
    k3 = k1 + k2 + r(1, 2)
    c3 = a + b - k3 * x

    def term(k, c):
        return (
            f"{'' if k == 1 else k}x {'+' if c >= 0 else '-'} {abs(c)}"
            if c
            else f"{'' if k == 1 else k}x"
        )

    return Problem(
        f"An exterior angle of a triangle is ({term(k3, c3)})°. The two interior opposite angles are "
        f"({term(k1, c1)})° and ({term(k2, c2)})°. What is the size of the exterior angle, in degrees?",
        a + b,
        [
            simple(
                "Write an equation using the fact below, then solve it like any equation."
            ),
            "Exterior angle = sum of the interior opposite angles.",
            f"{term(k3, c3)} = {term(k1 + k2, c1 + c2)}, so {k3 - k1 - k2 if k3 - k1 - k2 > 1 else ''}x = {c1 + c2 - c3} and x = {x}.",
            f"Exterior angle = {k3} × {x}"
            + (f" {'+' if c3 > 0 else '-'} {abs(c3)}" if c3 else "")
            + f" = {a + b}°.",
        ],
        title="Exterior angle with algebra",
    )


# -------------------------------------------------------- congruent triangles


def _triangles(rng: random.Random) -> tuple[str, str]:
    letters = rng.sample(LETTERS, 6)
    return "".join(letters[:3]), "".join(letters[3:])


CONDITIONS = ["SSS", "SAS", "ASA (or AAS)", "RHS"]


def congruent_triangles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    one, two = _triangles(rng)
    a, b, c = one
    d, e, f = two

    if kind == 0:
        case = rng.choice(["SSS", "SAS", "ASA", "AAS", "RHS", "SSA", "AAA"])
        s1, s2, s3 = r(3, 12), r(3, 12), r(3, 12)
        g1, g2 = r(30, 80), r(30, 80)
        if case == "SSS":
            info = f"{a}{b} = {d}{e} = {s1} cm, {b}{c} = {e}{f} = {s2} cm and {a}{c} = {d}{f} = {s3} cm"
            answer, why = "SSS", "Three pairs of sides are equal."
        elif case == "SAS":
            info = f"{a}{b} = {d}{e} = {s1} cm, {b}{c} = {e}{f} = {s2} cm and angle {b} = angle {e} = {g1}°"
            answer, why = (
                "SAS",
                f"Two sides and the angle between them ({b} and {e}) are equal.",
            )
        elif case == "ASA":
            info = f"angle {a} = angle {d} = {g1}°, angle {b} = angle {e} = {g2}° and {a}{b} = {d}{e} = {s1} cm"
            answer, why = (
                "ASA (or AAS)",
                "Two angles and a corresponding side are equal.",
            )
        elif case == "AAS":
            info = f"angle {a} = angle {d} = {g1}°, angle {b} = angle {e} = {g2}° and {b}{c} = {e}{f} = {s1} cm"
            answer, why = (
                "ASA (or AAS)",
                "Two angles and a corresponding side are equal.",
            )
        elif case == "RHS":
            hyp = s1 + s2
            info = f"angle {b} = angle {e} = 90°, {a}{c} = {d}{f} = {hyp} cm and {a}{b} = {d}{e} = {min(s1, s2)} cm"
            answer, why = "RHS", "Right angle, hypotenuse and one other side are equal."
        elif case == "SSA":
            info = f"{a}{b} = {d}{e} = {s1} cm, {b}{c} = {e}{f} = {s2} cm and angle {c} = angle {f} = {g1}°"
            answer, why = (
                "Not enough to prove congruence",
                "The equal angle is not between the equal sides (SSA), which does not fix the triangle.",
            )
        else:
            info = f"angle {a} = angle {d} = {g1}°, angle {b} = angle {e} = {g2}° and angle {c} = angle {f} = {180 - g1 - g2}°"
            answer, why = (
                "Not enough to prove congruence",
                "Equal angles alone (AAA) give similar triangles, which may differ in size.",
            )
        options = [*CONDITIONS, "Not enough to prove congruence"]
        return Problem(
            f"In triangles {one} and {two}, {info}. Which condition proves them congruent?",
            answer,
            [
                simple(
                    "Check what is given: sides (S), angles (A), a right angle and hypotenuse (RHS). The angle in SAS must be between the two sides."
                ),
                why,
                f"So the answer is: {answer}.",
            ],
            distractors=[item for item in options if item != answer],
            title="Conditions for congruence",
        )

    if kind == 1:
        i, j = rng.sample(range(3), 2)
        side = one[min(i, j)] + one[max(i, j)]
        answer = two[min(i, j)] + two[max(i, j)]
        wrong = {two[k] + two[m] for k in range(3) for m in range(k + 1, 3)} - {answer}
        if rng.random() < 0.5:
            return Problem(
                f"Triangle {one} ≡ triangle {two}. Which side is equal to {side}?",
                answer,
                [
                    f"Matching letters are in the same order: {a} ↔ {d}, {b} ↔ {e}, {c} ↔ {f}.",
                    f"So {side} matches {answer}.",
                ],
                distractors=[*sorted(wrong), one[3 - i - j] + one[max(i, j)]],
                title="Corresponding parts",
            )
        k = rng.randrange(3)
        return Problem(
            f"Triangle {one} ≡ triangle {two}. Which angle is equal to angle {one[k]}?",
            f"Angle {two[k]}",
            [
                f"Matching letters are in the same order: {a} ↔ {d}, {b} ↔ {e}, {c} ↔ {f}.",
                f"So angle {one[k]} matches angle {two[k]}.",
            ],
            distractors=[f"Angle {two[m]}" for m in range(3) if m != k]
            + [f"Angle {one[(k + 1) % 3]}"],
            title="Corresponding parts",
        )

    if kind == 2:
        g1, g2 = r(30, 80), r(30, 80)
        s1, s2 = r(4, 15), r(4, 15)
        if rng.random() < 0.5:
            return Problem(
                f"Triangle {one} ≡ triangle {two}. Angle {a} = {g1}° and angle {b} = {g2}°. What is angle {f}, in degrees?",
                180 - g1 - g2,
                [
                    simple(
                        "In congruent triangles, matching angles and sides are equal. The order of the letters tells you which match."
                    ),
                    f"Angle {f} matches angle {c}.",
                    f"Angle {c} = 180 - {g1} - {g2} = {180 - g1 - g2}°, so angle {f} = {180 - g1 - g2}°.",
                ],
                title="Using congruence",
            )
        s3 = r(abs(s1 - s2) + 1, s1 + s2 - 1)
        return Problem(
            f"Triangle {one} ≡ triangle {two}. {a}{b} = {s1} cm, {b}{c} = {s2} cm and the perimeter of "
            f"{one} is {s1 + s2 + s3} cm. What is {d}{f}, in cm?",
            s3,
            [
                simple(
                    "Congruent triangles have the same perimeter, because all three sides match. Find the missing side from the perimeter."
                ),
                f"{a}{c} = {s1 + s2 + s3} - {s1} - {s2} = {s3} cm.",
                f"{d}{f} matches {a}{c}, so {d}{f} = {s3} cm.",
            ],
            title="Using congruence",
        )

    x = r(3, 12)
    k1, k2 = r(2, 5), r(1, 3)
    if k1 == k2:
        k1 += 1
    c2 = r(1, 15)
    c1 = k2 * x + c2 - k1 * x
    side = k1 * x + c1
    if side <= 0:
        c2 += 1 - side
        c1 = k2 * x + c2 - k1 * x
        side = k1 * x + c1
    left = f"{k1}x {'+' if c1 >= 0 else '-'} {abs(c1)}" if c1 else f"{k1}x"
    right = f"{'' if k2 == 1 else k2}x + {c2}"
    return Problem(
        f"Triangle {one} ≡ triangle {two}. {a}{b} = ({left}) cm and {d}{e} = ({right}) cm. How long is {a}{b}, in cm?",
        side,
        [
            simple(
                "In congruent triangles, matching sides are equal. Write an equation and solve it."
            ),
            f"{a}{b} and {d}{e} are corresponding sides, so {left} = {right}.",
            _solve_step(k1 - k2, c2 - c1, x, "x"),
            f"{a}{b} = {k1} × {x} {'+' if c1 >= 0 else '-'} {abs(c1)} = {side} cm.",
        ],
        title="Using congruence",
    )


# ------------------------------------------------ parallelograms and intercepts


def parallelograms_intercept(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    names = rng.sample(LETTERS, 4)
    w, x, y, _z = names
    shape = "".join(names)

    if kind == 0:
        angle = r(40, 140)
        if angle == 90:
            angle = 95
        choice = rng.randrange(3)
        if choice == 0:
            return Problem(
                f"In parallelogram {shape}, angle {w} = {angle}°. What is angle {y}, in degrees?",
                angle,
                [
                    simple(
                        "A parallelogram has two pairs of parallel sides. Its opposite angles are equal."
                    ),
                    "Opposite angles of a parallelogram are equal.",
                    f"Angle {y} = angle {w} = {angle}°.",
                ],
                title="Angles of a parallelogram",
            )
        if choice == 1:
            return Problem(
                f"In parallelogram {shape}, angle {w} = {angle}°. What is angle {x}, in degrees?",
                180 - angle,
                [
                    simple(
                        "Next to each other (adjacent) angles in a parallelogram sit between parallel lines, so they add up to 180°."
                    ),
                    "Adjacent angles of a parallelogram add up to 180°.",
                    f"Angle {x} = 180 - {angle} = {180 - angle}°.",
                ],
                title="Angles of a parallelogram",
            )
        diag = rng.choice([r(6, 30), Fraction(r(13, 59), 2)])
        o = rng.choice([letter for letter in LETTERS if letter not in names])
        return Problem(
            f"In parallelogram {shape}, the diagonals meet at {o} and {w}{y} = {_cm(diag)} cm. What is {w}{o}, in cm?",
            _cm(diag / 2),
            [
                simple(
                    "Bisect means cut exactly in half. Each diagonal cuts the other into two equal parts."
                ),
                "The diagonals of a parallelogram bisect each other.",
                f"{w}{o} = {_cm(diag)} ÷ 2 = {_cm(diag / 2)} cm.",
            ],
            title="Diagonals of a parallelogram",
        )

    p, q, s = names[:3]
    m, n = rng.sample([letter for letter in LETTERS if letter not in names], 2)

    if kind == 1:
        base = rng.choice([r(6, 30), Fraction(r(13, 59), 2)])
        if rng.random() < 0.5:
            return Problem(
                f"{m} and {n} are the mid-points of sides {p}{q} and {p}{s} of triangle {p}{q}{s}. "
                f"If {q}{s} = {_cm(base)} cm, what is {m}{n}, in cm?",
                _cm(base / 2),
                [
                    simple(
                        "The mid-point of a side is the point exactly halfway along it."
                    ),
                    "The line joining the mid-points of two sides is parallel to the third side and half as long.",
                    f"{m}{n} = {_cm(base)} ÷ 2 = {_cm(base / 2)} cm.",
                ],
                title="Mid-point theorem",
            )
        return Problem(
            f"{m} and {n} are the mid-points of sides {p}{q} and {p}{s} of triangle {p}{q}{s}. "
            f"If {m}{n} = {_cm(base)} cm, what is {q}{s}, in cm?",
            _cm(base * 2),
            [
                simple(
                    "The mid-point of a side is the point exactly halfway along it."
                ),
                "The line joining the mid-points of two sides is half as long as the third side.",
                f"{q}{s} = 2 × {_cm(base)} = {_cm(base * 2)} cm.",
            ],
            title="Mid-point theorem",
        )

    if kind == 2:
        while True:
            ad, db, ae = r(2, 12), r(2, 15), r(2, 12)
            if (ae * db) % ad == 0 and ad != ae:
                break
        ec = ae * db // ad
        return Problem(
            f"In triangle {p}{q}{s}, {m}{n} is parallel to {q}{s}, with {m} on {p}{q} and {n} on {p}{s}. "
            f"{p}{m} = {ad} cm, {m}{q} = {db} cm and {p}{n} = {ae} cm. What is {n}{s}, in cm?",
            ec,
            [
                simple(
                    "A line parallel to one side of a triangle cuts the other two sides in the same ratio. Write the ratio, then solve."
                ),
                f"The parallel line cuts the sides in the same ratio: {p}{m} : {m}{q} = {p}{n} : {n}{s}.",
                f"{ad} : {db} = {ae} : {n}{s}, so {n}{s} = {ae} × {db} ÷ {ad} = {ec} cm.",
            ],
            title="Intercept theorem",
        )

    t = r(8, 25)
    k1, k2 = r(2, 5), r(1, 4)
    if k1 == k2:
        k1 += 1

    def term(k, c):
        lead = "" if k == 1 else str(k)
        return f"{lead}t {'+' if c > 0 else '-'} {abs(c)}" if c else f"{lead}t"

    if rng.random() < 0.5:
        angle = rng.choice([r(50, 85), r(95, 130)])
        c1, c2 = angle - k1 * t, angle - k2 * t
        return Problem(
            f"In parallelogram {shape}, angle {w} = ({term(k1, c1)})° and angle {y} = ({term(k2, c2)})°. What is t?",
            t,
            [
                simple(
                    "Opposite angles of a parallelogram are equal, so you can make an equation."
                ),
                f"Angles {w} and {y} are opposite, so {term(k1, c1)} = {term(k2, c2)}.",
                _solve_step(k1 - k2, c2 - c1, t, "t"),
            ],
            title="Parallelogram algebra",
        )
    angle = rng.choice([r(30, 85), r(95, 150)])
    c1, c2 = angle - k1 * t, 180 - angle - k2 * t
    return Problem(
        f"In parallelogram {shape}, angle {w} = ({term(k1, c1)})° and angle {x} = ({term(k2, c2)})°. What is t?",
        t,
        [
            simple(
                "Next to each other (adjacent) angles of a parallelogram add up to 180°, so you can make an equation."
            ),
            f"Angles {w} and {x} are adjacent, so they add up to 180°.",
            f"{term(k1 + k2, c1 + c2)} = 180, so {term(k1 + k2, 0)} = {180 - c1 - c2} and t = {t}.",
        ],
        title="Parallelogram algebra",
    )


# ------------------------------------------------------------ special angles

# Each exact value is c√r with r in {1, 2, 3}.
SPECIAL = {
    ("sin", 30): (Fraction(1, 2), 1),
    ("sin", 45): (Fraction(1, 2), 2),
    ("sin", 60): (Fraction(1, 2), 3),
    ("cos", 30): (Fraction(1, 2), 3),
    ("cos", 45): (Fraction(1, 2), 2),
    ("cos", 60): (Fraction(1, 2), 1),
    ("tan", 30): (Fraction(1, 3), 3),
    ("tan", 45): (Fraction(1), 1),
    ("tan", 60): (Fraction(1), 3),
}


def _surd(coeff: Fraction, root: int) -> str:
    """Write c√r: 1/2, √3/2, √3/3, 2√3, -√2/2."""

    if root == 1:
        return frac(coeff)

    sign = "-" if coeff < 0 else ""
    coeff = abs(coeff)
    top = "" if coeff.numerator == 1 else str(coeff.numerator)
    bottom = "" if coeff.denominator == 1 else f"/{coeff.denominator}"
    return f"{sign}{top}√{root}{bottom}"


def _exact(name: str, angle: int) -> str:
    return _surd(*SPECIAL[(name, angle)])


ALL_EXACT = ["1/2", "√2/2", "√3/2", "√3/3", "1", "√3"]


def special_angles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    name, angle = rng.choice(list(SPECIAL))

    if kind == 0:
        value = _exact(name, angle)
        if rng.random() < 0.5:
            return Problem(
                f"What is the exact value of {name} {angle}°?",
                value,
                [
                    simple(
                        "Exact values use fractions and square roots, not rounded decimals."
                    ),
                    "Use the half-equilateral triangle (sides 1, √3, 2) for 30° and 60°, and the right isosceles triangle (sides 1, 1, √2) for 45°.",
                    f"{name} {angle}° = {value}.",
                ],
                distractors=[item for item in ALL_EXACT if item != value],
                title="Exact values",
            )
        options = [f"{angle2}°" for angle2 in (30, 45, 60)] + ["90°"]
        return Problem(
            f"For which acute angle θ is {name} θ = {value}?",
            f"{angle}°",
            [
                simple(
                    "Use the table of exact values backwards: which angle gives this value?"
                ),
                f"{name} {angle}° = {value}.",
                f"So θ = {angle}°.",
            ],
            distractors=[item for item in options if item != f"{angle}°"],
            title="Angles from exact values",
        )

    if kind == 1:
        k = r(2, 12)
        other = rng.choice(
            [
                key
                for key in SPECIAL
                if SPECIAL[key][1] == SPECIAL[(name, angle)][1] and key != (name, angle)
            ]
        )
        c1, r1 = SPECIAL[(name, angle)]
        c2, _ = SPECIAL[other]
        value = k * c1 * c2 * r1
        return Problem(
            f"Find the exact value of {k} {name} {angle}° × {other[0]} {other[1]}°. Give a fraction or whole number.",
            frac(value),
            [
                simple(
                    "Replace each ratio by its exact value, then multiply. √3 × √3 = 3."
                ),
                f"{name} {angle}° = {_exact(name, angle)} and {other[0]} {other[1]}° = {_exact(*other)}.",
                f"{k} × {_exact(name, angle)} × {_exact(*other)} = {frac(value)}.",
            ],
            title="Products of exact values",
        )

    if kind == 2:
        k1, k2 = r(1, 6), r(1, 6)
        other = rng.choice(list(SPECIAL))
        c1, r1 = SPECIAL[(name, angle)]
        c2, r2 = SPECIAL[other]
        sq1, sq2 = c1 * c1 * r1, c2 * c2 * r2
        value = k1 * sq1 + k2 * sq2
        t1 = f"{'' if k1 == 1 else k1} {name}² {angle}°".strip()
        t2 = f"{'' if k2 == 1 else k2} {other[0]}² {other[1]}°".strip()
        return Problem(
            f"Find the exact value of {t1} + {t2}. Give a fraction or whole number.",
            frac(value),
            [
                simple(
                    "sin² θ means (sin θ)². Square the exact value: (√3/2)² = 3/4, for example."
                ),
                f"{name}² {angle}° = ({_exact(name, angle)})² = {frac(sq1)}; {other[0]}² {other[1]}° = ({_exact(*other)})² = {frac(sq2)}.",
                f"{k1} × {frac(sq1)} + {k2} × {frac(sq2)} = {frac(value)}.",
            ],
            title="Squares of exact values",
        )

    length = 2 * r(3, 20)
    thing, angle = rng.choice(
        [
            ("kite string", 30),
            ("ladder", 60),
            ("rope", 30),
            ("ramp", 30),
            ("ladder", 45),
        ]
    )
    if angle == 30:
        return Problem(
            f"A {thing} {length} m long makes an angle of 30° with the level ground. How high does its top end reach, in m?",
            length // 2,
            [
                simple(
                    "The length is the hypotenuse and the height is opposite the angle, so height = hypotenuse × sin."
                ),
                "Height = length × sin 30°.",
                f"{length} × 1/2 = {length // 2} m.",
            ],
            title="Using exact values",
        )
    if angle == 60:
        half = length // 2
        return Problem(
            f"A {thing} {length} m long leans against a wall at 60° to the ground. How high up the wall does it reach? Give the exact value in m.",
            f"{half}√3",
            [
                simple(
                    "The length is the hypotenuse and the height is opposite the angle, so height = hypotenuse × sin."
                ),
                "Height = length × sin 60°.",
                f"{length} × √3/2 = {half}√3 m.",
            ],
            distractors=[f"{half}", f"{length}√3", f"{half}√2"],
            title="Using exact values",
        )
    return Problem(
        f"A {thing} reaches {length} m up a wall and makes 45° with the ground. How far is its foot from the wall, in m?",
        length,
        [
            simple(
                "tan = opposite ÷ adjacent. tan 45° = 1, so the height equals the distance."
            ),
            "tan 45° = height ÷ distance = 1.",
            f"So the distance equals the height: {length} m.",
        ],
        title="Using exact values",
    )


# ------------------------------------------------------- angles 0° to 360°

QUADRANTS = {
    1: ("First (0° to 90°)", "+", "+", "+"),
    2: ("Second (90° to 180°)", "+", "-", "-"),
    3: ("Third (180° to 270°)", "-", "-", "+"),
    4: ("Fourth (270° to 360°)", "-", "+", "-"),
}


def _quadrant(angle: int) -> int:
    return 1 + angle // 90


def _related(angle: int) -> int:
    quadrant = _quadrant(angle)
    return [angle, 180 - angle, angle - 180, 360 - angle][quadrant - 1]


def trig_0_to_360(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    name = rng.choice(["sin", "cos", "tan"])
    index = {"sin": 1, "cos": 2, "tan": 3}[name]

    if kind == 0:
        angle = rng.choice([r(91, 179), r(181, 269), r(271, 359)])
        quadrant = _quadrant(angle)
        sign = QUADRANTS[quadrant][index]
        return Problem(
            f"Is {name} {angle}° positive or negative?",
            "Positive" if sign == "+" else "Negative",
            [
                simple(
                    "Going anticlockwise from 0°, the ratios that are positive in each quadrant are: All, Sine, Tan, Cos."
                ),
                f"{angle}° is in the {QUADRANTS[quadrant][0].split()[0].lower()} quadrant.",
                f"There, {name} is {'positive' if sign == '+' else 'negative'} (All, Sine, Tan, Cos).",
            ],
            distractors=["Positive", "Negative", "Zero"],
            title="Signs in the four quadrants",
        )

    if kind == 1:
        angle = rng.choice([r(91, 179), r(181, 269), r(271, 359)])
        acute = _related(angle)
        quadrant = _quadrant(angle)
        sign = QUADRANTS[quadrant][index]
        answer = f"{'' if sign == '+' else '-'}{name} {acute}°"
        flip = f"{'-' if sign == '+' else ''}{name} {acute}°"
        swap = 90 - acute if acute != 45 else 55
        return Problem(
            f"Which is equal to {name} {angle}°?",
            answer,
            [
                simple(
                    "The related acute angle is the angle to the nearest part of the x-axis: 180° - θ, θ - 180° or 360° - θ."
                ),
                f"{angle}° is in the {QUADRANTS[quadrant][0].split()[0].lower()} quadrant; its acute angle with the x-axis is {acute}°.",
                f"{name} is {'positive' if sign == '+' else 'negative'} there, so {name} {angle}° = {answer}.",
            ],
            distractors=[
                flip,
                f"{'' if sign == '+' else '-'}{name} {swap}°",
                f"{'-' if sign == '+' else ''}{name} {swap}°",
            ],
            title="Related acute angles",
        )

    if kind == 2:
        acute = rng.choice([30, 45, 60])
        quadrant = r(2, 4)
        angle = [acute, 180 - acute, 180 + acute, 360 - acute][quadrant - 1]
        coeff, root = SPECIAL[(name, acute)]
        sign = QUADRANTS[quadrant][index]
        value = _surd(coeff if sign == "+" else -coeff, root)
        pool = [_surd(c, rt) for c, rt in {SPECIAL[(name, a)] for a in (30, 45, 60)}]
        options = pool + [f"-{item}" for item in pool]
        flipped = value[1:] if value.startswith("-") else f"-{value}"
        return Problem(
            f"What is the exact value of {name} {angle}°?",
            value,
            [
                simple(
                    "Find the quadrant, find the acute angle to the x-axis, use its exact value, then give it the sign for that quadrant (All, Sine, Tan, Cos)."
                ),
                f"{name} {angle}° = {'' if sign == '+' else '-'}{name} {acute}° ({QUADRANTS[quadrant][0].split()[0].lower()} quadrant).",
                f"{name} {acute}° = {_exact(name, acute)}, so {name} {angle}° = {value}.",
            ],
            distractors=[
                flipped,
                *[item for item in options if item not in (value, flipped)],
            ],
            title="Exact values of larger angles",
        )

    acute = rng.choice([30, 45, 60, 20, 40, 50, 70])
    name = rng.choice(["sin", "cos"])
    negative = rng.random() < 0.5
    if acute in (30, 45, 60):
        coeff, root = SPECIAL[(name, acute)]
        shown = _surd(-coeff if negative else coeff, root)
    else:
        value = (
            math.sin(math.radians(acute))
            if name == "sin"
            else math.cos(math.radians(acute))
        )
        shown = ("-" if negative else "") + dec(Fraction(value), 3)
    candidates = {
        ("sin", False): (acute, 180 - acute),
        ("sin", True): (180 + acute, 360 - acute),
        ("cos", False): (acute, 360 - acute),
        ("cos", True): (180 - acute, 180 + acute),
    }
    solutions = candidates[(name, negative)]
    answer = f"x = {solutions[0]}° or {solutions[1]}°"
    wrong = {f"x = {p}° or {q}°" for p, q in candidates.values() if (p, q) != solutions}
    wrong |= {f"x = {acute}° or {180 + acute}°"}
    wrong.discard(answer)
    return Problem(
        f"Solve {name} x = {shown} for 0° ≤ x ≤ 360°.",
        answer,
        [
            simple(
                "Find the acute angle first, ignoring any minus sign. Then use All, Sine, Tan, Cos to find the two quadrants where the ratio has the right sign."
            ),
            f"The acute angle with {name} = {shown.lstrip('-')} is {acute}°.",
            f"{name} is {'negative' if negative else 'positive'} in the "
            + {
                ("sin", False): "first and second",
                ("sin", True): "third and fourth",
                ("cos", False): "first and fourth",
                ("cos", True): "second and third",
            }[(name, negative)]
            + " quadrants.",
            f"So {answer}.",
        ],
        distractors=sorted(wrong),
        title="Solving trigonometric equations",
    )


# -------------------------------------------------------------- trig graphs


def _wave(a: int, name: str, c: int = 0) -> str:
    lead = "" if a == 1 else "-" if a == -1 else str(a)
    tail = f" {'+' if c > 0 else '-'} {abs(c)}" if c else ""
    return f"y = {lead}{'' if lead in ('', '-') else ' '}{name} x{tail}".replace(
        "y = - ", "y = -"
    )


EXACT_SIN = {
    0: 0,
    30: Fraction(1, 2),
    90: 1,
    150: Fraction(1, 2),
    180: 0,
    210: Fraction(-1, 2),
    270: -1,
    330: Fraction(-1, 2),
    360: 0,
}
EXACT_COS = {
    0: 1,
    60: Fraction(1, 2),
    90: 0,
    120: Fraction(-1, 2),
    180: -1,
    240: Fraction(-1, 2),
    270: 0,
    300: Fraction(1, 2),
    360: 1,
}


def trig_graphs(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    name = rng.choice(["sin", "cos"])

    if kind == 0:
        a = r(2, 9)
        c = rng.choice([0, 0, r(-6, 6)])
        ask = rng.choice(["maximum", "minimum"])
        value = a + c if ask == "maximum" else c - a
        return Problem(
            f"What is the {ask} value of {_wave(a, name, c)}?",
            value,
            [
                simple(
                    "sin x and cos x always stay between -1 and 1. Multiply and add to see how far the expression can go."
                ),
                f"{name} x goes from -1 to 1.",
                f"So {a} {name} x goes from -{a} to {a}"
                + (f", and adding {c} gives {c - a} to {a + c}." if c else "."),
                f"The {ask} is {value}.",
            ],
            title="Maximum and minimum",
        )

    if kind == 1:
        a = rng.choice([r(1, 9), -r(1, 9)])
        ask = rng.choice(["maximum", "minimum"])
        top = {"sin": 90, "cos": 0}[name]
        bottom = {"sin": 270, "cos": 180}[name]
        high = ask == "maximum"
        at = top if high == (a > 0) else bottom
        answer = f"x = {at}°" + (" and x = 360°" if at == 0 else "")
        options = ["x = 90°", "x = 180°", "x = 270°", "x = 0° and x = 360°"]
        return Problem(
            f"For 0° ≤ x ≤ 360°, where does {_wave(a, name)} reach its {ask}?",
            answer,
            [
                simple(
                    "sin x is 1 at 90° and -1 at 270°. cos x is 1 at 0° (and 360°) and -1 at 180°."
                ),
                f"{name} x is largest (1) at x = {top}°"
                + (" and 360°" if top == 0 else "")
                + f" and smallest (-1) at x = {bottom}°.",
                f"The coefficient is {a}, so the {ask} of y comes at the {'same' if a > 0 else 'opposite'} place: {answer}.",
            ],
            distractors=[item for item in options if item != answer],
            title="Where the maximum and minimum occur",
        )

    if kind == 2:
        table = EXACT_SIN if name == "sin" else EXACT_COS
        x = rng.choice([key for key, value in table.items() if value not in (0,)])
        a = 2 * r(1, 9) * rng.choice([1, 1, -1])
        value = a * table[x]
        return Problem(
            f"For {_wave(a, name)}, what is y when x = {x}°?",
            dstr(Fraction(value)),
            [
                simple(
                    "Read the value from the table, then put it into the expression."
                ),
                f"{name} {x}° = {dstr(Fraction(table[x]))}.",
                f"y = {a} × {_paren(dstr(Fraction(table[x])))} = {dstr(Fraction(value))}.",
            ],
            title="Reading values",
        )

    a = r(2, 9)
    b = rng.choice([r(-a, a), a, -a, 0, a + r(1, 4)])
    t = Fraction(b, a)
    cuts = (
        f"The line y = {frac(t)} cuts the curve y = {name} x twice between 0° and 360°"
    )
    if abs(t) > 1:
        count, why = 0, f"{name} x is never outside -1 to 1, so there is no solution"
    elif name == "sin":
        count, why = {
            1: (1, "Only x = 90° works"),
            -1: (1, "Only x = 270° works"),
            0: (3, "x = 0°, 180° and 360° all work"),
        }.get(t, (2, cuts))
    else:
        count, why = {
            1: (2, "x = 0° and 360° both work"),
            -1: (1, "Only x = 180° works"),
            0: (2, "x = 90° and 270° both work"),
        }.get(t, (2, cuts))
    return Problem(
        f"How many solutions does {a} {name} x = {b} have for 0° ≤ x ≤ 360°?",
        count,
        [
            (
                f"{name} x = 0."
                if not b
                else f"{name} x = {b}/{a}."
                if frac(t) == f"{b}/{a}"
                else f"{name} x = {b}/{a} = {frac(t)}."
            ),
            f"{why}. Number of solutions: {count}.",
        ],
        title="Counting solutions from the graph",
    )


# -------------------------------------------------------------- bearings


TABLE = {
    20: ("0.342", "0.940"),
    25: ("0.423", "0.906"),
    30: ("0.5", "0.866"),
    35: ("0.574", "0.819"),
    40: ("0.643", "0.766"),
    50: ("0.766", "0.643"),
    55: ("0.819", "0.574"),
    60: ("0.866", "0.5"),
    70: ("0.940", "0.342"),
}
TRIPLES = [
    (3, 4, 5),
    (5, 12, 13),
    (8, 15, 17),
    (7, 24, 25),
    (6, 8, 10),
    (9, 12, 15),
    (20, 21, 29),
]


def bearings_trigonometry(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b = rng.sample(LETTERS, 2)

    if kind == 0:
        angle = r(1, 359)
        while angle % 90 == 0:
            angle = r(1, 359)
        back = (angle + 180) % 360
        return Problem(
            f"The bearing of {b} from {a} is {_bearing(angle)}. What is the bearing of {a} from {b}?",
            _bearing(back),
            [
                simple(
                    "A back bearing is the bearing for the journey back. Turning round means turning through 180°."
                ),
                "The back bearing differs by 180°.",
                f"{angle} {'+' if angle < 180 else '-'} 180 = {back}, so the bearing is {_bearing(back)}.",
            ],
            distractors=[
                _bearing(360 - angle),
                _bearing(angle + 90),
                _bearing(back + 10),
            ],
            title="Back bearings",
        )

    if kind == 1:
        p, q, h = rng.choice(TRIPLES)
        k = r(1, 4)
        d1, d2 = rng.choice(
            [("north", "east"), ("south", "west"), ("north", "west"), ("south", "east")]
        )
        mover = rng.choice(
            ["A cyclist rides", "A boat sails", "A hiker walks", "A car drives"]
        )
        return Problem(
            f"{mover} {p * k} km due {d1}, then {q * k} km due {d2}. How far is it from the start, in km?",
            h * k,
            [
                simple(
                    "Draw the two legs. They meet at a right angle, so the distance from the start is the hypotenuse."
                ),
                "The two legs are at right angles.",
                f"Distance = √({p * k}² + {q * k}²) = √{(p * k) ** 2 + (q * k) ** 2} = {h * k} km.",
            ],
            title="Distance from two legs",
        )

    angle = rng.choice(list(TABLE))
    d = rng.choice([r(5, 60) * 10, r(4, 40) * 5])
    s, c = TABLE[angle]

    if kind == 2:
        ask = rng.choice(["north", "east"])
        ratio, value = ("cos", c) if ask == "north" else ("sin", s)
        exact = Fraction(d) * Fraction(value)
        return Problem(
            f"A plane flies {d} km on a bearing of {_bearing(angle)}. How far {ask} of its start is it, in km, "
            f"correct to 1 decimal place? ({ratio} {angle}° = {value})",
            dec(exact, 1),
            [
                simple(
                    "Draw a north line at the start. The journey is the hypotenuse; the angle with north is the bearing."
                ),
                f"The bearing is measured from north, so the {ask}ward part uses {ratio} {angle}°.",
                f"{d} × {value} = {_approx(exact)} km.",
            ],
            title="Distance north or east",
        )

    quadrant = rng.choice([2, 3, 4])
    bearing = [angle, 180 - angle, 180 + angle, 360 - angle][quadrant - 1]
    ns = "south" if quadrant in (2, 3) else "north"
    ew = "west" if quadrant in (3, 4) else "east"
    ask = rng.choice([ns, ew])
    ratio, value = ("cos", c) if ask == ns else ("sin", s)
    exact = Fraction(d) * Fraction(value)
    return Problem(
        f"A ship sails {d} km on a bearing of {_bearing(bearing)}. How far {ask} of its start is it, in km, "
        f"correct to 1 decimal place? (sin {angle}° = {s}, cos {angle}° = {c})",
        dec(exact, 1),
        [
            simple(
                "Draw the north-south line. Find the angle between the journey and that line, then split into north-south and east-west parts."
            ),
            f"A bearing of {_bearing(bearing)} is {angle}° from due {ns}, towards the {ew}.",
            f"{ask.capitalize()}ward distance = {d} × {ratio} {angle}° = {d} × {value} = {_approx(exact)} km.",
        ],
        title="Bearings in any direction",
    )


GENERATORS = {
    "sss1_loci": _wrap(loci, "Loci"),
    "sss1_triangle_theorems": _wrap(triangle_theorems, "Triangle and polygon angles"),
    "sss1_congruent_triangles": _wrap(congruent_triangles, "Congruent triangles"),
    "sss1_parallelograms_intercept": _wrap(
        parallelograms_intercept, "Parallelograms and intercepts"
    ),
    "sss1_special_angles": _wrap(special_angles, "Special angles"),
    "sss1_trig_0_to_360": _wrap(trig_0_to_360, "Angles from 0° to 360°"),
    "sss1_trig_graphs": _wrap(trig_graphs, "Graphs of sine and cosine"),
    "sss1_bearings_trigonometry": _wrap(_tidy(bearings_trigonometry), "Bearings"),
}
