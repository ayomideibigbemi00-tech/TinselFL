"""Generated examples and questions: JSS3 similar shapes, areas of plane
figures, trigonometry and statistics."""

from __future__ import annotations

import math
import random
from fractions import Fraction
from itertools import accumulate

from ..qlib import Problem, article, both, build, commas, dec, dstr, frac, simple

PI_7 = Fraction(22, 7)
PI_D = Fraction(314, 100)
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29)]

# Four-figure table values, as printed in school tables (rounded to 3 places).
TRIG = {
    10: (Fraction(174, 1000), Fraction(985, 1000), Fraction(176, 1000)),
    20: (Fraction(342, 1000), Fraction(940, 1000), Fraction(364, 1000)),
    25: (Fraction(423, 1000), Fraction(906, 1000), Fraction(466, 1000)),
    30: (Fraction(500, 1000), Fraction(866, 1000), Fraction(577, 1000)),
    35: (Fraction(574, 1000), Fraction(819, 1000), Fraction(700, 1000)),
    40: (Fraction(643, 1000), Fraction(766, 1000), Fraction(839, 1000)),
    50: (Fraction(766, 1000), Fraction(643, 1000), Fraction(1192, 1000)),
    55: (Fraction(819, 1000), Fraction(574, 1000), Fraction(1428, 1000)),
    60: (Fraction(866, 1000), Fraction(500, 1000), Fraction(1732, 1000)),
    70: (Fraction(940, 1000), Fraction(342, 1000), Fraction(2747, 1000)),
}
RATIO_INDEX = {"sin": 0, "cos": 1, "tan": 2}
SOH = (
    "SOH CAH TOA: Sin = Opposite ÷ Hypotenuse, Cos = Adjacent ÷ Hypotenuse, "
    "Tan = Opposite ÷ Adjacent. The hypotenuse is the longest side, across from the "
    "right angle."
)
SIDES = {
    "sin": "opposite ÷ hypotenuse",
    "cos": "adjacent ÷ hypotenuse",
    "tan": "opposite ÷ adjacent",
}


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _tidy(maker):
    """Re-roll a problem whose rounded answer ends in '.0' (for example 13.0),
    since a learner who types 13 would be marked wrong."""

    def make(rng: random.Random, level: float) -> Problem:
        while True:
            problem = maker(rng, level)

            if not str(problem.answer).endswith(".0"):
                return problem

    return make


def _n(value: Fraction | int) -> str:
    """Exact decimal with thousands separators: 5544 -> 5,544."""

    value = Fraction(value)
    whole = int(value)
    return commas(whole) + dstr(value - whole)[1:] if value != whole else commas(whole)


def _table(angle: int, ratio: str) -> str:
    return f"{ratio} {angle}° = {dstr(TRIG[angle][RATIO_INDEX[ratio]])}"


# ---------------------------------------------------------- similar shapes


