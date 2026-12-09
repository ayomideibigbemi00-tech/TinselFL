"""Generated examples and questions: JSS1 plane and solid shapes, angles and
statistics."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import Problem, article, build, commas, dstr, frac, linear, mixed

# ---------------------------------------------------------------- perimeter

POLYGONS = {
    3: "triangle",
    4: "square",
    5: "pentagon",
    6: "hexagon",
    7: "heptagon",
    8: "octagon",
    9: "nonagon",
    10: "decagon",
}


def perimeter(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        s = r(3, 25)
        return Problem(
            f"What is the perimeter of a square of side {s} cm, in cm?",
            4 * s,
            [f"A square has 4 equal sides: 4 × {s} = {4 * s} cm."],
            shown=f"{4 * s} cm",
            title="Perimeter of a square",
        )

    if kind == 1:
        a, b = r(5, 40), r(2, 20)
        return Problem(
            f"A rectangle is {a} m long and {b} m wide. What is its perimeter, "
            "in metres?",
            2 * (a + b),
            [
                "Perimeter = 2 × (length + width).",
                f"2 × ({a} + {b}) = 2 × {a + b} = {2 * (a + b)} m.",
            ],
            shown=f"{2 * (a + b)} m",
            title="Perimeter of a rectangle",
        )

    if kind == 2:
        n = r(5, 10)
        s = r(3, 15)
        return Problem(
            f"A regular {POLYGONS[n]} has sides of {s} cm. What is its perimeter, "
            "in cm?",
            n * s,
            [
                f"A {POLYGONS[n]} has {n} sides, all equal in a regular one.",
                f"{n} × {s} = {n * s} cm.",
            ],
            shown=f"{n * s} cm",
            title="Perimeter of a regular polygon",
        )

    if kind == 3:
        length, width = r(8, 40), r(3, 20)
        p = 2 * (length + width)

        if rng.random() < 0.5:
            s = r(6, 40)
            return Problem(
                f"A square plot has a perimeter of {4 * s} m. How long is each "
                "side, in metres?",
                s,
                [f"The 4 sides are equal: {4 * s} ÷ 4 = {s} m."],
                shown=f"{s} m",
                title="Working back from the perimeter",
            )

        return Problem(
            f"A rectangle has perimeter {p} cm and length {length} cm. What is its "
            "width, in cm?",
            width,
            [
                f"Length + width is half the perimeter: {p} ÷ 2 = {p // 2}.",
                f"Width = {p // 2} - {length} = {width} cm.",
            ],
            shown=f"{width} cm",
            title="Working back from the perimeter",
        )

    if kind == 4:
        big_l, big_w = r(10, 30), r(8, 20)
        cut_l, cut_w = r(2, big_l - 3), r(2, big_w - 3)
        p = 2 * (big_l + big_w)
        return Problem(
            f"An L-shaped room is {article(big_l)} {big_l} m by {big_w} m "
            f"rectangle with {article(cut_l)} {cut_l} m by {cut_w} m rectangle "
            "cut from one corner. What is the "
            "perimeter of the room, in metres?",
            p,
            [
                (
                    "Cutting a rectangle from a corner moves two edges inwards but "
                    "does not change their total length."
                ),
                (
                    f"So the perimeter equals that of the full rectangle: 2 × ({big_l}"
                    f" + {big_w}) = {p} m."
                ),
            ],
            shown=f"{p} m",
            title="Perimeter of an L-shape",
        )

    length, width = r(10, 60), r(8, 40)
    gate = r(2, 4)
    rate = r(5, 30) * 100
    fence = 2 * (length + width) - gate
    cost = fence * rate
    return Problem(
        f"A farm is a rectangle {length} m by {width} m. It is fenced all round "
        f"except for a gate {gate} m wide. Fencing costs ₦{commas(rate)} per "
        "metre. What is the cost of the fencing, in naira?",
        cost,
        [
            f"Perimeter = 2 × ({length} + {width}) = {2 * (length + width)} m.",
            f"Leave out the gate: {2 * (length + width)} - {gate} = {fence} m.",
            f"Cost = {fence} × ₦{commas(rate)} = ₦{commas(cost)}.",
        ],
        shown=f"₦{commas(cost)}",
        title="Cost of fencing",
    )


# ---------------------------------------------------------------- area


def area_rectangles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        a, b = r(3, 20), r(2, 15)
        return Problem(
            f"What is the area of a rectangle {a} cm long and {b} cm wide, in cm²?",
            a * b,
            [f"Area = length × width = {a} × {b} = {a * b} cm²."],
            shown=f"{a * b} cm²",
            title="Area of a rectangle",
        )

    if kind == 1:
        s = r(4, 25)
        return Problem(
            f"A square has an area of {s * s} m². How long is each side, in metres?",
            s,
            [
                f"Area of a square = side × side, so side × side = {s * s}.",
                f"{s} × {s} = {s * s}, so each side is {s} m.",
            ],
            shown=f"{s} m",
            title="Side from area",
        )

    if kind == 2:
        a, b = r(4, 30), r(3, 20)
        return Problem(
            f"A rectangle has area {a * b} cm² and length {a} cm. What is its "
            "width, in cm?",
            b,
            [f"Width = area ÷ length = {a * b} ÷ {a} = {b} cm."],
            shown=f"{b} cm",
            title="A missing side",
        )

    if kind == 3:
        a, b = r(6, 15), r(4, 10)
        c, d = r(2, a - 2), r(2, 8)
        total = a * b + c * d
        return Problem(
            f"An L-shaped floor is made of two rectangles: {a} m by {b} m and "
            f"{c} m by {d} m. What is its total area, in m²?",
            total,
            [
                f"First rectangle: {a} × {b} = {a * b} m².",
                f"Second rectangle: {c} × {d} = {c * d} m².",
                f"Total: {a * b} + {c * d} = {total} m².",
            ],
            shown=f"{total} m²",
            title="Area of an L-shape",
        )

    if kind == 4:
        while True:
            a, b = r(4, 12), r(3, 6)
            cover = rng.choice([4, 5, 6, 8, 10])

            if a * b % cover:
                break

        tins = math.ceil(a * b / cover)

        return Problem(
            f"A wall is {a} m long and {b} m high. One tin of paint covers {cover} "
            "m². How many whole tins must be bought?",
            tins,
            [
                f"Area of the wall: {a} × {b} = {a * b} m².",
                f"{a * b} ÷ {cover} = {mixed(Fraction(a * b, cover))} tins.",
                f"Part of a tin is not enough, so round up: {tins} tins.",
            ],
            title="Tins of paint",
        )

    a, b = r(3, 8), r(2, 6)
    tile = rng.choice([20, 25, 50])
    per_row, rows = a * 100 // tile, b * 100 // tile
    return Problem(
        f"A floor {a} m by {b} m is covered with square tiles of side {tile} cm. "
        "How many tiles are needed?",
        per_row * rows,
        [
            f"Change to cm: {a} m = {a * 100} cm and {b} m = {b * 100} cm.",
            (
                f"Tiles along the length: {a * 100} ÷ {tile} = {per_row}. Along the "
                f"width: {b * 100} ÷ {tile} = {rows}."
            ),
            f"Total: {per_row} × {rows} = {per_row * rows} tiles.",
        ],
        title="Tiling a floor",
    )


def area_triangles_parallelograms(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        b, h = r(2, 20) * 2, r(3, 15)
        return Problem(
            f"A triangle has base {b} cm and height {h} cm. What is its area, in cm²?",
            b * h // 2,
            [f"Area = 1/2 × base × height = 1/2 × {b} × {h} = {b * h // 2} cm²."],
            shown=f"{b * h // 2} cm²",
            title="Area of a triangle",
        )

    if kind == 1:
        b, h, slant = r(4, 20), r(3, 12), 0
        slant = h + r(1, 5)
        return Problem(
            f"A parallelogram has base {b} m and perpendicular height {h} m. Its "
            f"slanting sides are {slant} m long. What is its area, in m²?",
            b * h,
            [
                (
                    "Area of a parallelogram = base × perpendicular height. The "
                    "slanting side is not used."
                ),
                f"{b} × {h} = {b * h} m².",
            ],
            shown=f"{b * h} m²",
            title="Area of a parallelogram",
        )

    if kind == 2:
        a, c, h = r(3, 15), r(4, 20), r(2, 12) * 2
        area = (a + c) * h // 2
        return Problem(
            f"A trapezium has parallel sides {a} cm and {c} cm, and height {h} cm. "
            "What is its area, in cm²?",
            area,
            [
                "Area = 1/2 × (sum of parallel sides) × height.",
                f"1/2 × ({a} + {c}) × {h} = 1/2 × {a + c} × {h} = {area} cm².",
            ],
            shown=f"{area} cm²",
            title="Area of a trapezium",
        )

    if kind == 3:
        b, h = r(2, 15) * 2, r(3, 20)
        area = b * h // 2
        return Problem(
            f"A triangle has area {area} cm² and base {b} cm. What is its height, "
            "in cm?",
            h,
            [
                (
                    f"Area = 1/2 × base × height, so {area} = 1/2 × {b} × height = "
                    f"{b // 2} × height."
                ),
                f"Height = {area} ÷ {b // 2} = {h} cm.",
            ],
            shown=f"{h} cm",
            title="Height from area",
        )

    if kind == 4:
        b, h = r(4, 20), r(2, 15)
        return Problem(
            f"A right-angled triangle has the two shorter sides {b} cm and "
            f"{2 * h} cm. What is its area, in cm²?",
            b * h,
            [
                (
                    "The two shorter sides of a right-angled triangle are at right "
                    "angles, so one is the base and the other the height."
                ),
                f"Area = 1/2 × {b} × {2 * h} = {b * h} cm².",
            ],
            shown=f"{b * h} cm²",
            title="A right-angled triangle",
        )

    w, length = r(4, 12), r(6, 20)
    roof = r(2, 6) * 2
    area = w * length + w * roof // 2
    return Problem(
        f"The front of a house is a rectangle {w} m wide and {length} m high with a "
        f"triangle on top of the same width and {roof} m high. What is the total "
        "area of the front, in m²?",
        area,
        [
            f"Rectangle: {w} × {length} = {w * length} m².",
            f"Triangle: 1/2 × {w} × {roof} = {w * roof // 2} m².",
            f"Total: {w * length} + {w * roof // 2} = {area} m².",
        ],
        shown=f"{area} m²",
        title="A compound shape",
    )


# (question, answer, distractors, reason), easiest first.
SHAPE_FACTS = [
    (
        "How many sides does a pentagon have?",
        "5",
        ["4", "6", "8"],
        "Penta- means five.",
    ),
    ("How many sides does a hexagon have?", "6", ["5", "7", "8"], "Hexa- means six."),
    (
        "Which shape has four equal sides and four right angles?",
        "Square",
        ["Rhombus", "Rectangle", "Kite"],
        ("A rhombus has equal sides but need not have right angles."),
    ),
    (
        "A triangle has all three sides equal. What kind of triangle is it?",
        "Equilateral",
        ["Isosceles", "Scalene", "Right-angled"],
        "All sides equal means equilateral.",
    ),
    (
        "A triangle has no two sides equal. What kind of triangle is it?",
        "Scalene",
        ["Isosceles", "Equilateral", "Right-angled"],
        "No equal sides means scalene.",
    ),
    (
        "Which shape has two pairs of equal adjacent sides and one line of symmetry?",
        "Kite",
        ["Rhombus", "Trapezium", "Parallelogram"],
        "In a kite the equal sides are next to each other.",
    ),
    (
        "How many lines of symmetry does a square have?",
        "4",
        ["2", "1", "8"],
        "Two through opposite corners and two through midpoints of opposite sides.",
    ),
    (
        "How many lines of symmetry does a rectangle (that is not a square) have?",
        "2",
        ["4", "1", "0"],
        "Only the two lines through midpoints of opposite sides.",
    ),
    (
        (
            "Which shape has opposite sides parallel and equal, but no right angles and "
            "unequal adjacent sides?"
        ),
        "Parallelogram",
        ["Rectangle", "Rhombus", "Kite"],
        "That describes a general parallelogram.",
    ),
    (
        "What is the name of a polygon with 8 sides?",
        "Octagon",
        ["Hexagon", "Heptagon", "Decagon"],
        "Octa- means eight.",
    ),
    (
        "How many lines of symmetry does an equilateral triangle have?",
        "3",
        ["1", "0", "6"],
        "One from each corner to the middle of the opposite side.",
    ),
    (
        "What is the name of a polygon with 10 sides?",
        "Decagon",
        ["Nonagon", "Octagon", "Dodecagon"],
        "Deca- means ten.",
    ),
]


def plane_shape_properties(rng: random.Random, level: float) -> Problem:
    if rng.random() < 0.25:
        r = rng.randint(2, 20 + int(40 * level))

        if rng.random() < 0.5:
            return Problem(
                f"A circle has radius {r} cm. What is its diameter, in cm?",
                2 * r,
                ["The diameter is twice the radius.", f"2 × {r} = {2 * r} cm."],
                shown=f"{2 * r} cm",
                title="Radius and diameter",
            )

        return Problem(
            f"A circle has diameter {2 * r} cm. What is its radius, in cm?",
            r,
            ["The radius is half the diameter.", f"{2 * r} ÷ 2 = {r} cm."],
            shown=f"{r} cm",
            title="Radius and diameter",
        )

    position = min(len(SHAPE_FACTS) - 1, int(level * len(SHAPE_FACTS)))
    question, answer, wrong, reason = SHAPE_FACTS[
        rng.randint(max(0, position - 2), position)
    ]
    return Problem(
        question,
        answer,
        [reason],
        distractors=wrong,
        title="Properties of plane shapes",
    )


# ---------------------------------------------------------------- solids

BASES = {3: "triangular", 4: "square", 5: "pentagonal", 6: "hexagonal", 8: "octagonal"}


def cubes_cuboids(rng: random.Random, level: float) -> Problem:
    n = rng.choice([3, 4, 5, 6, 8] if level >= 0.4 else [3, 4])
    pyramid = level >= 0.3 and rng.random() < 0.5
    part = rng.choice(["faces", "edges", "vertices"])

    if level < 0.1:
        solid = rng.choice(["cube", "cuboid"])
        counts = {"faces": 6, "edges": 12, "vertices": 8}
        return Problem(
            f"How many {part} does a {solid} have?",
            counts[part],
            [
                f"A {solid} has 6 faces, 12 edges and 8 vertices.",
                f"So it has {counts[part]} {part}.",
            ],
            title="Faces, edges and vertices",
        )

    if pyramid:
        name = f"{BASES[n]}-based pyramid"
        counts = {"faces": n + 1, "edges": 2 * n, "vertices": n + 1}
        reason = (
            f"The base has {n} sides. A pyramid has the base plus {n} triangular "
            f"faces ({n + 1} faces), {n} base edges and {n} slant edges "
            f"({2 * n} edges), and {n} base corners plus the apex ({n + 1} "
            "vertices)."
        )
    else:
        name = f"{BASES[n]} prism" if n != 4 else "cuboid"
        counts = {"faces": n + 2, "edges": 3 * n, "vertices": 2 * n}
        reason = (
            f"The end faces have {n} sides. A prism has 2 ends and {n} side faces "
            f"({n + 2} faces), {n} edges on each end plus {n} joining them "
            f"({3 * n} edges), and {n} corners at each end ({2 * n} vertices)."
        )

    if level >= 0.8:
        f, e = counts["faces"], counts["edges"]
        v = counts["vertices"]
        return Problem(
            f"A solid has {f} faces and {e} edges. Using Euler's rule F + V - E = 2, "
            "how many vertices does it have?",
            v,
            [f"F + V - E = 2, so {f} + V - {e} = 2.", f"V = 2 - {f} + {e} = {v}."],
            title="Euler's rule",
        )

    a_name = ("an " if name[0] in "aeiou" else "a ") + name
    return Problem(
        f"How many {part} does {a_name} have?",
        counts[part],
        [reason, f"So it has {counts[part]} {part}."],
        title="Faces, edges and vertices",
    )


def volume_cuboid(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        s = r(2, 12)
        return Problem(
            f"What is the volume of a cube of side {s} cm, in cm³?",
            s**3,
            [f"Volume = side × side × side = {s} × {s} × {s} = {s**3} cm³."],
            shown=f"{s**3} cm³",
            title="Volume of a cube",
        )

    if kind == 1:
        a, b, c = r(2, 15), r(2, 12), r(2, 10)
        return Problem(
            f"A cuboid is {a} cm by {b} cm by {c} cm. What is its volume, in cm³?",
            a * b * c,
            [f"Volume = length × width × height = {a} × {b} × {c} = {a * b * c} cm³."],
            shown=f"{a * b * c} cm³",
            title="Volume of a cuboid",
        )

    if kind == 2:
        a, b, c = r(3, 15), r(2, 12), r(2, 10)
        return Problem(
            f"A cuboid has volume {a * b * c} cm³. Its length is {a} cm and its "
            f"width is {b} cm. What is its height, in cm?",
            c,
            [
                f"Base area = {a} × {b} = {a * b} cm².",
                f"Height = volume ÷ base area = {a * b * c} ÷ {a * b} = {c} cm.",
            ],
            shown=f"{c} cm",
            title="A missing length",
        )

    if kind == 3:
        a, b, c = r(2, 8) * 10, r(2, 6) * 10, r(2, 6) * 10
        litres = a * b * c // 1000
        return Problem(
            f"A water tank measures {a} cm by {b} cm by {c} cm. How many litres "
            "does it hold when full?",
            litres,
            [
                f"Volume = {a} × {b} × {c} = {commas(a * b * c)} cm³.",
                (
                    f"1 litre = 1,000 cm³, so {commas(a * b * c)} ÷ 1,000 = {litres} "
                    "litres."
                ),
            ],
            shown=f"{litres} litres",
            title="Volume and capacity",
        )

    if kind == 4:
        s = rng.choice([2, 3, 4, 5])
        a, b, c = s * r(2, 6), s * r(2, 5), s * r(2, 4)
        count = (a // s) * (b // s) * (c // s)
        return Problem(
            f"How many cubes of side {s} cm fit exactly into a box {a} cm by {b} cm "
            f"by {c} cm?",
            count,
            [
                (
                    f"Along each edge: {a} ÷ {s} = {a // s}, {b} ÷ {s} = {b // s}, "
                    f"{c} ÷ {s} = {c // s}."
                ),
                f"Number of cubes: {a // s} × {b // s} × {c // s} = {count}.",
            ],
            title="Packing cubes",
        )

    a, b = r(2, 10), r(2, 8)
    depth = rng.choice([Fraction(1, 2), Fraction(3, 2), Fraction(2), Fraction(5, 2)])
    volume = a * b * depth
    return Problem(
        f"A swimming pool is {a} m long and {b} m wide, and the water is "
        f"{dstr(depth)} m deep. What volume of water is in it, in m³?",
        dstr(volume),
        [f"Volume = {a} × {b} × {dstr(depth)} = {dstr(volume)} m³."],
        shown=f"{dstr(volume)} m³",
        title="Volume in metres",
    )


# ---------------------------------------------------------------- angles


def _angle_kind(angle: int) -> str:
    if angle < 90:
        return "Acute"
    if angle == 90:
        return "Right angle"
    if angle < 180:
        return "Obtuse"
    if angle == 180:
        return "Straight"
    return "Reflex"


def angle_types(rng: random.Random, level: float) -> Problem:
    if level < 0.45:
        angle = rng.choice(
            [rng.randint(5, 85), rng.randint(95, 175), rng.randint(185, 355)]
        )
        kind = _angle_kind(angle)
        return Problem(
            f"What kind of angle measures {angle}°?",
            kind,
            [
                (
                    "Acute is less than 90°, obtuse is between 90° and 180°, reflex is "
                    "between 180° and 360°."
                ),
                f"{angle}° is {kind.lower()}.",
            ],
            distractors=[
                k for k in ["Acute", "Obtuse", "Reflex", "Straight"] if k != kind
            ],
            title="Kinds of angle",
        )

    if level < 0.65:
        turns = rng.choice([(1, 4), (1, 2), (3, 4), (1, 3), (2, 3), (1, 6), (5, 6)])
        f = Fraction(*turns)
        return Problem(
            f"How many degrees are there in {frac(f)} of a full turn?",
            int(360 * f),
            ["A full turn is 360°.", f"{frac(f)} × 360 = {int(360 * f)}°."],
            shown=f"{int(360 * f)}°",
            title="Turns and degrees",
        )

    hour = rng.randint(1, 11)
    minute = 0 if level < 0.85 else 30
    angle = abs(30 * hour - Fraction(11, 2) * minute)
    angle = min(angle, 360 - angle)
    time = f"{hour} o'clock" if minute == 0 else f"half past {hour}"
    steps = ["The hour hand moves 30° for each hour (360 ÷ 12)."]

    if minute:
        steps.append(
            "At half past, the minute hand points at 6 (180°) and the hour hand "
            f"is halfway between {hour} and {hour % 12 + 1}: {30 * hour + 15}°."
        )
    else:
        steps.append(f"At {hour} o'clock the hands are {hour} hour spaces apart.")

    steps.append(f"The smaller angle between them is {dstr(angle)}°.")
    return Problem(
        f"What is the smaller angle between the hands of a clock at {time}, in "
        "degrees?",
        dstr(angle),
        steps,
        shown=f"{dstr(angle)}°",
        title="Angles on a clock",
    )


def angle_facts(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a = r(15, 165)
        return Problem(
            f"Two angles on a straight line are {a}° and x°. What is x?",
            180 - a,
            [
                "Angles on a straight line add up to 180°.",
                f"x = 180 - {a} = {180 - a}.",
            ],
            title="Angles on a straight line",
        )

    if kind == 1:
        a = r(20, 160)
        return Problem(
            f"Two straight lines cross. One angle is {a}°. What is the angle "
            "next to it (not opposite it), in degrees?",
            180 - a,
            [
                "Neighbouring angles where two lines cross lie on a straight line.",
                f"180 - {a} = {180 - a}°.",
            ],
            shown=f"{180 - a}°",
            title="Where two lines cross",
        )

    if kind == 2:
        angles = [r(40, 110) for _ in range(3)]

        while sum(angles) >= 340:
            angles = [r(40, 110) for _ in range(3)]

        rest = 360 - sum(angles)
        shown = ", ".join(f"{a}°" for a in angles)
        return Problem(
            f"Four angles meet at a point: {shown} and y°. What is y?",
            rest,
            [
                "Angles at a point add up to 360°.",
                (
                    f"y = 360 - ({' + '.join(map(str, angles))}) = 360 - {sum(angles)} "
                    f"= {rest}."
                ),
            ],
            title="Angles at a point",
        )

    if kind == 3:
        x = r(10, 50)
        a, b = r(2, 4), r(5, 40)
        other = 180 - (a * x + b)

        if other <= 10:
            x = 20
            other = 180 - (a * x + b)

        return Problem(
            f"Angles of ({a}x + {b})° and {other}° lie on a straight line. What is x?",
            x,
            [
                f"({a}x + {b}) + {other} = 180.",
                f"{a}x = 180 - {other} - {b} = {a * x}, so x = {x}.",
            ],
            title="Angles with a letter",
        )

    while True:
        x = r(10, 40)
        a, b = r(2, 5), r(1, 30)
        d = r(1, a - 1)
        c = (a - d) * x + b

        if a * x + b < 180:
            break
    return Problem(
        f"Two straight lines cross. Vertically opposite angles are ({a}x + {b})° "
        f"and ({linear([(d, 'x'), (c, '')])})°. What is x?",
        x,
        [
            "Vertically opposite angles are equal.",
            (
                f"{a}x + {b} = {linear([(d, 'x'), (c, '')])}, so "
                f"{linear([(a - d, 'x')])} = {c - b} and x = {x}."
            ),
        ],
        title="Vertically opposite angles",
    )


def parallel_perpendicular(rng: random.Random, level: float) -> Problem:
    kind = rng.random()

    if kind < 0.35:
        names = rng.choice(["ABCD", "PQRS", "KLMN", "WXYZ", "EFGH"])
        shape = rng.choice(["rectangle", "square", "parallelogram"])
        i = rng.randint(0, 3)
        side = names[i] + names[(i + 1) % 4]
        opposite = names[(i + 3) % 4] + names[(i + 2) % 4]
        opposite = opposite[::-1] if rng.random() < 0.5 else opposite
        neighbours = [
            names[(i + 1) % 4] + names[(i + 2) % 4],
            names[(i + 3) % 4] + names[i],
            names[i] + names[(i + 2) % 4],
        ]
        return Problem(
            f"In {shape} {names}, which side is parallel to {side}?",
            opposite,
            [
                f"The corners go round in order {', '.join(names)}.",
                (
                    f"In a {shape}, opposite sides are parallel. The side opposite "
                    f"{side} is {opposite}."
                ),
            ],
            distractors=neighbours,
            title="Parallel sides",
        )

    if kind < 0.75:
        a = rng.randint(5, 85)
        return Problem(
            f"OA and OB are perpendicular. A line OC lies between them, with angle "
            f"AOC = {a}°. What is angle COB, in degrees?",
            90 - a,
            [
                "Perpendicular lines meet at 90°.",
                f"Angle COB = 90 - {a} = {90 - a}°.",
            ],
            shown=f"{90 - a}°",
            title="Perpendicular lines",
        )

    facts = [
        (
            "True or false: parallel lines are always the same distance apart.",
            True,
            "That is what parallel means: they never get closer or further apart.",
        ),
        (
            (
                "True or false: two lines that are both perpendicular to the same line are "
                "parallel to each other (all in a flat plane)."
            ),
            True,
            "Both make 90° with the same line, so they run in the same direction.",
        ),
        (
            "True or false: the diagonals of a rectangle are always perpendicular.",
            False,
            "They are only perpendicular when the rectangle is a square.",
        ),
        (
            "True or false: the diagonals of a rhombus are perpendicular.",
            True,
            "A rhombus's diagonals cross at right angles.",
        ),
        (
            "True or false: a trapezium has two pairs of parallel sides.",
            False,
            "A trapezium has exactly one pair of parallel sides.",
        ),
        (
            "True or false: perpendicular lines meet at 180°.",
            False,
            "Perpendicular lines meet at 90°.",
        ),
    ]
    prompt, truth, reason = rng.choice(facts)
    return Problem(
        prompt, None, [reason], truth=truth, title="Parallel and perpendicular"
    )


def angles_parallel_lines(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a = r(25, 155)
        pair = rng.choice(["corresponding", "alternate"])
        return Problem(
            f"A transversal crosses two parallel lines. One of a pair of {pair} "
            f"angles is {a}°. What is the other, in degrees?",
            a,
            [f"{pair.capitalize()} angles between parallel lines are equal."],
            shown=f"{a}°",
            title="Corresponding and alternate angles",
        )

    if kind == 1:
        a = r(25, 155)
        return Problem(
            f"A co-interior angle between two parallel lines is {a}°. What is the "
            "other co-interior angle, in degrees?",
            180 - a,
            [
                "Co-interior (allied) angles add up to 180°.",
                f"180 - {a} = {180 - a}°.",
            ],
            shown=f"{180 - a}°",
            title="Co-interior angles",
        )

    if kind == 2:
        a = r(25, 155)
        return Problem(
            f"A transversal crosses two parallel lines, making an angle of {a}° at "
            "the top line. What is the angle vertically opposite its "
            "corresponding angle at the bottom line, in degrees?",
            a,
            [
                f"The corresponding angle at the bottom line is {a}°.",
                f"Its vertically opposite angle is also {a}°.",
            ],
            shown=f"{a}°",
            title="Two steps",
        )

    if kind == 3:
        y, k = r(10, 40), r(2, 4)
        b = r(0, 20)
        angle = k * y + b

        if angle >= 170:
            y = 20
            angle = k * y + b

        pair = rng.choice(["corresponding", "alternate"])
        inside = f"{k}y + {b}" if b else f"{k}y"
        return Problem(
            f"{pair.capitalize()} angles between parallel lines are ({inside})° "
            f"and {angle}°. What is y?",
            y,
            [
                f"{pair.capitalize()} angles are equal: {inside} = {angle}.",
                f"{k}y = {angle - b}, so y = {y}.",
            ],
            title="Angles with a letter",
        )

    y = r(10, 30)
    k, b = r(2, 4), r(5, 30)
    first = k * y + b

    while first >= 170:
        y -= 5
        first = k * y + b

    other = 180 - first
    return Problem(
        f"Co-interior angles between parallel lines are ({k}y + {b})° and "
        f"{other}°. What is y?",
        y,
        [
            f"Co-interior angles add up to 180°: {k}y + {b} + {other} = 180.",
            f"{k}y = 180 - {b} - {other} = {k * y}, so y = {y}.",
        ],
        title="Angles with a letter",
    )


def angles_in_triangle(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        a, b = r(20, 90), r(20, 70)
        return Problem(
            f"Two angles of a triangle are {a}° and {b}°. What is the third angle, "
            "in degrees?",
            180 - a - b,
            [
                "The angles of a triangle add up to 180°.",
                f"180 - {a} - {b} = {180 - a - b}°.",
            ],
            shown=f"{180 - a - b}°",
            title="The third angle",
        )

    if kind == 1:
        base = r(25, 85)
        return Problem(
            f"The base angles of an isosceles triangle are each {base}°. What is "
            "the third angle, in degrees?",
            180 - 2 * base,
            [
                "The two base angles are equal.",
                f"180 - 2 × {base} = {180 - 2 * base}°.",
            ],
            shown=f"{180 - 2 * base}°",
            title="An isosceles triangle",
        )

    if kind == 2:
        top = r(10, 80) * 2
        base = (180 - top) // 2
        return Problem(
            f"The angle between the two equal sides of an isosceles triangle is "
            f"{top}°. What is each base angle, in degrees?",
            base,
            [
                f"The two base angles share 180 - {top} = {180 - top}°.",
                f"Each is {180 - top} ÷ 2 = {base}°.",
            ],
            shown=f"{base}°",
            title="An isosceles triangle",
        )

    if kind == 3:
        a, b = r(30, 80), r(30, 80)
        return Problem(
            f"Two interior angles of a triangle are {a}° and {b}°. What is the "
            "exterior angle at the third corner, in degrees?",
            a + b,
            [
                "An exterior angle equals the sum of the two interior opposite angles.",
                f"{a} + {b} = {a + b}°.",
            ],
            shown=f"{a + b}°",
            title="Exterior angle",
        )

    if kind == 4:
        parts = rng.choice(
            [(1, 2, 3), (2, 3, 4), (1, 1, 4), (3, 4, 5), (1, 3, 5), (2, 3, 5)]
        )
        total = sum(parts)
        unit = Fraction(180, total)

        if unit.denominator != 1:
            parts, total, unit = (1, 2, 3), 6, Fraction(30)

        labels = [f"{p}x°" if p > 1 else "x°" for p in parts]
        names = f"{labels[0]}, {labels[1]} and {labels[2]}"
        return Problem(
            f"The angles of a triangle are {names}. What is x?",
            int(unit),
            [
                f"{' + '.join(str(p) + 'x' if p > 1 else 'x' for p in parts)} = 180.",
                f"{total}x = 180, so x = {unit}.",
            ],
            title="Angles with a letter",
        )

    x = r(10, 40)
    a = r(20, 60)
    b = 180 - a - 2 * x - 10

    while b <= 10:
        x = r(10, 30)
        a = r(20, 50)
        b = 180 - a - 2 * x - 10

    return Problem(
        f"The angles of a triangle are {a}°, (2x + 10)° and {b}°. What is x?",
        x,
        [
            f"{a} + 2x + 10 + {b} = 180.",
            f"2x = 180 - {a + 10 + b} = {2 * x}, so x = {x}.",
        ],
        title="Angles with a letter",
    )


# ---------------------------------------------------------------- data

FRUITS = ["mango", "orange", "banana", "pawpaw", "pineapple", "guava"]


def data_collection(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        bundles, singles = r(1, 6), r(1, 4)
        return Problem(
            f"A tally shows {bundles} complete bundle{'s' if bundles > 1 else ''} of "
            f"five and then {singles} single stroke{'s' if singles > 1 else ''}. "
            "How many items is that?",
            5 * bundles + singles,
            [
                "Each bundle (four strokes crossed by a fifth) stands for 5.",
                f"{bundles} × 5 + {singles} = {5 * bundles + singles}.",
            ],
            title="Reading a tally",
        )

    if kind == 1:
        start = r(34, 38)
        sizes = list(range(start, start + 4))
        counts = [r(2, 15) for _ in sizes]
        table = ", ".join(
            f"size {s}: {c} pupils" for s, c in zip(sizes, counts, strict=True)
        )
        return Problem(
            f"A frequency table of shoe sizes shows {table}. How many pupils were "
            "asked?",
            sum(counts),
            [
                "Add all the frequencies.",
                f"{' + '.join(map(str, counts))} = {sum(counts)}.",
            ],
            title="Reading a frequency table",
        )

    if kind == 2:
        key = rng.choice([2, 4, 5, 10, 20])
        symbols = r(2, 9)
        half = rng.random() < 0.5 and key % 2 == 0
        value = key * symbols + (key // 2 if half else 0)
        shown = f"{symbols} and a half" if half else str(symbols)
        return Problem(
            f"In a pictogram, one symbol stands for {key} bags of rice. A row "
            f"shows {shown} symbols. How many bags is that?",
            value,
            [
                f"Each whole symbol is {key} bags"
                + (f" and half a symbol is {key // 2}." if half else "."),
                f"{symbols} × {key}"
                + (f" + {key // 2}" if half else "")
                + f" = {value}.",
            ],
            title="Reading a pictogram",
        )

    fruits = rng.sample(FRUITS, 4)
    counts = rng.sample(range(3, 30), 4)
    chart = ", ".join(f"{c} for {f}" for f, c in zip(fruits, counts, strict=True))

    if kind == 3:
        i, j = rng.sample(range(4), 2)

        if counts[i] < counts[j]:
            i, j = j, i

        return Problem(
            f"A bar chart of favourite fruits has bars of height {chart}. How many "
            f"more pupils chose {fruits[i]} than {fruits[j]}?",
            counts[i] - counts[j],
            [f"{counts[i]} - {counts[j]} = {counts[i] - counts[j]}."],
            title="Reading a bar chart",
        )

    top = fruits[counts.index(max(counts))]
    share = Fraction(max(counts), sum(counts))
    return Problem(
        f"A bar chart of favourite fruits has bars of height {chart}. What "
        f"fraction of the pupils chose {top}? Give a fraction in lowest terms.",
        frac(share),
        [
            f"Total pupils: {' + '.join(map(str, counts))} = {sum(counts)}.",
            f"{top.capitalize()}: {max(counts)} out of {sum(counts)} = {frac(share)}.",
        ],
        title="Fractions from a bar chart",
    )


def _list_text(values: list) -> str:
    return ", ".join(dstr(v) if isinstance(v, Fraction) else str(v) for v in values)


def mode_median(rng: random.Random, level: float) -> Problem:
    r = rng.randint

    if level < 0.3:
        count = r(6, 9)

        while True:
            values = [r(1, 12) for _ in range(count)]
            tally = {v: values.count(v) for v in values}
            top = max(tally.values())
            modes = [v for v, c in tally.items() if c == top]

            if top > 1 and len(modes) == 1:
                break

        return Problem(
            f"What is the mode of {_list_text(values)}?",
            modes[0],
            [
                "The mode is the value that appears most often.",
                f"{modes[0]} appears {top} times, more than any other value.",
            ],
            title="Finding the mode",
        )

    count = r(5, 9) if level < 0.6 else r(3, 5) * 2
    values = [r(1, 30 + int(40 * level)) for _ in range(count)]
    ordered = sorted(values)
    middle = count // 2

    if count % 2:
        median = Fraction(ordered[middle])
        how = f"There are {count} values, so the median is value number {middle + 1}: {ordered[middle]}."
    else:
        median = Fraction(ordered[middle - 1] + ordered[middle], 2)
        how = (
            f"There are {count} values, so the median is halfway between values "
            f"{middle} and {middle + 1}: ({ordered[middle - 1]} + {ordered[middle]}) "
            f"÷ 2 = {dstr(median)}."
        )

    return Problem(
        f"What is the median of {_list_text(values)}?",
        dstr(median),
        [f"Put the values in order: {_list_text(ordered)}.", how],
        title="Finding the median",
    )


def mean(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind <= 1:
        count = r(4, 6) + kind
        while True:
            values = [r(2, 20 + 30 * kind) for _ in range(count)]

            if sum(values) % count == 0:
                break

        m = sum(values) // count
        return Problem(
            f"What is the mean of {_list_text(values)}?",
            m,
            [
                f"Add them: {' + '.join(map(str, values))} = {sum(values)}.",
                f"Divide by how many there are: {sum(values)} ÷ {count} = {m}.",
            ],
            title="Finding the mean",
        )

    if kind == 2:
        count, m = r(4, 12), r(8, 40)
        return Problem(
            f"The mean age of {count} children is {m} years. What is the total of "
            "their ages, in years?",
            count * m,
            ["Total = mean × number of values.", f"{m} × {count} = {count * m} years."],
            title="From the mean to the total",
        )

    if kind == 3:
        count = r(4, 6)
        m = r(12, 40)
        known = [r(m - 10, m + 10) for _ in range(count - 1)]
        missing = count * m - sum(known)

        while missing <= 0:
            known = [r(m - 8, m + 8) for _ in range(count - 1)]
            missing = count * m - sum(known)

        return Problem(
            f"The mean of {count} numbers is {m}. {count - 1} of them are "
            f"{_list_text(known)}. What is the last number?",
            missing,
            [
                f"The total must be {count} × {m} = {count * m}.",
                f"The known numbers add to {sum(known)}.",
                f"The last number is {count * m} - {sum(known)} = {missing}.",
            ],
            title="A missing value",
        )

    count = r(3, 5)

    while True:
        values = [Fraction(r(10, 99), 10) for _ in range(count)]
        m = sum(values) / count

        if (m * 100).denominator == 1:
            break

    return Problem(
        f"What is the mean of {_list_text(values)}?",
        dstr(m),
        [
            f"Add them: {' + '.join(dstr(v) for v in values)} = {dstr(sum(values))}.",
            f"Divide by {count}: {dstr(sum(values))} ÷ {count} = {dstr(m)}.",
        ],
        title="Mean of decimals",
    )


COLOURS = ["red", "blue", "green", "yellow", "white", "black"]


def simple_probability(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    tail = "Give a fraction in lowest terms, for example 2/5."

    if kind == 0:
        target = rng.choice([[6], [1, 2], [2, 4, 6], [1, 3, 5], [5, 6], [1, 2, 3, 4]])
        words = {
            (6,): "a 6",
            (1, 2): "a number less than 3",
            (2, 4, 6): "an even number",
            (1, 3, 5): "an odd number",
            (5, 6): "a number greater than 4",
            (1, 2, 3, 4): "a number less than 5",
        }[tuple(target)]
        p = Fraction(len(target), 6)
        return Problem(
            f"A fair die is rolled. What is the probability of getting {words}? {tail}",
            frac(p),
            [
                "There are 6 equally likely outcomes.",
                (
                    f"The favourable ones are {', '.join(map(str, target))}: "
                    f"{len(target)} of them, so P = {len(target)}/6 = {frac(p)}."
                ),
            ],
            title="Rolling a die",
        )

    if kind <= 2:
        colours = rng.sample(COLOURS, 2 + kind)
        counts = [r(1, 9) for _ in colours]
        pick = rng.randrange(len(colours))
        p = Fraction(counts[pick], sum(counts))

        while p.denominator == 1:
            counts[pick - 1] += 1
            p = Fraction(counts[pick], sum(counts))

        contents = ", ".join(
            f"{c} {col}" for c, col in zip(counts, colours, strict=True)
        )
        return Problem(
            f"A bag has {contents} beads. One bead is taken without looking. What "
            f"is the probability it is {colours[pick]}? {tail}",
            frac(p),
            [
                f"Total beads: {sum(counts)}.",
                (
                    f"{colours[pick].capitalize()} beads: {counts[pick]}, so P = "
                    f"{counts[pick]}/{sum(counts)} = {frac(p)}."
                ),
            ],
            title="Beads in a bag",
        )

    if kind == 3:
        p = Fraction(r(1, 19), 20)

        while p.denominator == 1:
            p = Fraction(r(1, 19), 20)

        return Problem(
            f"The probability that it rains tomorrow is {frac(p)}. What is the "
            f"probability that it does not rain? {tail}",
            frac(1 - p),
            [
                "It either rains or it does not, so the two probabilities add to 1.",
                f"1 - {frac(p)} = {frac(1 - p)}.",
            ],
            title="The event not happening",
        )

    top = rng.choice([10, 12, 15, 20, 25, 30])
    kind_of = rng.choice(
        ["a multiple of 3", "a multiple of 5", "a prime number", "a square number"]
    )
    tests = {
        "a multiple of 3": lambda n: n % 3 == 0,
        "a multiple of 5": lambda n: n % 5 == 0,
        "a prime number": lambda n: n > 1 and all(n % d for d in range(2, n)),
        "a square number": lambda n: math.isqrt(n) ** 2 == n,
    }
    good = [n for n in range(1, top + 1) if tests[kind_of](n)]
    p = Fraction(len(good), top)
    return Problem(
        f"Cards numbered 1 to {top} are shuffled and one is picked. What is the "
        f"probability that it shows {kind_of}? {tail}",
        frac(p),
        [
            f"There are {top} equally likely cards.",
            (
                f"The favourable ones are {', '.join(map(str, good))}: {len(good)} of "
                f"them, so P = {len(good)}/{top} = {frac(p)}."
            ),
        ],
        title="Numbered cards",
    )


def pie_charts(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    total = rng.choice([30, 36, 40, 45, 60, 72, 90, 120, 180, 360, 720])

    def share(lo: int = 1) -> int:
        while True:
            part = r(lo, total - 1)

            if (360 * part) % total == 0:
                return part

    if kind == 0:
        part = share()
        angle = 360 * part // total
        return Problem(
            f"In a pie chart of {total} pupils, {part} chose rice. What is the "
            "angle of the rice sector, in degrees?",
            angle,
            [
                f"Each pupil gets 360 ÷ {total} = {dstr(Fraction(360, total))}°.",
                f"{part} × {dstr(Fraction(360, total))} = {angle}°.",
            ],
            shown=f"{angle}°",
            title="Angle of a sector",
        )

    if kind == 1:
        angle = rng.choice([30, 45, 60, 72, 90, 120, 135, 150, 180, 210, 240, 270])
        return Problem(
            f"A sector of a pie chart has an angle of {angle}°. What fraction of "
            "the whole is it? Give a fraction in lowest terms.",
            frac(Fraction(angle, 360)),
            [
                "The whole circle is 360°.",
                f"{angle}/360 = {frac(Fraction(angle, 360))}.",
            ],
            title="Sector as a fraction",
        )

    if kind == 2:
        part = share()
        angle = 360 * part // total
        return Problem(
            f"A pie chart shows how {total} students travel to school. The bus "
            f"sector is {angle}°. How many students take the bus?",
            part,
            [
                f"{angle}° out of 360° is {frac(Fraction(angle, 360))} of the whole.",
                f"{frac(Fraction(angle, 360))} × {total} = {part} students.",
            ],
            title="From angle to number",
        )

    if kind == 3:
        angles = []

        while True:
            angles = [r(2, 12) * 10 for _ in range(3)]

            if sum(angles) < 340:
                break

        rest = 360 - sum(angles)
        return Problem(
            f"A pie chart has four sectors. Three of them are {angles[0]}°, "
            f"{angles[1]}° and {angles[2]}°. What is the fourth angle, in degrees?",
            rest,
            [
                "The angles of a pie chart add up to 360°.",
                f"360 - {sum(angles)} = {rest}°.",
            ],
            shown=f"{rest}°",
            title="The missing sector",
        )

    while True:
        budget = rng.choice([36_000, 72_000, 90_000, 120_000, 180_000])
        angle = rng.choice([40, 60, 80, 100, 120, 150])

        if budget * angle % 360 == 0:
            break

    amount = budget * angle // 360
    return Problem(
        f"A family's monthly budget of ₦{commas(budget)} is shown in a pie chart. "
        f"The food sector is {angle}°. How much is spent on food, in naira?",
        amount,
        [
            f"Food is {angle}/360 = {frac(Fraction(angle, 360))} of the budget.",
            f"{frac(Fraction(angle, 360))} × ₦{commas(budget)} = ₦{commas(amount)}.",
        ],
        shown=f"₦{commas(amount)}",
        title="A budget pie chart",
    )


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


GENERATORS = {
    "jss1_perimeter": _wrap(perimeter, "Perimeter"),
    "jss1_area_rectangles": _wrap(area_rectangles, "Area"),
    "jss1_area_triangles_parallelograms": _wrap(area_triangles_parallelograms, "Area"),
    "jss1_plane_shape_properties": _wrap(plane_shape_properties, "Plane shapes"),
    "jss1_cubes_cuboids": _wrap(cubes_cuboids, "Solid shapes"),
    "jss1_volume_cuboid": _wrap(volume_cuboid, "Volume"),
    "jss1_angle_types": _wrap(angle_types, "Angles"),
    "jss1_angle_facts": _wrap(angle_facts, "Angles"),
    "jss1_parallel_perpendicular": _wrap(parallel_perpendicular, "Lines"),
    "jss1_angles_parallel_lines": _wrap(angles_parallel_lines, "Angles"),
    "jss1_angles_in_triangle": _wrap(angles_in_triangle, "Angles"),
    "jss1_data_collection": _wrap(data_collection, "Data"),
    "jss1_mode_median": _wrap(mode_median, "Averages"),
    "jss1_mean": _wrap(mean, "Averages"),
    "jss1_simple_probability": _wrap(simple_probability, "Probability"),
    "jss1_pie_charts": _wrap(pie_charts, "Pie charts"),
}
