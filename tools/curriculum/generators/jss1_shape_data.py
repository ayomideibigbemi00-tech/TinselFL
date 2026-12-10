"""Generated examples and questions: JSS1 plane and solid shapes, angles and
statistics."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from ..qlib import (
    Problem,
    article,
    both,
    build,
    commas,
    dstr,
    frac,
    linear,
    mixed,
    simple,
)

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
            [
                simple(
                    "Perimeter means the distance all the way round the edge of "
                    "the shape. Add up the lengths of all the sides."
                ),
                both(
                    f"A square has 4 sides, all the same length. So add {s} four "
                    f"times: {s} + {s} + {s} + {s}.",
                    "A square has 4 equal sides.",
                ),
                f"That is the same as 4 × {s} = {4 * s} cm.",
            ],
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
                simple(
                    "Perimeter means the distance all the way round. A rectangle "
                    "has two long sides and two short sides."
                ),
                simple(f"Add all four sides: {a} + {b} + {a} + {b}."),
                both(
                    f"A quick way: one length and one width make {a} + {b} = "
                    f"{a + b}. Going all the way round is twice that: 2 × {a + b} "
                    f"= {2 * (a + b)} m.",
                    f"Perimeter = 2 × ({a} + {b}) = 2 × {a + b} = {2 * (a + b)} m.",
                ),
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
                simple(
                    f"A {POLYGONS[n]} has {n} sides. Regular means all the sides "
                    "are the same length."
                ),
                f"So the perimeter is {n} sides of {s} cm each: {n} × {s} = {n * s} cm.",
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
                [
                    simple(
                        f"The perimeter is all 4 sides added together, and the "
                        f"sides of a square are equal. So 4 sides make {4 * s} m."
                    ),
                    f"Share the perimeter into 4 equal parts: {4 * s} ÷ 4 = {s} m.",
                    f"Check: 4 × {s} = {4 * s}. ✓",
                ],
                shown=f"{s} m",
                title="Working back from the perimeter",
            )

        return Problem(
            f"A rectangle has perimeter {p} cm and length {length} cm. What is its "
            "width, in cm?",
            width,
            [
                both(
                    "Going round a rectangle, you walk one length and one width, "
                    "then the same again. So one length plus one width is half "
                    f"the perimeter: {p} ÷ 2 = {p // 2} cm.",
                    f"Length + width = half the perimeter: {p} ÷ 2 = {p // 2} cm.",
                ),
                f"Take away the length to leave the width: {p // 2} - {length} = {width} cm.",
                f"Check: 2 × ({length} + {width}) = {p}. ✓",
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
                both(
                    "Imagine the full rectangle with the corner still in. Cutting "
                    "out the corner pushes two edges inwards, like a step.",
                    "Cutting out the corner moves two edges inwards but does not change their total length.",
                ),
                simple(
                    "The step's two edges are exactly as long as the two edges "
                    "they replace. So the distance round does not change."
                ),
                (
                    "So the perimeter is the same as the full rectangle's: "
                    f"2 × ({big_l} + {big_w}) = 2 × {big_l + big_w} = {p} m."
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
            (
                "First find the distance all the way round (the perimeter): "
                f"2 × ({length} + {width}) = 2 × {length + width} = "
                f"{2 * (length + width)} m."
            ),
            (
                f"The gate needs no fence, so take it away: {2 * (length + width)}"
                f" - {gate} = {fence} m of fencing."
            ),
            (
                f"Each metre costs ₦{commas(rate)}, so multiply: {fence} × "
                f"₦{commas(rate)} = ₦{commas(cost)}."
            ),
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
            [
                simple(
                    "Area is the amount of flat space inside the shape. We measure "
                    "it in squares. 1 cm² is a square 1 cm long and 1 cm wide."
                ),
                both(
                    f"The rectangle holds {b} rows of {a} small squares. So "
                    f"multiply: area = length × width = {a} × {b} = {a * b} cm².",
                    f"Area = length × width = {a} × {b} = {a * b} cm².",
                ),
            ],
            shown=f"{a * b} cm²",
            title="Area of a rectangle",
        )

    if kind == 1:
        s = r(4, 25)
        return Problem(
            f"A square has an area of {s * s} m². How long is each side, in metres?",
            s,
            [
                both(
                    "The area of a square is side × side. So we need a number "
                    f"that, multiplied by itself, makes {s * s}.",
                    f"Side × side = {s * s}, so the side is the square root of {s * s}.",
                ),
                both(
                    f"Try numbers: {s} × {s} = {s * s}. That is the one. (This "
                    f"is called the square root of {s * s}.)",
                    f"{s} × {s} = {s * s}.",
                ),
                f"So each side is {s} m.",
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
            [
                (
                    "Area = length × width. We know the area and the length, so "
                    f"{a} × width = {a * b}."
                ),
                both(
                    "Dividing undoes multiplying. Width = area ÷ length = "
                    f"{a * b} ÷ {a} = {b} cm.",
                    f"Width = area ÷ length = {a * b} ÷ {a} = {b} cm.",
                ),
                f"Check: {a} × {b} = {a * b}. ✓",
            ],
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
                "Split the L-shape into its two rectangles. Find each area, then add.",
                f"First rectangle: {a} × {b} = {a * b} m².",
                f"Second rectangle: {c} × {d} = {c * d} m².",
                f"Add the two areas: {a * b} + {c * d} = {total} m².",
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
                f"Find the area of the wall: {a} × {b} = {a * b} m².",
                (
                    f"Each tin covers {cover} m². How many lots of {cover} are in "
                    f"{a * b}? {a * b} ÷ {cover} = {mixed(Fraction(a * b, cover))}."
                ),
                both(
                    "You cannot buy part of a tin, and fewer tins would leave some "
                    f"wall unpainted. So round up to {tins} tins.",
                    f"Round up (part of a tin is not enough): {tins} tins.",
                ),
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
            (
                "The floor is in metres but the tiles are in centimetres. Change "
                f"to the same unit: 1 m = 100 cm, so {a} m = {a * 100} cm and "
                f"{b} m = {b * 100} cm."
            ),
            (
                f"How many tiles fit along the length? {a * 100} ÷ {tile} = "
                f"{per_row}. Along the width? {b * 100} ÷ {tile} = {rows}."
            ),
            (
                f"So there are {rows} rows with {per_row} tiles in each row: "
                f"{per_row} × {rows} = {per_row * rows} tiles."
            ),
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
            [
                both(
                    "A triangle is half of a rectangle with the same base and "
                    "height. So area = 1/2 × base × height.",
                    "Area of a triangle = 1/2 × base × height.",
                ),
                f"Multiply base and height: {b} × {h} = {b * h}.",
                f"Take half: {b * h} ÷ 2 = {b * h // 2} cm².",
            ],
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
                both(
                    "Cut a triangle off one end of a parallelogram and move it to "
                    "the other end. You get a rectangle. So area = base × height.",
                    "Area of a parallelogram = base × perpendicular height.",
                ),
                both(
                    "The height must be perpendicular: measured straight up, at "
                    f"a right angle to the base. The slanting side ({slant} m) is "
                    "not the height, so we do not use it.",
                    f"Use the perpendicular height, not the slanting side ({slant} m).",
                ),
                f"Area = {b} × {h} = {b * h} m².",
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
                both(
                    "A trapezium has two parallel sides. Area = 1/2 × (add the "
                    "parallel sides) × height.",
                    "Area = 1/2 × (sum of parallel sides) × height.",
                ),
                f"Add the parallel sides: {a} + {c} = {a + c}.",
                f"Multiply by the height: {a + c} × {h} = {(a + c) * h}.",
                f"Take half: {(a + c) * h} ÷ 2 = {area} cm².",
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
                    "Area = 1/2 × base × height. Put in what we know: "
                    f"{area} = 1/2 × {b} × height."
                ),
                f"Half of {b} is {b // 2}, so {area} = {b // 2} × height.",
                f"Divide to undo the ×: height = {area} ÷ {b // 2} = {h} cm.",
                f"Check: 1/2 × {b} × {h} = {area}. ✓",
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
                both(
                    "In a right-angled triangle, the two shorter sides meet at the "
                    "right angle. So one can be the base and the other is the "
                    "perpendicular height.",
                    "The two shorter sides are the base and the perpendicular height.",
                ),
                f"Area = 1/2 × base × height = 1/2 × {b} × {2 * h}.",
                f"{b} × {2 * h} = {2 * b * h}, and half of that is {b * h} cm².",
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
            "Split the shape into a rectangle and a triangle. Find each area, then add.",
            f"Rectangle: length × width = {w} × {length} = {w * length} m².",
            (
                f"Triangle: 1/2 × base × height = 1/2 × {w} × {roof} = "
                f"{w * roof // 2} m²."
            ),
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
        "Shape names tell you the number of sides. Penta- means five (like the five-sided Pentagon building).",
    ),
    (
        "How many sides does a hexagon have?",
        "6",
        ["5", "7", "8"],
        "Shape names tell you the number of sides. Hexa- means six, like the cells of a honeycomb.",
    ),
    (
        "Which shape has four equal sides and four right angles?",
        "Square",
        ["Rhombus", "Rectangle", "Kite"],
        "Four equal sides could be a square or a rhombus. Only the square must also have four right angles.",
    ),
    (
        "A triangle has all three sides equal. What kind of triangle is it?",
        "Equilateral",
        ["Isosceles", "Scalene", "Right-angled"],
        "Equi- means equal and -lateral means sides. All three sides equal means equilateral.",
    ),
    (
        "A triangle has no two sides equal. What kind of triangle is it?",
        "Scalene",
        ["Isosceles", "Equilateral", "Right-angled"],
        "Equilateral has 3 equal sides, isosceles has 2. A triangle with no equal sides is scalene.",
    ),
    (
        "Which shape has two pairs of equal adjacent sides and one line of symmetry?",
        "Kite",
        ["Rhombus", "Trapezium", "Parallelogram"],
        "A kite (like the ones children fly) has two short equal sides next to each other and two long equal sides next to each other.",
    ),
    (
        "How many lines of symmetry does a square have?",
        "4",
        ["2", "1", "8"],
        "A line of symmetry folds a shape into two matching halves. A square folds exactly along both diagonals (corner to corner) and along both lines through the middles of opposite sides.",
    ),
    (
        "How many lines of symmetry does a rectangle (that is not a square) have?",
        "2",
        ["4", "1", "0"],
        "A line of symmetry folds a shape into two matching halves. A rectangle folds exactly only along the two lines through the middles of opposite sides. Folding corner to corner does not match.",
    ),
    (
        (
            "Which shape has opposite sides parallel and equal, but no right angles and "
            "unequal adjacent sides?"
        ),
        "Parallelogram",
        ["Rectangle", "Rhombus", "Kite"],
        "Opposite sides parallel and equal makes a parallelogram. With no right angles it is not a rectangle, and with unequal sides next to each other it is not a rhombus.",
    ),
    (
        "What is the name of a polygon with 8 sides?",
        "Octagon",
        ["Hexagon", "Heptagon", "Decagon"],
        "Octa- means eight, like an octopus with eight arms.",
    ),
    (
        "How many lines of symmetry does an equilateral triangle have?",
        "3",
        ["1", "0", "6"],
        "A line of symmetry folds a shape into two matching halves. An equilateral triangle folds exactly along a line from each corner to the middle of the opposite side.",
    ),
    (
        "What is the name of a polygon with 10 sides?",
        "Decagon",
        ["Nonagon", "Octagon", "Dodecagon"],
        "Deca- means ten. (A decade is ten years.)",
    ),
]


def plane_shape_properties(rng: random.Random, level: float) -> Problem:
    if rng.random() < 0.25:
        r = rng.randint(2, 20 + int(40 * level))

        if rng.random() < 0.5:
            return Problem(
                f"A circle has radius {r} cm. What is its diameter, in cm?",
                2 * r,
                [
                    both(
                        "The radius goes from the centre to the edge. The diameter "
                        "goes right across, through the centre. It is two radii "
                        "long.",
                        "The diameter is twice the radius.",
                    ),
                    f"So the diameter is 2 × {r} = {2 * r} cm.",
                ],
                shown=f"{2 * r} cm",
                title="Radius and diameter",
            )

        return Problem(
            f"A circle has diameter {2 * r} cm. What is its radius, in cm?",
            r,
            [
                both(
                    "The diameter goes right across the circle through the "
                    "centre. The radius goes only from the centre to the edge, "
                    "so it is half the diameter.",
                    "The radius is half the diameter.",
                ),
                f"So the radius is {2 * r} ÷ 2 = {r} cm.",
            ],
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
        [reason, f"So the answer is {answer}."],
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
                simple(
                    "Faces are the flat surfaces. Edges are the lines where two "
                    "faces meet. Vertices are the corners."
                ),
                both(
                    f"Think of a {'die (dice)' if solid == 'cube' else 'carton or brick'}. "
                    "It has 6 faces (top, bottom, front, back, left, right), 12 "
                    "edges (4 round the top, 4 round the bottom, 4 going up) and "
                    "8 vertices (4 at the top, 4 at the bottom).",
                    "It has 6 faces, 12 edges and 8 vertices.",
                ),
                f"So a {solid} has {counts[part]} {part}.",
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
            [
                both(
                    "Euler's rule links faces (F), vertices (V) and edges (E) for "
                    "solids with flat faces: F + V - E = 2.",
                    "Euler's rule: F + V - E = 2.",
                ),
                f"Put in what we know: {f} + V - {e} = 2.",
                f"{f} - {e} = {f - e}, so V + ({f - e}) = 2.",
                f"Add {e - f} to both sides: V = 2 + {e - f} = {v}.",
            ],
            title="Euler's rule",
        )

    a_name = ("an " if name[0] in "aeiou" else "a ") + name
    return Problem(
        f"How many {part} does {a_name} have?",
        counts[part],
        [
            simple(
                "Faces are flat surfaces, edges are where two faces meet, and "
                "vertices are corners."
            ),
            reason,
            f"So it has {counts[part]} {part}.",
        ],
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
            [
                simple(
                    "Volume is the amount of space inside a solid. We measure it "
                    "in cubes. 1 cm³ is a cube 1 cm on every side."
                ),
                both(
                    "All the sides of a cube are equal. Volume = side × side × "
                    f"side = {s} × {s} × {s}.",
                    f"Volume = side³ = {s} × {s} × {s}.",
                ),
                f"{s} × {s} = {s * s}, and {s * s} × {s} = {s**3} cm³.",
            ],
            shown=f"{s**3} cm³",
            title="Volume of a cube",
        )

    if kind == 1:
        a, b, c = r(2, 15), r(2, 12), r(2, 10)
        return Problem(
            f"A cuboid is {a} cm by {b} cm by {c} cm. What is its volume, in cm³?",
            a * b * c,
            [
                both(
                    f"Volume = length × width × height. Think of layers: the "
                    f"bottom layer holds {a} × {b} = {a * b} small cubes.",
                    f"Volume = length × width × height. Base: {a} × {b} = {a * b}.",
                ),
                both(
                    f"There are {c} layers, so multiply by the height: {a * b} × "
                    f"{c} = {a * b * c} cm³.",
                    f"{a * b} × {c} = {a * b * c} cm³.",
                ),
            ],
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
                (
                    "Volume = length × width × height. First multiply the two "
                    f"lengths we know: {a} × {b} = {a * b}. This is the area of "
                    "the base."
                ),
                f"So {a * b} × height = {a * b * c}.",
                (f"Divide to undo the ×: height = {a * b * c} ÷ {a * b} = {c} cm."),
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
                (
                    f"Find the volume: length × width × height = {a} × {b} × {c} = "
                    f"{commas(a * b * c)} cm³."
                ),
                both(
                    "1 litre is the same as 1,000 cm³ (a cube 10 cm on each side). "
                    "So divide by 1,000 to change cm³ to litres.",
                    "1 litre = 1,000 cm³, so divide by 1,000.",
                ),
                f"{commas(a * b * c)} ÷ 1,000 = {litres} litres.",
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
                    f"Find how many cubes fit along each edge of the box. Along "
                    f"the length: {a} ÷ {s} = {a // s}. Along the width: {b} ÷ "
                    f"{s} = {b // s}. Up the height: {c} ÷ {s} = {c // s}."
                ),
                (
                    f"One layer holds {a // s} × {b // s} = {(a // s) * (b // s)} "
                    f"cubes, and there are {c // s} layers."
                ),
                f"Number of cubes: {(a // s) * (b // s)} × {c // s} = {count}.",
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
        [
            simple(
                "The water is a cuboid shape: the pool's length and width, and "
                "the water's depth as the height."
            ),
            f"Volume = length × width × depth = {a} × {b} × {dstr(depth)}.",
            f"{a} × {b} = {a * b}, and {a * b} × {dstr(depth)} = {dstr(volume)} m³.",
        ],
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


def _angle_band(angle: int) -> str:
    if angle < 90:
        return "less than 90°"
    if angle < 180:
        return "between 90° and 180°"
    return "between 180° and 360°"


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
                simple(
                    "Compare the angle with a right angle (90°, a square corner) "
                    "and a straight line (180°)."
                ),
                both(
                    "Less than 90° is acute (sharp). Between 90° and 180° is "
                    "obtuse (blunt). Between 180° and 360° is reflex.",
                    "Acute is under 90°, obtuse is between 90° and 180°, and reflex is "
                    "between 180° and 360°.",
                ),
                f"{angle}° is {_angle_band(angle)}, so it is {kind.lower()}.",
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
            [
                simple("A full turn (all the way round) is 360°."),
                (
                    f"{frac(f)} of 360 means: divide 360 into {f.denominator} "
                    f"equal parts, then take {f.numerator}. 360 ÷ {f.denominator}"
                    f" = {360 // f.denominator}"
                    + (
                        f", and {360 // f.denominator} × {f.numerator} = "
                        f"{int(360 * f)}."
                        if f.numerator > 1
                        else "."
                    )
                ),
                f"So {frac(f)} of a full turn is {int(360 * f)}°.",
            ],
            shown=f"{int(360 * f)}°",
            title="Turns and degrees",
        )

    hour = rng.randint(1, 11)
    minute = 0 if level < 0.85 else 30
    angle = abs(30 * hour - Fraction(11, 2) * minute)
    angle = min(angle, 360 - angle)
    time = f"{hour} o'clock" if minute == 0 else f"half past {hour}"
    steps = [
        both(
            "A clock face is a full turn, 360°, split into 12 equal hour spaces. "
            "So each hour space is 360 ÷ 12 = 30°.",
            "Each hour space is 360 ÷ 12 = 30°.",
        )
    ]

    if minute:
        steps.append(
            "At half past, the minute hand points at 6. That is 6 × 30 = 180° from 12."
        )
        steps.append(
            f"The hour hand has gone half way from {hour} to {hour % 12 + 1}. "
            f"That is {hour} × 30 + 15 = {30 * hour + 15}° from 12."
        )
        steps.append(
            f"The gap between the hands is the difference: {dstr(angle)}°. "
            "(If the gap is more than 180°, go the shorter way round: 360° "
            "minus the gap.)"
        )
    else:
        steps.append(
            f"At {hour} o'clock the minute hand points at 12 and the hour hand "
            f"points at {hour}. They are {hour} hour spaces apart: {hour} × 30 = "
            f"{30 * hour}°."
        )

        if 30 * hour > 180:
            steps.append(
                f"{30 * hour}° is more than half way round, so go the other way: "
                f"360 - {30 * hour} = {dstr(angle)}°."
            )

    steps.append(f"So the smaller angle between the hands is {dstr(angle)}°.")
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
                both(
                    "A straight line is a half turn, which is 180°. So angles "
                    "that sit together on a straight line add up to 180°.",
                    "Angles on a straight line add up to 180°.",
                ),
                f"So {a} + x = 180.",
                f"Take {a} from both sides: x = 180 - {a} = {180 - a}.",
                f"Check: {a} + {180 - a} = 180. ✓",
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
                simple(
                    "Where two lines cross, an angle and the angle next to it "
                    "sit together on one straight line."
                ),
                (
                    "Angles on a straight line add up to 180°. So the angle next "
                    f"to it is 180 - {a} = {180 - a}°."
                ),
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
                both(
                    "Angles all the way round a point make a full turn, so they "
                    "add up to 360°.",
                    "Angles at a point add up to 360°.",
                ),
                (
                    "Add the angles you know: "
                    f"{' + '.join(map(str, angles))} = {sum(angles)}."
                ),
                f"The missing angle is what is left: y = 360 - {sum(angles)} = {rest}.",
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
                f"Angles on a straight line add up to 180°: ({a}x + {b}) + {other} = 180.",
                (
                    f"Collect the plain numbers: {a}x + {b + other} = 180. Take "
                    f"{b + other} from both sides: {a}x = {a * x}."
                ),
                f"Divide both sides by {a}: x = {x}.",
                (
                    f"Check: {a} × {x} + {b} = {a * x + b}, and {a * x + b} + "
                    f"{other} = 180. ✓"
                ),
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
            both(
                "When two straight lines cross, the angles opposite each other "
                "(vertically opposite angles) are equal.",
                "Vertically opposite angles are equal.",
            ),
            f"So the two expressions are equal: {a}x + {b} = {linear([(d, 'x'), (c, '')])}.",
            (
                f"Take {linear([(d, 'x')])} from both sides: "
                f"{linear([(a - d, 'x'), (b, '')])} = {c}. Take {b} from both "
                f"sides: {linear([(a - d, 'x')])} = {c - b}."
            ),
            (
                f"x = {x}"
                + (f", because {c - b} ÷ {a - d} = {x}." if a - d != 1 else ".")
            ),
            f"Check: {a} × {x} + {b} = {a * x + b} and {d} × {x} + {c} = {d * x + c}. ✓",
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
                both(
                    f"The letters name the corners in order going round: "
                    f"{', '.join(names)}. So the sides are {names[0]}{names[1]}, "
                    f"{names[1]}{names[2]}, {names[2]}{names[3]} and "
                    f"{names[3]}{names[0]}.",
                    f"The sides are {names[0]}{names[1]}, {names[1]}{names[2]}, {names[2]}{names[3]} and {names[3]}{names[0]}.",
                ),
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
                both(
                    "Perpendicular lines meet at a right angle, 90°. So the "
                    "whole angle AOB is 90°.",
                    "Perpendicular means angle AOB = 90°, and AOC + COB = 90°.",
                ),
                simple(
                    "OC splits that right angle into two parts: AOC and COB. "
                    "The two parts add up to 90°."
                ),
                f"So angle COB = 90 - {a} = {90 - a}°.",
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
        prompt,
        None,
        [
            simple(
                "Parallel lines never meet and stay the same distance apart. "
                "Perpendicular lines meet at a right angle (90°)."
            ),
            reason,
        ],
        truth=truth,
        title="Parallel and perpendicular",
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
            [
                simple(
                    "A transversal is a line that crosses the parallel lines. "
                    "Because the lines are parallel, it crosses each one at the "
                    "same slant."
                ),
                (
                    f"{pair.capitalize()} angles "
                    + (
                        "are in the same position at each crossing (an F shape)."
                        if pair == "corresponding"
                        else "are between the parallel lines, on opposite sides "
                        "of the transversal (a Z shape)."
                    )
                    + " They are equal."
                ),
                f"So the other angle is also {a}°.",
            ],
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
                both(
                    "Co-interior angles are between the parallel lines, on the "
                    "same side of the transversal (a C or U shape). They add up "
                    "to 180°.",
                    "Co-interior angles add up to 180°.",
                ),
                f"So the other angle is 180 - {a} = {180 - a}°.",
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
                both(
                    "Corresponding angles are in the same position at each "
                    "crossing, and they are equal. So the corresponding angle at "
                    f"the bottom line is {a}°.",
                    f"Corresponding angles are equal: {a}°.",
                ),
                both(
                    "Vertically opposite angles (across the crossing point) are "
                    f"also equal. So that angle is {a}° too.",
                    f"Vertically opposite angles are equal: {a}°.",
                ),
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
                (
                    f"{pair.capitalize()} angles between parallel lines are "
                    f"equal. So {inside} = {angle}."
                ),
                (
                    (f"Take {b} from both sides: {k}y = {angle - b}. " if b else "")
                    + f"Divide both sides by {k}: y = {y}."
                ),
                f"Check: {k} × {y}{f' + {b}' if b else ''} = {angle}. ✓",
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
            (f"Co-interior angles add up to 180°. So {k}y + {b} + {other} = 180."),
            (
                f"Collect the plain numbers: {k}y + {b + other} = 180. Take "
                f"{b + other} from both sides: {k}y = {k * y}."
            ),
            f"Divide both sides by {k}: y = {y}.",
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
                "The three angles inside any triangle always add up to 180°.",
                f"Add the two angles you know: {a} + {b} = {a + b}°.",
                f"The third angle is what is left: 180 - {a + b} = {180 - a - b}°.",
                f"Check: {a} + {b} + {180 - a - b} = 180. ✓",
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
                both(
                    "An isosceles triangle has two equal sides, and the two "
                    f"base angles are equal. So both base angles are {base}°.",
                    f"The base angles are equal: both {base}°.",
                ),
                f"Together they make 2 × {base} = {2 * base}°.",
                (
                    "The three angles add up to 180°, so the third angle is "
                    f"180 - {2 * base} = {180 - 2 * base}°."
                ),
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
                "The three angles of a triangle add up to 180°.",
                (
                    f"Take away the top angle: 180 - {top} = {180 - top}°. That "
                    "is what the two base angles share."
                ),
                both(
                    "In an isosceles triangle the two base angles are equal, so "
                    f"share equally: {180 - top} ÷ 2 = {base}°.",
                    f"The base angles are equal: {180 - top} ÷ 2 = {base}°.",
                ),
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
                simple(
                    "An exterior angle is outside the triangle. You make it by "
                    "extending one side past a corner."
                ),
                (
                    f"The third interior angle is 180 - {a} - {b} = "
                    f"{180 - a - b}°. The exterior angle sits next to it on a "
                    f"straight line, so it is 180 - {180 - a - b} = {a + b}°."
                ),
                (
                    "Shortcut: the exterior angle always equals the two "
                    f"opposite interior angles added: {a} + {b} = {a + b}°."
                ),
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
                (
                    "The three angles add up to 180°: "
                    f"{' + '.join(str(p) + 'x' if p > 1 else 'x' for p in parts)}"
                    " = 180."
                ),
                f"Collect like terms: {total}x = 180.",
                f"Divide both sides by {total}: x = 180 ÷ {total} = {unit}.",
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
            f"The three angles add up to 180°: {a} + (2x + 10) + {b} = 180.",
            (
                f"Collect the plain numbers: {a} + 10 + {b} = {a + 10 + b}. So "
                f"2x + {a + 10 + b} = 180."
            ),
            (f"Take {a + 10 + b} from both sides: 2x = {2 * x}. Divide by 2: x = {x}."),
            (
                f"Check: 2 × {x} + 10 = {2 * x + 10}, and {a} + {2 * x + 10} + "
                f"{b} = 180. ✓"
            ),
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
                simple(
                    "A tally counts things with short strokes. We draw four strokes, "
                    "then the fifth stroke goes across them. That makes a bundle of 5."
                ),
                (
                    f"Count the bundles: there are {bundles}. "
                    f"Each bundle is 5, so {bundles} × 5 = {5 * bundles}."
                ),
                (
                    f"Add the single strokes: {5 * bundles} + {singles} = "
                    f"{5 * bundles + singles}."
                ),
                f"Check: counting in fives and then ones gives {5 * bundles + singles}.",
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
                simple(
                    "The frequency is how many times something happens. Here it is "
                    "the number of pupils for each shoe size."
                ),
                "Every pupil asked is in exactly one row, so add all the frequencies.",
                f"{' + '.join(map(str, counts))} = {sum(counts)}.",
                f"So {sum(counts)} pupils were asked.",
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
                simple(
                    "A pictogram uses small pictures (symbols) to show numbers. "
                    "The key tells you what one symbol stands for."
                ),
                (
                    f"One whole symbol = {key} bags, so {symbols} symbols = "
                    f"{symbols} × {key} = {symbols * key} bags."
                ),
            ]
            + (
                [
                    f"Half a symbol is half of {key}, which is {key // 2} "
                    + ("bag." if key == 2 else "bags."),
                    f"Add them: {symbols * key} + {key // 2} = {value} bags.",
                ]
                if half
                else [f"So the row shows {value} bags."]
            ),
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
            [
                simple(
                    "In a bar chart, the height of each bar tells you how many pupils "
                    "chose that thing."
                ),
                (
                    f"{fruits[i].capitalize()}: {counts[i]} pupils. "
                    f"{fruits[j].capitalize()}: {counts[j]} pupils."
                ),
                simple('"How many more" means take away the smaller from the bigger.'),
                f"{counts[i]} - {counts[j]} = {counts[i] - counts[j]}.",
                f"Check: {counts[j]} + {counts[i] - counts[j]} = {counts[i]}.",
            ],
            title="Reading a bar chart",
        )

    top = fruits[counts.index(max(counts))]
    share = Fraction(max(counts), sum(counts))
    return Problem(
        f"A bar chart of favourite fruits has bars of height {chart}. What "
        f"fraction of the pupils chose {top}? Give a fraction in lowest terms.",
        frac(share),
        [
            both(
                "First find how many pupils there are in all. Add the heights of "
                "all the bars.",
                "Add all the bars for the total.",
            ),
            f"Total pupils: {' + '.join(map(str, counts))} = {sum(counts)}.",
            f"{top.capitalize()} has the tallest bar: {max(counts)} pupils.",
            (
                f"So the fraction is {max(counts)} out of {sum(counts)}, "
                f"written {max(counts)}/{sum(counts)}."
            ),
            (
                f"Write it in lowest terms: {max(counts)}/{sum(counts)} = {frac(share)}."
                if frac(share) != f"{max(counts)}/{sum(counts)}"
                else f"{max(counts)}/{sum(counts)} is already in lowest terms."
            ),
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
                simple("The mode is the value that appears most often."),
                simple("Count how many times each value appears."),
                (
                    f"{modes[0]} appears {top} times. Every other value appears "
                    "fewer times."
                ),
                f"So the mode is {modes[0]}.",
            ],
            title="Finding the mode",
        )

    count = r(5, 9) if level < 0.6 else r(3, 5) * 2
    values = [r(1, 30 + int(40 * level)) for _ in range(count)]
    ordered = sorted(values)
    middle = count // 2

    if count % 2:
        median = Fraction(ordered[middle])
        how = (
            f"There are {count} values. That is an odd number, so there is one "
            f"middle value: value number {middle + 1}, with {middle} values on "
            f"each side. It is {ordered[middle]}."
        )
    else:
        median = Fraction(ordered[middle - 1] + ordered[middle], 2)
        how = (
            f"There are {count} values. That is an even number, so there are two "
            f"middle values: value number {middle} ({ordered[middle - 1]}) and "
            f"value number {middle + 1} ({ordered[middle]}). The median is halfway "
            f"between them: ({ordered[middle - 1]} + {ordered[middle]}) ÷ 2 = "
            f"{dstr(median)}."
        )

    return Problem(
        f"What is the median of {_list_text(values)}?",
        dstr(median),
        [
            simple(
                "The median is the middle value when the values are put in order "
                "from smallest to biggest."
            ),
            f"Put the values in order: {_list_text(ordered)}.",
            how,
        ],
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
                both(
                    "The mean shares the total out equally. Add all the values, then "
                    "divide by how many values there are.",
                    "Mean = total ÷ number of values.",
                ),
                f"Add them: {' + '.join(map(str, values))} = {sum(values)}.",
                f"Count them: there are {count} values.",
                f"Divide: {sum(values)} ÷ {count} = {m}.",
                f"Check: {m} × {count} = {sum(values)}, the total.",
            ],
            title="Finding the mean",
        )

    if kind == 2:
        count, m = r(4, 12), r(8, 40)
        return Problem(
            f"The mean age of {count} children is {m} years. What is the total of "
            "their ages, in years?",
            count * m,
            [
                simple(
                    "The mean is the total shared equally. So if each child had the "
                    f"mean age, {m} years, the total would be the same."
                ),
                "So total = mean × number of children.",
                f"{m} × {count} = {count * m} years.",
                f"Check: {count * m} ÷ {count} = {m}, the mean.",
            ],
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
                "Total = mean × how many numbers there are.",
                f"So all {count} numbers must add up to {count} × {m} = {count * m}.",
                (
                    f"Add the {count - 1} numbers we know: "
                    f"{' + '.join(map(str, known))} = {sum(known)}."
                ),
                "The last number is whatever is left over to reach the total.",
                f"{count * m} - {sum(known)} = {missing}.",
                (
                    f"Check: {sum(known)} + {missing} = {count * m}, and "
                    f"{count * m} ÷ {count} = {m}."
                ),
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
            both(
                "Add all the values, then divide by how many there are. Line up the "
                "decimal points when you add.",
                "Mean = total ÷ number of values.",
            ),
            f"Add them: {' + '.join(dstr(v) for v in values)} = {dstr(sum(values))}.",
            f"There are {count} values, so divide by {count}.",
            f"{dstr(sum(values))} ÷ {count} = {dstr(m)}.",
            f"Check: {dstr(m)} × {count} = {dstr(m * count)}, the total.",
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
                both(
                    "Probability = number of ways we want ÷ number of ways in all.",
                    "P = ways we want ÷ ways in all.",
                ),
                (
                    "A die can land on 1, 2, 3, 4, 5 or 6. That is 6 ways in all, and "
                    "each is equally likely because the die is fair."
                ),
                (
                    f"The ways we want are {', '.join(map(str, target))}. "
                    f"That is {len(target)} way{'s' if len(target) > 1 else ''}."
                ),
                f"P = {len(target)}/6"
                + (f" = {frac(p)} in lowest terms." if len(target) > 1 else "."),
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
                both(
                    "Probability = number of ways we want ÷ number of ways in all.",
                    "P = ways we want ÷ ways in all.",
                ),
                (
                    f"Every bead is one way. Total beads: "
                    f"{' + '.join(map(str, counts))} = {sum(counts)}."
                ),
                f"The ways we want are the {colours[pick]} beads: {counts[pick]}.",
                f"P = {counts[pick]}/{sum(counts)}"
                + (
                    f" = {frac(p)} in lowest terms."
                    if frac(p) != f"{counts[pick]}/{sum(counts)}"
                    else ", already in lowest terms."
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
                simple(
                    "Something certain has probability 1. It is certain that tomorrow "
                    "it either rains or does not rain."
                ),
                both(
                    "So P(rain) + P(no rain) = 1, which means P(no rain) = 1 - P(rain).",
                    "P(no rain) = 1 - P(rain).",
                ),
                (
                    f"Write 1 as 20/20 so both have the same bottom number: "
                    f"20/20 - {p.numerator * (20 // p.denominator)}/20 = "
                    f"{20 - p.numerator * (20 // p.denominator)}/20."
                ),
                f"In lowest terms that is {frac(1 - p)}.",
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
            both(
                "Probability = number of ways we want ÷ number of ways in all.",
                "P = ways we want ÷ ways in all.",
            ),
            (
                f"There are {top} cards and each is equally likely, so there are "
                f"{top} ways in all."
            ),
            (
                f"List the cards that show {kind_of}: {', '.join(map(str, good))}. "
                f"That is {len(good)} cards."
            ),
            f"P = {len(good)}/{top}"
            + (
                f" = {frac(p)} in lowest terms."
                if frac(p) != f"{len(good)}/{top}"
                else ", already in lowest terms."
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
                both(
                    "A pie chart is a circle cut into slices called sectors. The whole "
                    f"circle is 360° and it stands for all {total} pupils.",
                    f"The whole circle, 360°, stands for all {total} pupils.",
                ),
                (
                    f"Share the 360° between the pupils: 360 ÷ {total} = "
                    f"{dstr(Fraction(360, total))}° for each pupil."
                ),
                (
                    f"Rice has {part} pupils: {part} × {dstr(Fraction(360, total))} = "
                    f"{angle}°."
                ),
                f"Check: {part}/{total} of 360 is {angle}.",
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
                (
                    "The whole circle is 360°, so the sector is "
                    f"{angle} out of 360, written {angle}/360."
                ),
                (
                    f"Simplify: divide the top and bottom by "
                    f"{math.gcd(angle, 360)}. {angle}/360 = "
                    f"{frac(Fraction(angle, 360))}."
                ),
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
                f"The whole circle (360°) stands for all {total} students.",
                (
                    f"The bus sector is {angle}° out of 360°: {angle}/360 = "
                    f"{frac(Fraction(angle, 360))} of the circle."
                ),
                both(
                    f"So the bus is {frac(Fraction(angle, 360))} of the {total} students. "
                    "To find it, divide by the bottom number, then multiply by the "
                    "top number.",
                    f"Find {frac(Fraction(angle, 360))} of {total}.",
                ),
                (
                    f"{total} ÷ {Fraction(angle, 360).denominator} = "
                    f"{total // Fraction(angle, 360).denominator}, then × "
                    f"{Fraction(angle, 360).numerator} = {part} students."
                ),
                f"Check: {part} × 360 ÷ {total} = {angle}°.",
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
                (
                    "All the sectors together make the whole circle, so their angles "
                    "add up to 360°."
                ),
                (
                    f"Add the three we know: {angles[0]} + {angles[1]} + {angles[2]} "
                    f"= {sum(angles)}°."
                ),
                f"The fourth is what is left: 360 - {sum(angles)} = {rest}°.",
                f"Check: {sum(angles)} + {rest} = 360.",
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
            f"The whole circle (360°) stands for the whole ₦{commas(budget)}.",
            (
                f"Food is {angle}° out of 360°: {angle}/360 = "
                f"{frac(Fraction(angle, 360))} of the budget."
            ),
            simple(
                f"To find {frac(Fraction(angle, 360))} of an amount, divide by the "
                "bottom number, then multiply by the top number."
            ),
            (
                f"₦{commas(budget)} ÷ {Fraction(angle, 360).denominator} = "
                f"₦{commas(budget // Fraction(angle, 360).denominator)}, then × "
                f"{Fraction(angle, 360).numerator} = ₦{commas(amount)}."
            ),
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