def similar_shapes(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        k = rng.choice(
            [Fraction(3, 2), Fraction(2), Fraction(5, 2), Fraction(3), Fraction(4)]
        )
        small = r(2, 12) * 2
        big = small * k
        return Problem(
            f"A photo {small} cm wide is enlarged to {dstr(big)} cm wide. What is the "
            "scale factor?",
            dstr(k),
            [
                simple(
                    "Enlarging means making every length bigger by the same multiplier. "
                    "That multiplier is the scale factor."
                ),
                both(
                    f"Step 1: Scale factor = new length ÷ old length = {dstr(big)} ÷ "
                    f"{small} = {dstr(k)}.",
                    f"Scale factor = new length ÷ old length = {dstr(big)} ÷ {small} = "
                    f"{dstr(k)}.",
                ),
                simple(f"Check: {small} × {dstr(k)} = {dstr(big)}."),
            ],
            title="Scale factor",
        )

    if kind in (1, 2):
        a, b = rng.sample(range(2, 13), 2)
        c = a * r(2, 6)
        other = Fraction(c * b, a)

        while other.denominator not in (1, 2, 4, 5):
            c = a * r(2, 6) + r(1, a - 1)
            other = Fraction(c * b, a)

        shape = rng.choice(["triangles", "rectangles", "trapeziums"])
        return Problem(
            f"Two similar {shape} have matching sides {a} cm and {b} cm. Another side "
            f"of the first is {c} cm. How long is the matching side of the second, in cm?",
            dstr(other),
            [
                simple(
                    "Similar shapes have the same shape but different sizes. Each side "
                    "of the second shape is the matching side of the first times the "
                    "same scale factor."
                ),
                both(
                    f"Step 1: Scale factor = second side ÷ first side = {b}/{a}.",
                    f"Scale factor = {b}/{a}.",
                ),
                both(
                    f"Step 2: Multiply the other side by the scale factor: "
                    f"{c} × {b}/{a} = {c * b}/{a} = {dstr(other)} cm.",
                    f"{c} × {b}/{a} = {dstr(other)} cm.",
                ),
            ],
            shown=f"{dstr(other)} cm",
            title="Matching sides",
        )

    if kind == 3:
        height = Fraction(r(14, 19), 10)
        shadow = Fraction(r(10, 30), 10)
        big_shadow = r(6, 40)
        building = height * big_shadow / shadow

        while (building * 100).denominator != 1:
            shadow = Fraction(r(10, 30), 10)
            big_shadow = r(6, 40)
            building = height * big_shadow / shadow

        return Problem(
            f"A {dstr(height)} m tall girl casts a {dstr(shadow)} m shadow. At the same "
            f"time, a tree casts a {big_shadow} m shadow. How tall is the tree, in metres?",
            dstr(building),
            [
                simple(
                    "At the same moment, the sun shines at the same angle on everything. "
                    "So the girl and the tree make similar triangles with their shadows."
                ),
                (
                    "The sun's rays make similar triangles, so heights and shadows are in "
                    "the same ratio."
                ),
                simple(
                    f"Step 1: Height ÷ shadow is the same for both, so tree ÷ {big_shadow} "
                    f"= {dstr(height)} ÷ {dstr(shadow)}."
                ),
                both(
                    f"Step 2: Multiply both sides by {big_shadow}: tree = {dstr(height)} × {big_shadow} ÷ {dstr(shadow)} = "
                    f"{dstr(building)} m.",
                    f"Tree = {dstr(height)} × {big_shadow} ÷ {dstr(shadow)} = "
                    f"{dstr(building)} m.",
                ),
            ],
            shown=f"{dstr(building)} m",
            title="Shadows",
        )

    scale = rng.choice([20, 25, 50, 100])
    model = r(4, 30)

    while not 3 <= model * scale / 100 <= 15:
        model = r(4, 30)

    real = Fraction(model * scale, 100)
    return Problem(
        f"A model bus is made to a scale of 1 : {scale}. The model is {model} cm long. "
        "How long is the real bus, in metres?",
        dstr(real),
        [
            simple(
                f"A scale of 1 : {scale} means 1 cm on the model stands for {scale} cm "
                "on the real bus."
            ),
            both(
                f"Step 1: Real length = {model} × {scale} = {commas(model * scale)} cm.",
                f"Real length = {model} × {scale} = {commas(model * scale)} cm.",
            ),
            both(
                f"Step 2: There are 100 cm in 1 m, so divide by 100: "
                f"{commas(model * scale)} cm = {dstr(real)} m.",
                f"{commas(model * scale)} cm = {dstr(real)} m.",
            ),
        ],
        shown=f"{dstr(real)} m",
        title="Models",
    )


def similar_areas_volumes(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    k = r(2, 6)

    if kind == 0:
        what = rng.choice(["triangles", "pentagons", "rectangles", "hexagons"])
        return Problem(
            f"Two similar {what} have a length scale factor of {k}. How many times bigger "
            "is the area of the larger one?",
            k * k,
            [
                simple(
                    "Area uses two lengths multiplied together. If every length is "
                    f"{k} times as long, the area is {k} × {k} times as big."
                ),
                "Areas scale by the square of the length factor.",
                both(
                    f"{k}² = {k} × {k} = {k * k}. The area is {k * k} times bigger.",
                    f"{k}² = {k * k}.",
                ),
            ],
            title="Area factor",
        )

    if kind == 1:
        what = rng.choice(["cube", "cylinder", "cone", "box"])
        return Problem(
            f"A {what} is enlarged so that every length is {k} times as long. How many "
            "times bigger is its volume?",
            k**3,
            [
                simple(
                    "Volume uses three lengths multiplied together. If every length is "
                    f"{k} times as long, the volume is {k} × {k} × {k} times as big."
                ),
                "Volumes scale by the cube of the length factor.",
                both(
                    f"{k}³ = {k} × {k} × {k} = {k**3}. The volume is {k**3} times bigger.",
                    f"{k}³ = {k**3}.",
                ),
            ],
            title="Volume factor",
        )

    if kind == 2:
        a, b = rng.sample(range(1, 8), 2)
        a, b = min(a, b), max(a, b)

        while math.gcd(a, b) != 1:
            a, b = sorted(rng.sample(range(1, 8), 2))

        return Problem(
            f"Two similar maps have areas in the ratio {a * a} : {b * b}. What is the "
            "ratio of their lengths?",
            f"{a} : {b}",
            [
                simple(
                    "Area ratio = (length ratio)². So to go back from areas to lengths, "
                    "take the square root of each number."
                ),
                "The length ratio is the square root of the area ratio.",
                both(
                    f"√{a * a} = {a} and √{b * b} = {b}, so the length ratio is "
                    f"{a} : {b}.",
                    f"√{a * a} : √{b * b} = {a} : {b}.",
                ),
            ],
            distractors=[
                f"{a * a} : {b * b}",
                f"{a * a * a} : {b * b * b}",
                f"{b} : {a}",
            ],
            title="From areas to lengths",
        )

    if kind == 3:
        area = r(2, 30)
        cm2 = area * 10_000
        model = Fraction(cm2, k * k * 25)

        while model.denominator != 1:
            area = r(2, 30)
            cm2 = area * 10_000
            model = Fraction(cm2, k * k * 25)

        factor = k * 5
        return Problem(
            f"A model house is made with scale factor 1/{factor}. The real floor has area "
            f"{area} m². What is the area of the model's floor, in cm²?",
            int(model),
            [
                simple(
                    "1 m = 100 cm, so 1 m² = 100 × 100 = 10,000 cm². Areas scale by "
                    "the square of the scale factor."
                ),
                both(
                    f"Step 1: Change to cm²: {area} m² = {area} × 10,000 = "
                    f"{commas(cm2)} cm².",
                    f"{area} m² = {commas(cm2)} cm².",
                ),
                both(
                    f"Step 2: The area factor is (1/{factor})² = 1/{factor} × 1/{factor} "
                    f"= 1/{factor * factor}.",
                    f"Areas scale by (1/{factor})² = 1/{factor * factor}.",
                ),
                both(
                    f"Step 3: {commas(cm2)} ÷ {factor * factor} = {commas(int(model))} cm².",
                    f"{commas(cm2)} ÷ {factor * factor} = {commas(int(model))} cm².",
                ),
            ],
            shown=f"{commas(int(model))} cm²",
            title="Area of a model",
        )

    small = r(2, 40) * 10
    return Problem(
        f"Two similar jugs have heights {k * 5} cm and {k * 10} cm. The smaller holds "
        f"{small} ml. How many ml does the larger hold?",
        small * 8,
        [
            simple(
                "Volume uses three lengths multiplied together, so volumes scale by the "
                "cube of the length factor."
            ),
            both(
                f"Step 1: Length factor = {k * 10} ÷ {k * 5} = 2.",
                f"Length factor = {k * 10} ÷ {k * 5} = 2.",
            ),
            both(
                "Step 2: Volume factor = 2³ = 2 × 2 × 2 = 8.", "Volume factor = 2³ = 8."
            ),
            both(
                f"Step 3: The larger jug holds {small} × 8 = {commas(small * 8)} ml.",
                f"{small} × 8 = {commas(small * 8)} ml.",
            ),
        ],
        shown=f"{commas(small * 8)} ml",
        title="Similar containers",
    )


# ------------------------------------------------------------ plane figures


def composite_areas(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        side, h = r(4, 20), r(2, 12) * 2 // 2
        area = side * side + Fraction(side * h, 2)

        while area.denominator != 1:
            h = r(2, 12)
            area = side * side + Fraction(side * h, 2)

        return Problem(
            f"A shape is a square of side {side} cm with a triangle on top, of base "
            f"{side} cm and height {h} cm. What is its total area, in cm²?",
            int(area),
            [
                simple(
                    "A composite shape is made of simple shapes joined together. Find "
                    "the area of each part, then add them."
                ),
                both(
                    f"Step 1: Square: side × side = {side} × {side} = {side * side} cm².",
                    f"Square: {side} × {side} = {side * side} cm².",
                ),
                both(
                    f"Step 2: Triangle: ½ × base × height = ½ × {side} × {h} = "
                    f"{dstr(Fraction(side * h, 2))} cm².",
                    f"Triangle: ½ × {side} × {h} = {dstr(Fraction(side * h, 2))} cm².",
                ),
                both(
                    f"Step 3: Total = {side * side} + {dstr(Fraction(side * h, 2))} = "
                    f"{int(area)} cm².",
                    f"Total = {int(area)} cm².",
                ),
            ],
            shown=f"{int(area)} cm²",
            title="Square and triangle",
        )

    if kind == 1:
        a, b = r(6, 20), r(6, 20)
        c, d = r(2, a - 2), r(2, b - 2)
        area = a * b - c * d
        return Problem(
            f"An L-shaped floor is {article(a)} {a} m by {b} m rectangle with {article(c)} "
            f"{c} m by {d} m "
            "rectangle cut from one corner. What is its area, in m²?",
            area,
            [
                simple(
                    "Think of the L-shape as a big rectangle with a small rectangle cut "
                    "off. Area = big rectangle - cut-out."
                ),
                both(
                    f"Step 1: Big rectangle: {a} × {b} = {a * b} m².",
                    f"Big rectangle: {a} × {b} = {a * b} m².",
                ),
                both(
                    f"Step 2: Cut-out: {c} × {d} = {c * d} m².",
                    f"Cut-out: {c} × {d} = {c * d} m².",
                ),
                both(
                    f"Step 3: Area = {a * b} - {c * d} = {area} m².",
                    f"Area = {a * b} - {c * d} = {area} m².",
                ),
            ],
            shown=f"{area} m²",
            title="An L-shape",
        )

    if kind == 2:
        radius = 7 * r(1, 8)
        area = PI_7 * radius * radius / 2
        return Problem(
            f"A semicircle has diameter {2 * radius} cm. What is its area, in cm²? "
            "Take π = 22/7.",
            int(area),
            [
                simple(
                    "A semicircle is half a circle. A circle's area is πr², so a "
                    "semicircle's area is ½ × πr². The radius r is half the diameter."
                ),
                both(
                    f"Step 1: Radius = {2 * radius} ÷ 2 = {radius} cm.",
                    f"Radius = {radius} cm.",
                ),
                both(
                    f"Step 2: Area = ½ × 22/7 × {radius} × {radius} = "
                    f"{commas(int(area))} cm².",
                    f"Area = ½ × 22/7 × {radius}² = {commas(int(area))} cm².",
                ),
            ],
            shown=f"{commas(int(area))} cm²",
            title="A semicircle",
        )

    if kind == 3:
        radius = 7 * r(1, 6)
        side = 2 * radius
        left = side * side - PI_7 * radius * radius
        return Problem(
            f"A square tile of side {side} cm has a circle of radius {radius} cm cut out "
            "of it. What area is left, in cm²? Take π = 22/7.",
            int(left),
            [
                simple("Area left = area of the square - area of the circle cut out."),
                both(
                    f"Step 1: Square: {side} × {side} = {commas(side * side)} cm².",
                    f"Square: {side}² = {side * side} cm².",
                ),
                both(
                    f"Step 2: Circle: πr² = 22/7 × {radius} × {radius} = "
                    f"{commas(int(PI_7 * radius * radius))} cm².",
                    f"Circle: 22/7 × {radius}² = {int(PI_7 * radius * radius)} cm².",
                ),
                both(
                    f"Step 3: Left = {commas(side * side)} - "
                    f"{commas(int(PI_7 * radius * radius))} = {commas(int(left))} cm².",
                    f"Left: {side * side} - {int(PI_7 * radius * radius)} = {int(left)} cm².",
                ),
            ],
            shown=f"{int(left)} cm²",
            title="A shape with a hole",
        )

    if kind == 4:
        radius = 7 * r(1, 2)
        length = r(10, 40)
        area = 2 * radius * length + PI_7 * radius * radius / 2
        return Problem(
            f"A window is a rectangle {2 * radius} cm wide and {length} cm tall with a "
            "semicircle on top (its diameter is the width). What is its area, in cm²? "
            "Take π = 22/7.",
            int(area),
            [
                simple(
                    "Split the window into a rectangle and a semicircle, find each area, "
                    "then add."
                ),
                both(
                    f"Step 1: Rectangle: {2 * radius} × {length} = "
                    f"{commas(2 * radius * length)} cm².",
                    f"Rectangle: {2 * radius} × {length} = {2 * radius * length} cm².",
                ),
                simple(
                    f"Step 2: The semicircle's diameter is the width, {2 * radius} cm, so "
                    f"its radius is {2 * radius} ÷ 2 = {radius} cm."
                ),
                both(
                    f"Step 3: Semicircle: ½ × 22/7 × {radius} × {radius} = "
                    f"{int(PI_7 * radius * radius / 2)} cm².",
                    f"Semicircle: ½ × 22/7 × {radius}² = "
                    f"{int(PI_7 * radius * radius / 2)} cm².",
                ),
                both(
                    f"Step 4: Total = {commas(2 * radius * length)} + "
                    f"{int(PI_7 * radius * radius / 2)} = {commas(int(area))} cm².",
                    f"Total = {commas(int(area))} cm².",
                ),
            ],
            shown=f"{commas(int(area))} cm²",
            title="Rectangle and semicircle",
        )

    a, b, h = r(10, 40), r(10, 40), r(5, 25)

    while a == b or (a + b) * h % 2:
        a, b, h = r(10, 40), r(10, 40), r(5, 25)

    shed = r(2, 6)
    area = (a + b) * h // 2 - shed * shed
    return Problem(
        f"A trapezium-shaped plot has parallel sides {a} m and {b} m, {h} m apart. A "
        f"square shed of side {shed} m is built on it. What area of the plot is not "
        "covered, in m²?",
        area,
        [
            simple(
                "Area of a trapezium = ½ × (the two parallel sides added) × the distance "
                "between them. Then take away the part the shed covers."
            ),
            both(
                f"Step 1: Trapezium: ½ × ({a} + {b}) × {h} = ½ × {a + b} × {h} = "
                f"{(a + b) * h // 2} m².",
                f"Trapezium: ½ × ({a} + {b}) × {h} = {(a + b) * h // 2} m².",
            ),
            both(
                f"Step 2: Shed: {shed} × {shed} = {shed * shed} m².",
                f"Shed: {shed}² = {shed * shed} m².",
            ),
            both(
                f"Step 3: Not covered = {(a + b) * h // 2} - {shed * shed} = {area} m².",
                f"Uncovered: {(a + b) * h // 2} - {shed * shed} = {area} m².",
            ),
        ],
        shown=f"{area} m²",
        title="Trapezium with a shed",
    )


ANGLES = [30, 36, 40, 45, 60, 72, 80, 90, 120, 135, 144, 150, 180, 210, 240, 270, 300]


def sector_area_arc(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    angle = rng.choice(ANGLES)
    part = Fraction(angle, 360)

    if kind == 0:
        return Problem(
            f"What fraction of a circle is a sector with angle {angle}°? Give a "
            "fraction in lowest terms.",
            frac(part),
            [
                simple(
                    "A full turn is 360°. A sector with angle θ is θ/360 of the whole "
                    "circle."
                ),
                both(
                    f"Step 1: Put the angle over 360: {angle}/360.",
                    f"{angle}/360 = {frac(part)}.",
                ),
                simple(
                    f"Step 2: Divide top and bottom by {math.gcd(angle, 360)}: "
                    f"{angle}/360 = {frac(part)}."
                ),
            ],
            title="Sector as a fraction",
        )

    if kind == 1:
        radius = 7 * r(1, 4)
        length = part * 2 * PI_7 * radius

        while (length * 100).denominator != 1:
            angle = rng.choice(ANGLES)
            part = Fraction(angle, 360)
            length = part * 2 * PI_7 * radius

        return Problem(
            f"Find the arc length of a sector with radius {radius} cm and angle {angle}°. "
            "Take π = 22/7. Give the number of cm.",
            dstr(length),
            [
                simple(
                    "The arc is part of the circle's edge. The whole edge (the "
                    "circumference) is 2πr, and the arc is angle/360 of it."
                ),
                both(
                    f"Step 1: Fraction of the circle = {angle}/360 = {frac(part)}.",
                    f"Arc = {angle}/360 × 2πr = {frac(part)} × 2 × 22/7 × {radius}.",
                ),
                simple(
                    f"Step 2: Whole circumference = 2 × 22/7 × {radius} = "
                    f"{_n(2 * PI_7 * radius)} cm."
                ),
                both(
                    f"Step 3: Arc = {frac(part)} × {_n(2 * PI_7 * radius)} = "
                    f"{dstr(length)} cm.",
                    f"= {dstr(length)} cm.",
                ),
            ],
            shown=f"{dstr(length)} cm",
            title="Arc length",
        )

    if kind == 2:
        radius = 7 * r(1, 3)
        area = part * PI_7 * radius * radius

        while (area * 100).denominator != 1:
            angle = rng.choice(ANGLES)
            part = Fraction(angle, 360)
            area = part * PI_7 * radius * radius

        return Problem(
            f"Find the area of a sector with radius {radius} cm and angle {angle}°. Take "
            "π = 22/7. Give the number of cm².",
            dstr(area),
            [
                simple(
                    "A sector is a slice of the circle. The whole circle's area is πr², "
                    "and the sector is angle/360 of it."
                ),
                both(
                    f"Step 1: Fraction of the circle = {angle}/360 = {frac(part)}.",
                    f"Area = {angle}/360 × πr² = {frac(part)} × 22/7 × {radius}².",
                ),
                simple(
                    f"Step 2: Whole area = 22/7 × {radius} × {radius} = "
                    f"{_n(PI_7 * radius * radius)} cm²."
                ),
                both(
                    f"Step 3: Sector = {frac(part)} × {_n(PI_7 * radius * radius)} = "
                    f"{dstr(area)} cm².",
                    f"= {dstr(area)} cm².",
                ),
            ],
            shown=f"{dstr(area)} cm²",
            title="Sector area",
        )

    if kind == 3:
        radius = 7 * r(1, 3)
        arc = part * 2 * PI_7 * radius

        while arc.denominator != 1:
            angle = rng.choice(ANGLES)
            part = Fraction(angle, 360)
            arc = part * 2 * PI_7 * radius

        return Problem(
            f"A sector has radius {radius} cm and angle {angle}°. What is its perimeter "
            "(arc plus two radii), in cm? Take π = 22/7.",
            int(arc) + 2 * radius,
            [
                simple(
                    "The perimeter of a sector is the curved arc plus the two straight "
                    "radii."
                ),
                simple(f"Step 1: Fraction of the circle = {angle}/360 = {frac(part)}."),
                both(
                    f"Step 2: Arc = {frac(part)} × 2 × 22/7 × {radius} = {int(arc)} cm.",
                    f"Arc = {frac(part)} × 2 × 22/7 × {radius} = {int(arc)} cm.",
                ),
                both(
                    f"Step 3: Perimeter = arc + radius + radius = {int(arc)} + {radius} + "
                    f"{radius} = {int(arc) + 2 * radius} cm.",
                    f"Perimeter = {int(arc)} + {radius} + {radius} = "
                    f"{int(arc) + 2 * radius} cm.",
                ),
            ],
            shown=f"{int(arc) + 2 * radius} cm",
            title="Perimeter of a sector",
        )

    while True:
        radius = r(2, 12)
        angle = rng.choice(ANGLES)

        if angle < 360 and (Fraction(angle, 360) * radius * radius).denominator == 1:
            break

    area = Fraction(angle, 360) * radius * radius
    return Problem(
        f"A sector of radius {radius} cm has area {area}π cm². What is its angle, in "
        "degrees?",
        angle,
        [
            simple(
                "Sector area = θ/360 × πr², where θ is the angle. The area is given as a "
                "number times π, so the π on both sides cancels."
            ),
            both(
                f"Step 1: θ/360 × π × {radius}² = {area}π.",
                f"Area = θ/360 × π × {radius}² = {radius * radius}πθ/360.",
            ),
            simple(
                f"Step 2: Cancel π on both sides: θ/360 × {radius * radius} = {area}."
            ),
            both(
                f"Step 3: Multiply by 360 and divide by {radius * radius}: "
                f"θ = {area} × 360 ÷ {radius * radius} = {commas(int(area) * 360)} ÷ "
                f"{radius * radius} = {angle}°.",
                f"{radius * radius}θ/360 = {area}, so θ = {area} × 360 ÷ "
                f"{radius * radius} = {angle}°.",
            ),
        ],
        shown=f"{angle}°",
        title="Angle from area",
    )


def segment_area(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        triangle = r(10, 80)
        sector = triangle + r(5, 60)
        return Problem(
            f"A sector has area {sector} cm², and the triangle formed by its two radii "
            f"and chord has area {triangle} cm². What is the area of the segment, in cm²?",
            sector - triangle,
            [
                simple(
                    "A segment is the part of a circle between a chord (a straight line "
                    "across the circle) and the arc. Segment = sector - triangle."
                ),
                both(
                    "Step 1: The segment is what is left of the sector after the triangle "
                    "is taken away.",
                    "Segment = sector - triangle.",
                ),
                both(
                    f"Step 2: {sector} - {triangle} = {sector - triangle} cm².",
                    f"{sector} - {triangle} = {sector - triangle} cm².",
                ),
            ],
            shown=f"{sector - triangle} cm²",
            title="Segment from sector and triangle",
        )

    if kind == 2:
        while True:
            radius = 7 * r(1, 4)
            angle = rng.choice([30, 45, 60, 72, 80, 120, 144, 150])
            sector = Fraction(angle, 360) * PI_7 * radius * radius

            if (sector * 100).denominator == 1:
                break

        triangle = Fraction(dec(radius * radius * math.sin(math.radians(angle)) / 2, 1))
        return Problem(
            f"A sector of radius {radius} cm has angle {angle}°. The triangle formed by "
            f"its two radii and the chord has area {_n(triangle)} cm². What is the area "
            "of the segment, in cm²? Take π = 22/7.",
            dstr(sector - triangle),
            [
                simple(
                    "A segment is the part of a circle between a chord (a straight line "
                    "across the circle) and the arc. Segment = sector - triangle."
                ),
                both(
                    f"Step 1: Sector = {angle}/360 × 22/7 × {radius} × {radius} = "
                    f"{_n(sector)} cm².",
                    f"Sector = {angle}/360 × 22/7 × {radius}² = {_n(sector)} cm².",
                ),
                both(
                    f"Step 2: Segment = {_n(sector)} - {_n(triangle)} = "
                    f"{_n(sector - triangle)} cm².",
                    f"Segment = {_n(sector)} - {_n(triangle)} = {_n(sector - triangle)} cm².",
                ),
            ],
            shown=f"{_n(sector - triangle)} cm²",
            title="Segment from a sector",
        )

    if kind == 1:
        radius = 7 * r(1, 6)
        sector = PI_7 * radius * radius / 4
        triangle = Fraction(radius * radius, 2)
        return Problem(
            f"A 90° sector is cut from a circle of radius {radius} cm. What is the area of "
            "the minor segment cut off by its chord, in cm²? Take π = 22/7.",
            dstr(sector - triangle),
            [
                simple(
                    "A segment is the part of a circle between a chord (a straight line "
                    "across the circle) and the arc. Segment = sector - triangle. A 90° "
                    "sector is ¼ of the circle."
                ),
                both(
                    f"Step 1: Sector = ¼ × 22/7 × {radius} × {radius} = {_n(sector)} cm².",
                    f"Sector = ¼ × 22/7 × {radius}² = {_n(sector)} cm².",
                ),
                both(
                    f"Step 2: The two radii meet at a right angle, so the triangle's area "
                    f"is ½ × base × height = ½ × {radius} × {radius} = {_n(triangle)} cm².",
                    f"Triangle = ½ × {radius} × {radius} = {_n(triangle)} cm².",
                ),
                both(
                    f"Step 3: Segment = {_n(sector)} - {_n(triangle)} = "
                    f"{_n(sector - triangle)} cm².",
                    f"Segment = {_n(sector)} - {_n(triangle)} = {_n(sector - triangle)} cm².",
                ),
            ],
            shown=f"{_n(sector - triangle)} cm²",
            title="Segment of a quarter circle",
        )

    if kind == 3:
        radius = r(2, 20) * 2
        sector = PI_D * radius * radius / 4
        triangle = Fraction(radius * radius, 2)
        return Problem(
            f"A 90° sector is cut from a circle of radius {radius} cm. What is the area of "
            "the minor segment, in cm²? Take π = 3.14.",
            dstr(sector - triangle),
            [
                simple(
                    "A segment is the part of a circle between a chord (a straight line "
                    "across the circle) and the arc. Segment = sector - triangle. A 90° "
                    "sector is ¼ of the circle."
                ),
                both(
                    f"Step 1: Sector = ¼ × 3.14 × {radius} × {radius} = {_n(sector)} cm².",
                    f"Sector = ¼ × 3.14 × {radius}² = {_n(sector)} cm².",
                ),
                both(
                    f"Step 2: The two radii meet at a right angle, so the triangle's area "
                    f"is ½ × {radius} × {radius} = {_n(triangle)} cm².",
                    f"Triangle = ½ × {radius}² = {_n(triangle)} cm².",
                ),
                both(
                    f"Step 3: Segment = {_n(sector)} - {_n(triangle)} = "
                    f"{_n(sector - triangle)} cm².",
                    f"Segment = {_n(sector - triangle)} cm².",
                ),
            ],
            shown=f"{_n(sector - triangle)} cm²",
            title="Segment of a quarter circle",
        )

    radius = 7 * r(1, 8)
    circle = PI_7 * radius * radius
    minor = circle / 4 - Fraction(radius * radius, 2)
    return Problem(
        f"A chord joins the ends of two perpendicular radii of a circle of radius "
        f"{radius} cm. What is the area of the major segment, in cm²? Take π = 22/7.",
        dstr(circle - minor),
        [
            simple(
                "The chord cuts the circle into a small piece (the minor segment) and a "
                "big piece (the major segment). Major segment = whole circle - minor "
                "segment."
            ),
            both(
                f"Step 1: Minor segment = quarter circle - triangle = "
                f"¼ × 22/7 × {radius}² - ½ × {radius}² = {_n(circle / 4)} - "
                f"{_n(Fraction(radius * radius, 2))} = {_n(minor)} cm².",
                f"Minor segment = ¼ × 22/7 × {radius}² - ½ × {radius}² = {_n(minor)} cm².",
            ),
            both(
                f"Step 2: Whole circle = 22/7 × {radius} × {radius} = {_n(circle)} cm².",
                f"Circle = 22/7 × {radius}² = {_n(circle)} cm².",
            ),
            both(
                f"Step 3: Major segment = {_n(circle)} - {_n(minor)} = "
                f"{_n(circle - minor)} cm².",
                f"Major segment = {_n(circle)} - {_n(minor)} = {_n(circle - minor)} cm².",
            ),
        ],
        shown=f"{_n(circle - minor)} cm²",
        title="Major segment",
    )


# ------------------------------------------------------------ trigonometry


def trig_ratios(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    a, b, c = rng.choice(TRIPLES[: 2 + int(level * 3)])
    k = r(1, 3)
    a, b, c = a * k, b * k, c * k
    tail = "Give a fraction in lowest terms."

    if kind == 0:
        ratio = rng.choice(["sin", "cos", "tan"])
        value = {"sin": f"{a}/{c}", "cos": f"{b}/{c}", "tan": f"{a}/{b}"}[ratio]
        sides = {
            "sin": "opposite ÷ hypotenuse",
            "cos": "adjacent ÷ hypotenuse",
            "tan": "opposite ÷ adjacent",
        }
        wrong = [f"{name} θ" for name in ("sin", "cos", "tan") if name != ratio]
        return Problem(
            f"In a right-angled triangle, the side opposite θ is {a}, the side adjacent "
            f"to θ is {b} and the hypotenuse is {c}. Which ratio equals {value}?",
            f"{ratio} θ",
            [
                simple(
                    "The opposite side is across from θ. The adjacent side is next to θ "
                    "but is not the hypotenuse."
                ),
                simple(SOH),
                both(
                    f"Step 1: {value} is {sides[ratio]}.", f"{value} is {sides[ratio]}."
                ),
                both(
                    f"Step 2: {sides[ratio].capitalize()} is {ratio} θ.",
                    f"SOH CAH TOA: that is {ratio} θ.",
                ),
            ],
            distractors=[*wrong, "None of these"],
            title="Naming the ratios",
        )

    if kind in (1, 2):
        ratio = rng.choice(["sin", "cos", "tan"])
        value = {"sin": Fraction(a, c), "cos": Fraction(b, c), "tan": Fraction(a, b)}[
            ratio
        ]
        return Problem(
            f"A right-angled triangle has sides {a}, {b} and {c}. The angle θ is opposite "
            f"the side {a}. What is {ratio} θ? {tail}",
            frac(value),
            [
                simple(SOH),
                both(
                    f"Step 1: The hypotenuse is the longest side, {c}. The side opposite "
                    f"θ is {a}, so the other side, {b}, is adjacent.",
                    f"Opposite = {a}, adjacent = {b}, hypotenuse = {c}.",
                ),
                both(
                    f"Step 2: {ratio} θ = {SIDES[ratio]} = "
                    + {"sin": f"{a}/{c}", "cos": f"{b}/{c}", "tan": f"{a}/{b}"}[ratio]
                    + (f". In lowest terms that is {frac(value)}." if k > 1 else "."),
                    f"{ratio} θ = {frac(value)}.",
                ),
            ],
            title="Ratios from the sides",
        )

    if kind == 3:
        a, b, c = rng.choice(TRIPLES)
        given, want = rng.sample(["sin", "cos", "tan"], 2)
        values = {"sin": Fraction(a, c), "cos": Fraction(b, c), "tan": Fraction(a, b)}
        return Problem(
            f"θ is acute and {given} θ = {frac(values[given])}. What is {want} θ? {tail}",
            frac(values[want]),
            [
                simple(SOH),
                both(
                    f"Step 1: {given} θ = {SIDES[given]} = {frac(values[given])}. Draw a "
                    "right-angled triangle with those two sides.",
                    f"Draw a right-angled triangle matching {given} θ = "
                    f"{frac(values[given])}.",
                ),
                both(
                    "Step 2: Find the third side with Pythagoras: "
                    + {
                        "sin": f"adjacent = √({c}² - {a}²) = √({c * c} - {a * a}) = "
                        f"√{b * b} = {b}.",
                        "cos": f"opposite = √({c}² - {b}²) = √({c * c} - {b * b}) = "
                        f"√{a * a} = {a}.",
                        "tan": f"hypotenuse = √({a}² + {b}²) = √({a * a} + {b * b}) = "
                        f"√{c * c} = {c}.",
                    }[given],
                    f"Pythagoras gives the sides {a}, {b} and {c} (hypotenuse {c}).",
                ),
                both(
                    f"Step 3: {want} θ = {SIDES[want]} = {frac(values[want])}.",
                    f"{want} θ = {frac(values[want])}.",
                ),
            ],
            title="One ratio from another",
        )

    special = {
        "sin 30°": "1/2",
        "cos 60°": "1/2",
        "tan 45°": "1",
        "sin 90°": "1",
        "cos 0°": "1",
        "sin 0°": "0",
        "cos 90°": "0",
        "tan 0°": "0",
    }
    first, second = rng.sample(list(special), 2)
    total = Fraction(special[first]) + Fraction(special[second])
    return Problem(
        f"Without tables, work out {first} + {second}. Give a fraction or whole number.",
        frac(total),
        [
            simple(
                "Learn these special values: sin 30° = cos 60° = 1/2, tan 45° = 1, "
                "sin 90° = cos 0° = 1, and sin 0° = cos 90° = tan 0° = 0."
            ),
            both(
                f"Step 1: {first} = {special[first]} and {second} = {special[second]}.",
                f"{first} = {special[first]} and {second} = {special[second]}.",
            ),
            both(
                f"Step 2: Add: {special[first]} + {special[second]} = {frac(total)}.",
                f"Sum = {frac(total)}.",
            ),
        ],
        title="Special angles",
    )


def trig_sides_angles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    angle = rng.choice(list(TRIG))

    if kind == 0:
        hyp = r(2, 30) * 2
        return Problem(
            f"A right-angled triangle has hypotenuse {hyp} cm and an angle of 30°. How "
            "long is the side opposite the 30° angle, in cm? (sin 30° = 0.5.)",
            hyp // 2,
            [
                simple("sin = opposite ÷ hypotenuse. So opposite = hypotenuse × sin."),
                both(
                    f"Step 1: Opposite = hypotenuse × sin 30° = {hyp} × 0.5 = "
                    f"{hyp // 2} cm.",
                    f"Opposite = hyp × sin 30° = {hyp} × 0.5 = {hyp // 2} cm.",
                ),
                simple(
                    f"Check: multiplying by 0.5 is halving, and half of {hyp} is "
                    f"{hyp // 2}."
                ),
            ],
            shown=f"{hyp // 2} cm",
            title="Using sin 30°",
        )

    if kind in (1, 2):
        hyp = r(4, 30)
        ratio = rng.choice(["sin", "cos"])
        side = hyp * TRIG[angle][RATIO_INDEX[ratio]]
        which = "opposite" if ratio == "sin" else "adjacent"
        return Problem(
            f"In a right-angled triangle, an angle is {angle}° and the hypotenuse is {hyp} cm. "
            f"Find the {which} side, in cm, correct to 1 decimal place. Take "
            f"{_table(angle, ratio)}.",
            dec(side, 1),
            [
                simple(
                    f"{ratio} = {which} ÷ hypotenuse. So {which} = hypotenuse × {ratio}."
                ),
                both(
                    f"Step 1: {which.capitalize()} = hypotenuse × {ratio} {angle}° = "
                    f"{hyp} × {dstr(TRIG[angle][RATIO_INDEX[ratio]])} = {dstr(side)}.",
                    f"{which.capitalize()} = hypotenuse × {ratio} {angle}° = {hyp} × "
                    f"{dstr(TRIG[angle][RATIO_INDEX[ratio]])} = {dstr(side)}.",
                ),
                both(
                    "Step 2: Round to 1 decimal place. Look at the second decimal digit: "
                    f"5 or more rounds up. The answer is {dec(side, 1)} cm.",
                    f"Correct to 1 decimal place: {dec(side, 1)} cm.",
                ),
            ],
            shown=f"{dec(side, 1)} cm",
            title="Finding a side",
        )

    if kind == 3:
        adj = r(3, 40)
        opp = adj * TRIG[angle][2]
        return Problem(
            f"In a right-angled triangle, an angle is {angle}° and the side adjacent to it "
            f"is {adj} cm. Find the opposite side, in cm, correct to 1 decimal place. Take "
            f"{_table(angle, 'tan')}.",
            dec(opp, 1),
            [
                simple("tan = opposite ÷ adjacent. So opposite = adjacent × tan."),
                both(
                    f"Step 1: Opposite = adjacent × tan {angle}° = {adj} × "
                    f"{dstr(TRIG[angle][2])} = {dstr(opp)}.",
                    f"Opposite = adjacent × tan {angle}° = {adj} × "
                    f"{dstr(TRIG[angle][2])} = {dstr(opp)}.",
                ),
                both(
                    "Step 2: Round to 1 decimal place. Look at the second decimal digit: "
                    f"5 or more rounds up. The answer is {dec(opp, 1)} cm.",
                    f"Correct to 1 decimal place: {dec(opp, 1)} cm.",
                ),
            ],
            shown=f"{dec(opp, 1)} cm",
            title="Using tan",
        )

    case = rng.choice(["equal", "half-sin", "half-cos"])
    n = r(2, 25)

    if case == "equal":
        prompt = f"A right-angled triangle has opposite {n} cm and adjacent {n} cm."
        steps = [
            both(
                f"Step 1: tan θ = opposite ÷ adjacent = {n} ÷ {n} = 1.",
                f"tan θ = {n} ÷ {n} = 1.",
            ),
            both(
                "Step 2: From the special angles, tan 45° = 1, so θ = 45°.",
                "tan 45° = 1, so θ = 45°.",
            ),
        ]
        answer = 45
    elif case == "half-sin":
        prompt = (
            f"A right-angled triangle has opposite {n} cm and hypotenuse {2 * n} cm."
        )
        steps = [
            both(
                f"Step 1: sin θ = opposite ÷ hypotenuse = {n} ÷ {2 * n} = 0.5.",
                f"sin θ = {n} ÷ {2 * n} = 0.5.",
            ),
            both(
                "Step 2: From the special angles, sin 30° = 0.5, so θ = 30°.",
                "sin 30° = 0.5, so θ = 30°.",
            ),
        ]
        answer = 30
    else:
        prompt = (
            f"A right-angled triangle has adjacent {n} cm and hypotenuse {2 * n} cm."
        )
        steps = [
            both(
                f"Step 1: cos θ = adjacent ÷ hypotenuse = {n} ÷ {2 * n} = 0.5.",
                f"cos θ = {n} ÷ {2 * n} = 0.5.",
            ),
            both(
                "Step 2: From the special angles, cos 60° = 0.5, so θ = 60°.",
                "cos 60° = 0.5, so θ = 60°.",
            ),
        ]
        answer = 60

    return Problem(
        f"{prompt} What is the angle θ, in degrees?",
        answer,
        [simple(SOH), *steps],
        shown=f"{answer}°",
        title="Finding an angle",
    )


def trig_elevation_depression(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    angle = rng.choice([20, 25, 30, 35, 40, 50, 55, 60])
    tan = TRIG[angle][2]

    if kind == 0:
        d = r(5, 80)
        return Problem(
            f"From {d} m away, the angle of elevation of the top of a mast is 45°. How "
            "tall is the mast, in metres? (tan 45° = 1.)",
            d,
            [
                simple(
                    "The angle of elevation is the angle you look up from flat ground to "
                    "the top. tan = opposite ÷ adjacent, so height = distance × tan."
                ),
                both(
                    f"Step 1: Height = {d} × tan 45° = {d} × 1 = {d} m.",
                    f"Height = {d} × tan 45° = {d} × 1 = {d} m.",
                ),
            ],
            shown=f"{d} m",
            title="The 45° case",
        )

    if kind in (1, 2):
        d = r(5, 30) * 2
        height = d * tan
        return Problem(
            f"From {d} m away, the angle of elevation of the top of a tower is {angle}°. "
            f"Take {_table(angle, 'tan')}. How tall is the tower, in metres, correct to 1 "
            "decimal place?",
            dec(height, 1),
            [
                simple(
                    "The angle of elevation is the angle you look up from flat ground to "
                    "the top. The height is opposite the angle; the distance on the "
                    "ground is adjacent."
                ),
                both(
                    f"Step 1: tan = opposite ÷ adjacent, so tan {angle}° = height ÷ {d}.",
                    f"tan {angle}° = height ÷ {d}.",
                ),
                both(
                    f"Step 2: Multiply both sides by {d}: height = {d} × {dstr(tan)} = "
                    f"{dstr(height)} ≈ {dec(height, 1)} m.",
                    f"Height = {d} × {dstr(tan)} = {dstr(height)} ≈ {dec(height, 1)} m.",
                ),
            ],
            shown=f"{dec(height, 1)} m",
            title="Height from elevation",
        )

    if kind == 3:
        length = r(4, 15)
        sin = TRIG[angle][0]
        reach = length * sin
        return Problem(
            f"A ladder {length} m long leans against a wall, making {angle}° with the "
            f"ground. Take {_table(angle, 'sin')}. How high up the wall does it reach, in "
            "metres, correct to 1 decimal place?",
            dec(reach, 1),
            [
                simple(
                    "The ladder is the hypotenuse (the longest side). The height up the "
                    "wall is opposite the angle at the ground."
                ),
                both(
                    f"Step 1: sin = opposite ÷ hypotenuse, so sin {angle}° = height ÷ "
                    f"{length}.",
                    f"sin {angle}° = height ÷ {length}.",
                ),
                both(
                    f"Step 2: Multiply both sides by {length}: height = {length} × "
                    f"{dstr(sin)} = {dstr(reach)} ≈ {dec(reach, 1)} m.",
                    f"Height = {length} × {dstr(sin)} = {dstr(reach)} ≈ {dec(reach, 1)} m.",
                ),
            ],
            shown=f"{dec(reach, 1)} m",
            title="A ladder",
        )

    d = r(10, 40)
    eye = Fraction(rng.choice([12, 14, 15, 16, 18]), 10)
    height = d * tan + eye
    return Problem(
        f"A boy whose eyes are {dstr(eye)} m above the ground stands {d} m from a "
        f"building. The angle of elevation of the top is {angle}°. Take "
        f"{_table(angle, 'tan')}. How tall is the building, in metres, correct to 1 "
        "decimal place?",
        dec(height, 1),
        [
            simple(
                "The angle is measured from the boy's eyes, not from the ground. Find the "
                "height above his eyes with tan, then add his eye height."
            ),
            both(
                f"Step 1: Height above eye level = {d} × tan {angle}° = {d} × "
                f"{dstr(tan)} = {dstr(d * tan)} m.",
                f"Height above eye level = {d} × {dstr(tan)} = {dstr(d * tan)} m.",
            ),
            both(
                f"Step 2: Add the eye height: {dstr(d * tan)} + {dstr(eye)} = "
                f"{dstr(height)} ≈ {dec(height, 1)} m.",
                f"Add the eye height: {dstr(d * tan)} + {dstr(eye)} = {dstr(height)} ≈ "
                f"{dec(height, 1)} m.",
            ),
        ],
        shown=f"{dec(height, 1)} m",
        title="Allowing for eye height",
    )


# -------------------------------------------------------------- statistics


def comparing_data_sets(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        base = r(20, 50) * 10
        rents = sorted(base + r(0, 8) * 10 for _ in range(4))
        outlier = base * r(5, 8)
        data = ", ".join(map(str, rents + [outlier]))
        return Problem(
            f"House rents (thousands of naira): {data}. Which average best shows a "
            "typical rent?",
            "Median",
            [
                simple(
                    "The mean adds everything and shares it equally, so one very big "
                    "value pulls it up. The median is the middle value when the data is "
                    "in order."
                ),
                both(
                    f"Step 1: {outlier} is far bigger than the rest and would pull the "
                    "mean up.",
                    f"{outlier} is far bigger than the rest and would pull the mean up.",
                ),
                both(
                    "Step 2: The median is not affected by one extreme value, so it is "
                    "the best choice.",
                    "The median is not affected by one extreme value, so it is the best "
                    "choice.",
                ),
            ],
            distractors=["Mean", "Range", "Mode"],
            title="Choosing an average",
        )

    if kind == 1:
        a, b = r(5, 20), r(21, 50)
        first, second = rng.sample(["Class A", "Class B"], 2)
        return Problem(
            f"{first}'s test marks have range {a}, and {second}'s have range {b}. The "
            "means are the same. Whose marks are more consistent?",
            first,
            [
                simple(
                    "Consistent means the marks stay close together. The range (highest "
                    "minus lowest) shows how spread out they are."
                ),
                both(
                    "Step 1: A smaller range means the marks are closer together.",
                    "A smaller range means the marks are closer together.",
                ),
                both(
                    f"Step 2: {a} is smaller than {b}, so {first} is more consistent.",
                    f"{first} has the smaller range.",
                ),
            ],
            distractors=[second, "Both the same", "You cannot tell"],
            title="Comparing spread",
        )

    if kind == 2:
        n = r(5, 10)
        mean = r(10, 30)
        removed = r(mean + 1, mean * 2)
        new = Fraction(n * mean - removed, n - 1)

        while new.denominator not in (1, 2, 4, 5):
            removed = r(mean + 1, mean * 2)
            new = Fraction(n * mean - removed, n - 1)

        return Problem(
            f"The mean of {n} numbers is {mean}. One number, {removed}, is removed. What "
            f"is the mean of the other {n - 1}?",
            dstr(new),
            [
                simple("Mean = total ÷ how many. So total = mean × how many."),
                both(
                    f"Step 1: Total of all {n} = {n} × {mean} = {n * mean}.",
                    f"Total = {n} × {mean} = {n * mean}.",
                ),
                both(
                    f"Step 2: Take away the removed number: {n * mean} - {removed} = "
                    f"{n * mean - removed}.",
                    f"New total = {n * mean} - {removed} = {n * mean - removed}.",
                ),
                both(
                    f"Step 3: Share among the {n - 1} left: {n * mean - removed} ÷ "
                    f"{n - 1} = {dstr(new)}.",
                    f"New mean = {n * mean - removed} ÷ {n - 1} = {dstr(new)}.",
                ),
            ],
            title="Removing a value",
        )

    if kind == 3:
        n1, n2 = r(10, 30), r(10, 30)
        m1, m2 = r(40, 80), r(40, 80)
        total = n1 * m1 + n2 * m2
        mean = Fraction(total, n1 + n2)

        while mean.denominator not in (1, 2, 4, 5):
            n2 = r(10, 30)
            total = n1 * m1 + n2 * m2
            mean = Fraction(total, n1 + n2)

        return Problem(
            f"A class of {n1} pupils has mean mark {m1}. Another class of {n2} pupils has "
            f"mean mark {m2}. What is the mean mark of all {n1 + n2} pupils?",
            dstr(mean),
            [
                simple(
                    "You cannot just average the two means, because the classes are "
                    "different sizes. Find each class's total, add them, then divide by "
                    "all the pupils."
                ),
                both(
                    f"Step 1: Totals: {n1} × {m1} = {commas(n1 * m1)} and {n2} × {m2} = "
                    f"{commas(n2 * m2)}.",
                    f"Totals: {n1} × {m1} = {commas(n1 * m1)} and {n2} × {m2} = "
                    f"{commas(n2 * m2)}.",
                ),
                simple(
                    f"Step 2: Together: {commas(n1 * m1)} + {commas(n2 * m2)} = "
                    f"{commas(total)} marks, from {n1} + {n2} = {n1 + n2} pupils."
                ),
                both(
                    f"Step 3: Mean = {commas(total)} ÷ {n1 + n2} = {dstr(mean)}.",
                    f"Combined: {commas(total)} ÷ {n1 + n2} = {dstr(mean)}.",
                ),
            ],
            title="Combining two groups",
        )

    data = sorted(r(1, 30) for _ in range(r(6, 9)))
    extra = r(31, 60)
    new = sorted(data + [extra])

    def median(values: list[int]) -> Fraction:
        m = len(values)
        return Fraction(values[(m - 1) // 2] + values[m // 2], 2)

    change = median(new) - median(data)
    return Problem(
        f"The data {', '.join(map(str, data))} has median {dstr(median(data))}. The "
        f"value {extra} is added. By how much does the median increase?",
        dstr(change),
        [
            simple(
                "The median is the middle value when the data is in order. With an even "
                "number of values, it is halfway between the two middle ones."
            ),
            both(
                f"Step 1: In order, the new data is {', '.join(map(str, new))}.",
                f"In order the new data is {', '.join(map(str, new))}.",
            ),
            both(
                f"Step 2: There are {len(new)} values now, so the new median is "
                + (
                    f"the middle one, {dstr(median(new))}."
                    if len(new) % 2
                    else f"halfway between {new[len(new) // 2 - 1]} and "
                    f"{new[len(new) // 2]}, which is {dstr(median(new))}."
                ),
                f"New median = {dstr(median(new))}.",
            ),
            both(
                f"Step 3: Increase = {dstr(median(new))} - {dstr(median(data))} = "
                f"{dstr(change)}.",
                f"Increase = {dstr(median(new))} - {dstr(median(data))} = {dstr(change)}.",
            ),
        ],
        title="How the median moves",
    )


def grouped_data(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    width = rng.choice([5, 10])
    start = r(0, 5) * width
    classes = [(start + i * width, start + (i + 1) * width - 1) for i in range(r(4, 5))]
    freqs = [r(1, 15) for _ in classes]
    label = ", ".join(
        f"{lo}–{hi}: {f}" for (lo, hi), f in zip(classes, freqs, strict=True)
    )

    if kind == 0:
        lo, hi = rng.choice(classes)
        return Problem(
            f"What is the class mark (mid-point) of the class {lo}–{hi}?",
            dstr(Fraction(lo + hi, 2)),
            [
                simple(
                    "The class mark is the middle of the class: add the two ends and "
                    "divide by 2."
                ),
                both(
                    f"Step 1: Class mark = ({lo} + {hi}) ÷ 2 = {lo + hi} ÷ 2 = "
                    f"{dstr(Fraction(lo + hi, 2))}.",
                    f"Class mark = ({lo} + {hi}) ÷ 2 = {dstr(Fraction(lo + hi, 2))}.",
                ),
            ],
            title="Class marks",
        )

    if kind == 1:
        while freqs.count(max(freqs)) > 1:
            freqs = [r(1, 15) for _ in classes]

        label = ", ".join(
            f"{lo}–{hi}: {f}" for (lo, hi), f in zip(classes, freqs, strict=True)
        )
        lo, hi = classes[freqs.index(max(freqs))]
        options = [f"{a}–{b}" for a, b in classes]
        return Problem(
            f"Marks (class: number of pupils) {label}. What is the modal class?",
            f"{lo}–{hi}",
            [
                simple(
                    "Frequency means how many. The modal class is the class with the "
                    "most."
                ),
                both(
                    "Step 1: Look for the biggest frequency in the list.",
                    "The modal class has the highest frequency.",
                ),
                both(
                    f"Step 2: The biggest is {max(freqs)}, for {lo}–{hi}.",
                    f"{lo}–{hi} has {max(freqs)} pupils.",
                ),
            ],
            distractors=[o for o in options if o != f"{lo}–{hi}"][:3],
            title="Modal class",
        )

    if kind == 2:
        total = sum(freqs)
        n = total
        target = (n + 1) / 2
        running = 0

        for (lo, hi), f in zip(classes, freqs, strict=True):
            running += f

            if running >= target:
                break

        options = [f"{a}–{b}" for a, b in classes]
        return Problem(
            f"Marks (class: number of pupils) {label}. In which class does the median "
            "lie?",
            f"{lo}–{hi}",
            [
                simple(
                    "The median is the middle pupil when all pupils are in order. Find "
                    "that pupil's position, then count through the classes."
                ),
                both(
                    f"Step 1: There are {n} pupils, so the median position is "
                    f"({n} + 1) ÷ 2 = {dstr(Fraction(n + 1, 2))}.",
                    f"There are {n} pupils, so the median position is ({n} + 1) ÷ 2 = "
                    f"{dstr(Fraction(n + 1, 2))}.",
                ),
                both(
                    "Step 2: Running totals: "
                    + ", ".join(
                        f"up to {b}: {t}"
                        for (_a, b), t in zip(classes, accumulate(freqs), strict=True)
                    )
                    + f". The first to reach {dstr(Fraction(n + 1, 2))} is {lo}–{hi}.",
                    "Add frequencies until the running total reaches it: the class is "
                    f"{lo}–{hi}.",
                ),
            ],
            distractors=[o for o in options if o != f"{lo}–{hi}"][:3],
            title="Median class",
        )

    if kind == 3:
        while True:
            freqs = [r(1, 12) for _ in classes]
            marks = [Fraction(lo + hi, 2) for lo, hi in classes]
            total = sum(freqs)
            fx = sum(m * f for m, f in zip(marks, freqs, strict=True))
            mean = fx / total

            if (mean * 100).denominator == 1:
                break

        label = ", ".join(
            f"{lo}–{hi}: {f}" for (lo, hi), f in zip(classes, freqs, strict=True)
        )
        return Problem(
            f"Using class marks, estimate the mean of: {label} (class: frequency).",
            dstr(mean),
            [
                simple(
                    "We do not know each exact value, so use the class mark (the "
                    "middle) for everyone in that class. Mean ≈ Σfx ÷ Σf. Σ means 'add "
                    "them all up', f is the frequency and x is the class mark."
                ),
                both(
                    "Step 1: Class marks: " + ", ".join(dstr(m) for m in marks) + ".",
                    "Class marks: " + ", ".join(dstr(m) for m in marks) + ".",
                ),
                simple(
                    "Step 2: Multiply each class mark by its frequency: "
                    + ", ".join(
                        f"{dstr(m)} × {f} = {dstr(m * f)}"
                        for m, f in zip(marks, freqs, strict=True)
                    )
                    + "."
                ),
                both(
                    f"Step 3: Add them: Σfx = {_n(fx)}. Add the frequencies: Σf = {total}.",
                    f"Σfx = {dstr(fx)} and Σf = {total}.",
                ),
                both(
                    f"Step 4: Mean ≈ {_n(fx)} ÷ {total} = {dstr(mean)}.",
                    f"Mean ≈ {dstr(fx)} ÷ {total} = {dstr(mean)}.",
                ),
            ],
            title="Estimated mean",
        )

    facts = [
        (
            "True or false: the bars of a histogram have gaps between them.",
            False,
            "Histograms show continuous classes, so the bars touch.",
        ),
        (
            "True or false: in a histogram with equal class widths, the height of each bar shows the frequency.",
            True,
            "With equal widths, height is proportional to frequency.",
        ),
        (
            f"True or false: the class width of {classes[0][0]}–{classes[0][1]} is {width}.",
            True,
            f"Class width = {classes[1][0]} - {classes[0][0]} = {width}.",
        ),
        (
            f"True or false: the class width of {classes[1][0]}–{classes[1][1]} is {width - 1}.",
            False,
            f"The width is the gap between lower limits: {width}, not {width - 1}.",
        ),
        (
            "True or false: a mean worked out from grouped data is only an estimate.",
            True,
            "We use class marks, not the actual values.",
        ),
        (
            "True or false: the modal class is always the first class in the table.",
            False,
            "It is the class with the highest frequency, wherever it is.",
        ),
    ]
    prompt, truth, reason = rng.choice(facts)
    return Problem(
        prompt,
        None,
        [reason, simple(f"So the statement is {'true' if truth else 'false'}.")],
        truth=truth,
        title="Facts about grouped data",
    )


GENERATORS = {
    "jss3_similar_shapes": _wrap(similar_shapes, "Similar shapes"),
    "jss3_similar_areas_volumes": _wrap(similar_areas_volumes, "Similar figures"),
    "jss3_composite_areas": _wrap(composite_areas, "Composite areas"),
    "jss3_sector_area_arc": _wrap(sector_area_arc, "Sectors"),
    "jss3_segment_area": _wrap(segment_area, "Segments"),
    "jss3_trig_ratios": _wrap(trig_ratios, "Trigonometric ratios"),
    "jss3_trig_sides_angles": _wrap(_tidy(trig_sides_angles), "Trigonometry"),
    "jss3_trig_elevation_depression": _wrap(
        _tidy(trig_elevation_depression), "Heights and distances"
    ),
    "jss3_comparing_data_sets": _wrap(comparing_data_sets, "Averages"),
    "jss3_grouped_data": _wrap(grouped_data, "Grouped data"),
}
