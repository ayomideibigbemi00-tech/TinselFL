"""Generated examples and questions: JSS3 similar shapes, areas of plane
figures, trigonometry and statistics."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, article, build, commas, dec, dstr, frac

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
                f"Scale factor = new length ÷ old length = {dstr(big)} ÷ {small} = {dstr(k)}."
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
                f"Scale factor = {b}/{a}.",
                f"{c} × {b}/{a} = {dstr(other)} cm.",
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
                (
                    "The sun's rays make similar triangles, so heights and shadows are in "
                    "the same ratio."
                ),
                f"Tree = {dstr(height)} × {big_shadow} ÷ {dstr(shadow)} = {dstr(building)} m.",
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
            f"Real length = {model} × {scale} = {commas(model * scale)} cm.",
            f"{commas(model * scale)} cm = {dstr(real)} m.",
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
            ["Areas scale by the square of the length factor.", f"{k}² = {k * k}."],
            title="Area factor",
        )

    if kind == 1:
        what = rng.choice(["cube", "cylinder", "cone", "box"])
        return Problem(
            f"A {what} is enlarged so that every length is {k} times as long. How many "
            "times bigger is its volume?",
            k**3,
            ["Volumes scale by the cube of the length factor.", f"{k}³ = {k**3}."],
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
                "The length ratio is the square root of the area ratio.",
                f"√{a * a} : √{b * b} = {a} : {b}.",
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
                f"{area} m² = {commas(cm2)} cm².",
                f"Areas scale by (1/{factor})² = 1/{factor * factor}.",
                f"{commas(cm2)} ÷ {factor * factor} = {commas(int(model))} cm².",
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
            f"Length factor = {k * 10} ÷ {k * 5} = 2.",
            "Volume factor = 2³ = 8.",
            f"{small} × 8 = {commas(small * 8)} ml.",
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
                f"Square: {side} × {side} = {side * side} cm².",
                f"Triangle: ½ × {side} × {h} = {dstr(Fraction(side * h, 2))} cm².",
                f"Total = {int(area)} cm².",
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
                f"Big rectangle: {a} × {b} = {a * b} m².",
                f"Cut-out: {c} × {d} = {c * d} m².",
                f"Area = {a * b} - {c * d} = {area} m².",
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
                f"Radius = {radius} cm.",
                f"Area = ½ × 22/7 × {radius}² = {commas(int(area))} cm².",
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
                f"Square: {side}² = {side * side} cm².",
                f"Circle: 22/7 × {radius}² = {int(PI_7 * radius * radius)} cm².",
                f"Left: {side * side} - {int(PI_7 * radius * radius)} = {int(left)} cm².",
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
                f"Rectangle: {2 * radius} × {length} = {2 * radius * length} cm².",
                f"Semicircle: ½ × 22/7 × {radius}² = {int(PI_7 * radius * radius / 2)} cm².",
                f"Total = {commas(int(area))} cm².",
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
            f"Trapezium: ½ × ({a} + {b}) × {h} = {(a + b) * h // 2} m².",
            f"Shed: {shed}² = {shed * shed} m².",
            f"Uncovered: {(a + b) * h // 2} - {shed * shed} = {area} m².",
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
            [f"{angle}/360 = {frac(part)}."],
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
                f"Arc = {angle}/360 × 2πr = {frac(part)} × 2 × 22/7 × {radius}.",
                f"= {dstr(length)} cm.",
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
                f"Area = {angle}/360 × πr² = {frac(part)} × 22/7 × {radius}².",
                f"= {dstr(area)} cm².",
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
                f"Arc = {frac(part)} × 2 × 22/7 × {radius} = {int(arc)} cm.",
                f"Perimeter = {int(arc)} + {radius} + {radius} = {int(arc) + 2 * radius} cm.",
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
            f"Area = θ/360 × π × {radius}² = {radius * radius}πθ/360.",
            f"{radius * radius}θ/360 = {area}, so θ = {area} × 360 ÷ {radius * radius} = {angle}°.",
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
                "Segment = sector - triangle.",
                f"{sector} - {triangle} = {sector - triangle} cm².",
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
                f"Sector = {angle}/360 × 22/7 × {radius}² = {_n(sector)} cm².",
                f"Segment = {_n(sector)} - {_n(triangle)} = {_n(sector - triangle)} cm².",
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
                f"Sector = ¼ × 22/7 × {radius}² = {_n(sector)} cm².",
                f"Triangle = ½ × {radius} × {radius} = {_n(triangle)} cm².",
                f"Segment = {_n(sector)} - {_n(triangle)} = {_n(sector - triangle)} cm².",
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
                f"Sector = ¼ × 3.14 × {radius}² = {_n(sector)} cm².",
                f"Triangle = ½ × {radius}² = {_n(triangle)} cm².",
                f"Segment = {_n(sector - triangle)} cm².",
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
            f"Minor segment = ¼ × 22/7 × {radius}² - ½ × {radius}² = {_n(minor)} cm².",
            f"Circle = 22/7 × {radius}² = {_n(circle)} cm².",
            f"Major segment = {_n(circle)} - {_n(minor)} = {_n(circle - minor)} cm².",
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
            [f"{value} is {sides[ratio]}.", f"SOH CAH TOA: that is {ratio} θ."],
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
                f"Opposite = {a}, adjacent = {b}, hypotenuse = {c}.",
                f"{ratio} θ = {frac(value)}.",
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
                f"Draw a right-angled triangle matching {given} θ = {frac(values[given])}.",
                f"Pythagoras gives the sides {a}, {b} and {c} (hypotenuse {c}).",
                f"{want} θ = {frac(values[want])}.",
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
            f"{first} = {special[first]} and {second} = {special[second]}.",
            f"Sum = {frac(total)}.",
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
            [f"Opposite = hyp × sin 30° = {hyp} × 0.5 = {hyp // 2} cm."],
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
                (
                    f"{which.capitalize()} = hypotenuse × {ratio} {angle}° = {hyp} × "
                    f"{dstr(TRIG[angle][RATIO_INDEX[ratio]])} = {dstr(side)}."
                ),
                f"Correct to 1 decimal place: {dec(side, 1)} cm.",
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
                (
                    f"Opposite = adjacent × tan {angle}° = {adj} × {dstr(TRIG[angle][2])} = "
                    f"{dstr(opp)}."
                ),
                f"Correct to 1 decimal place: {dec(opp, 1)} cm.",
            ],
            shown=f"{dec(opp, 1)} cm",
            title="Using tan",
        )

    case = rng.choice(["equal", "half-sin", "half-cos"])
    n = r(2, 25)

    if case == "equal":
        prompt = f"A right-angled triangle has opposite {n} cm and adjacent {n} cm."
        steps = [f"tan θ = {n} ÷ {n} = 1.", "tan 45° = 1, so θ = 45°."]
        answer = 45
    elif case == "half-sin":
        prompt = (
            f"A right-angled triangle has opposite {n} cm and hypotenuse {2 * n} cm."
        )
        steps = [f"sin θ = {n} ÷ {2 * n} = 0.5.", "sin 30° = 0.5, so θ = 30°."]
        answer = 30
    else:
        prompt = (
            f"A right-angled triangle has adjacent {n} cm and hypotenuse {2 * n} cm."
        )
        steps = [f"cos θ = {n} ÷ {2 * n} = 0.5.", "cos 60° = 0.5, so θ = 60°."]
        answer = 60

    return Problem(
        f"{prompt} What is the angle θ, in degrees?",
        answer,
        steps,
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
            [f"Height = {d} × tan 45° = {d} × 1 = {d} m."],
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
                f"tan {angle}° = height ÷ {d}.",
                f"Height = {d} × {dstr(tan)} = {dstr(height)} ≈ {dec(height, 1)} m.",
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
                f"sin {angle}° = height ÷ {length}.",
                f"Height = {length} × {dstr(sin)} = {dstr(reach)} ≈ {dec(reach, 1)} m.",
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
            f"Height above eye level = {d} × {dstr(tan)} = {dstr(d * tan)} m.",
            (
                f"Add the eye height: {dstr(d * tan)} + {dstr(eye)} = {dstr(height)} ≈ "
                f"{dec(height, 1)} m."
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
                f"{outlier} is far bigger than the rest and would pull the mean up.",
                "The median is not affected by one extreme value, so it is the best choice.",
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
                "A smaller range means the marks are closer together.",
                f"{first} has the smaller range.",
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
                f"Total = {n} × {mean} = {n * mean}.",
                f"New total = {n * mean} - {removed} = {n * mean - removed}.",
                f"New mean = {n * mean - removed} ÷ {n - 1} = {dstr(new)}.",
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
                (
                    f"Totals: {n1} × {m1} = {commas(n1 * m1)} and {n2} × {m2} = "
                    f"{commas(n2 * m2)}."
                ),
                f"Combined: {commas(total)} ÷ {n1 + n2} = {dstr(mean)}.",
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
            f"In order the new data is {', '.join(map(str, new))}.",
            f"New median = {dstr(median(new))}.",
            f"Increase = {dstr(median(new))} - {dstr(median(data))} = {dstr(change)}.",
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
            [f"Class mark = ({lo} + {hi}) ÷ 2 = {dstr(Fraction(lo + hi, 2))}."],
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
                "The modal class has the highest frequency.",
                f"{lo}–{hi} has {max(freqs)} pupils.",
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
                (
                    f"There are {n} pupils, so the median position is ({n} + 1) ÷ 2 = "
                    f"{dstr(Fraction(n + 1, 2))}."
                ),
                f"Add frequencies until the running total reaches it: the class is {lo}–{hi}.",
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
                "Class marks: " + ", ".join(dstr(m) for m in marks) + ".",
                f"Σfx = {dstr(fx)} and Σf = {total}.",
                f"Mean ≈ {dstr(fx)} ÷ {total} = {dstr(mean)}.",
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
        prompt, None, [reason], truth=truth, title="Facts about grouped data"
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
