"""Generated examples and questions: JSS2 geometry, mensuration and data."""

from __future__ import annotations

import random
from fractions import Fraction

from ..qlib import Problem, both, build, commas, dstr, frac, simple

PI_7 = Fraction(22, 7)
PI_D = Fraction(314, 100)


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


# --------------------------------------------------------- quadrilaterals

QUAD_FACTS = [
    (
        (
            "Which shape always has diagonals that are equal in length and cut each "
            "other in half, but not always at right angles?"
        ),
        "Rectangle",
        ["Rhombus", "Kite", "Trapezium"],
    ),
    (
        (
            "Which shape has diagonals that cross at right angles and bisect each other, "
            "but are not always equal?"
        ),
        "Rhombus",
        ["Rectangle", "Trapezium", "Kite"],
    ),
    (
        "Which quadrilateral has exactly one pair of parallel sides?",
        "Trapezium",
        ["Parallelogram", "Rhombus", "Kite"],
    ),
    (
        "In which quadrilateral is only one diagonal a line of symmetry?",
        "Kite",
        ["Square", "Rectangle", "Parallelogram"],
    ),
    (
        "Which quadrilateral has all sides equal and all angles 90°?",
        "Square",
        ["Rhombus", "Rectangle", "Kite"],
    ),
    (
        "What is the sum of the interior angles of any quadrilateral?",
        "360°",
        ["180°", "540°", "720°"],
    ),
]


def quadrilateral_properties(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        a = r(40, 140)

        while a == 90:
            a = r(40, 140)

        neighbour = rng.random() < 0.6
        return Problem(
            f"One angle of a parallelogram is {a}°. What is the size of "
            f"{'a neighbouring' if neighbour else 'the opposite'} angle, in degrees?",
            180 - a if neighbour else a,
            [
                (
                    "In a parallelogram, neighbouring angles add to 180° and opposite "
                    "angles are equal."
                ),
                both(
                    f"We want the neighbouring angle, so take {a}° from 180°: 180 - "
                    f"{a} = {180 - a}°."
                    if neighbour
                    else f"We want the opposite angle, so it is the same: {a}°.",
                    f"So the answer is {180 - a if neighbour else a}°.",
                ),
            ],
            shown=f"{180 - a if neighbour else a}°",
            title="Angles in a parallelogram",
        )

    if kind == 1:
        prompt, answer, wrong = rng.choice(QUAD_FACTS)
        return Problem(
            prompt,
            answer,
            [
                "Recall the properties of the special quadrilaterals.",
                simple(
                    "Think about the sides (equal? parallel?), the angles, and the "
                    "diagonals (equal? crossing at right angles? cut in half?). Check "
                    "each choice against the question."
                ),
            ],
            distractors=wrong,
            title="Properties of quadrilaterals",
        )

    if kind == 2:
        angles = [r(60, 130) for _ in range(3)]

        while not 30 <= 360 - sum(angles) <= 170:
            angles = [r(60, 130) for _ in range(3)]

        return Problem(
            f"Three angles of a quadrilateral are {angles[0]}°, {angles[1]}° and "
            f"{angles[2]}°. What is the fourth angle, in degrees?",
            360 - sum(angles),
            [
                "The angles of a quadrilateral add up to 360°.",
                simple(
                    f"Add the three angles we know: {angles[0]} + {angles[1]} + "
                    f"{angles[2]} = {sum(angles)}."
                ),
                both(
                    f"The fourth angle is what is left of 360°: 360 - {sum(angles)} = "
                    f"{360 - sum(angles)}°.",
                    f"360 - {sum(angles)} = {360 - sum(angles)}°.",
                ),
            ],
            shown=f"{360 - sum(angles)}°",
            title="The fourth angle",
        )

    if kind == 3:
        a = r(20, 80) * 2

        while a == 90:
            a = r(20, 80) * 2

        return Problem(
            f"One angle of a rhombus is {a}°. A diagonal cuts this angle in half. "
            "What is each half, in degrees?",
            a // 2,
            [
                both(
                    "The diagonals of a rhombus bisect its angles. Bisect means cut "
                    "into two equal halves.",
                    "The diagonals of a rhombus bisect its angles.",
                ),
                f"{a} ÷ 2 = {a // 2}°.",
            ],
            shown=f"{a // 2}°",
            title="Diagonals of a rhombus",
        )

    parts = rng.choice(
        [(1, 2, 3, 4), (2, 3, 3, 4), (1, 1, 2, 2), (3, 4, 5, 6), (2, 2, 3, 5)]
    )
    total = sum(parts)
    x = Fraction(360, total)

    if x.denominator != 1:
        parts, total, x = (1, 2, 3, 4), 10, Fraction(36)

    labels = [f"{p}x°" if p > 1 else "x°" for p in parts]
    return Problem(
        f"The angles of a quadrilateral are {', '.join(labels[:3])} and {labels[3]}. "
        "What is x?",
        int(x),
        [
            both(
                "The four angles of a quadrilateral add up to 360°, so "
                f"{' + '.join(lab[:-1] for lab in labels)} = 360. Collect the x terms: "
                f"{total}x = 360.",
                f"{' + '.join(lab[:-1] for lab in labels)} = 360, so {total}x = 360.",
            ),
            both(
                f"Divide both sides by {total}: x = 360 ÷ {total} = {int(x)}.",
                f"x = {int(x)}.",
            ),
            simple(
                "Check: the angles are "
                + ", ".join(f"{p * int(x)}°" for p in parts)
                + ", which add up to 360°. ✓"
            ),
        ],
        title="Angles with a letter",
    )


# ---------------------------------------------------------- scale drawing


def scale_drawing(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        k, d = r(2, 20), r(2, 15)
        return Problem(
            f"A scale says 1 cm represents {k} m. A path is {d} cm long on the "
            "drawing. How long is the real path, in metres?",
            k * d,
            [
                simple("Drawing to real life: the real thing is bigger, so multiply."),
                f"Each cm stands for {k} m, so {d} cm stands for {d} × {k} = {k * d} m.",
            ],
            shown=f"{k * d} m",
            title="Using a scale",
        )

    if kind == 1:
        k = rng.choice([2, 4, 5, 10, 20, 25, 50])
        unit = rng.choice(["m", "km"])
        n = k * (100 if unit == "m" else 100_000)
        return Problem(
            f"Write the scale '1 cm represents {k} {unit}' as a ratio.",
            f"1 : {commas(n)}",
            [
                simple(
                    "A ratio scale has no units, so both sides must be in the same "
                    "unit. Change everything to cm."
                ),
                both(
                    f"{'1 m = 100 cm' if unit == 'm' else '1 km = 1,000 m = 100,000 cm'}"
                    f", so {k} {unit} = {k} × "
                    f"{'100' if unit == 'm' else '100,000'} = {commas(n)} cm.",
                    f"{k} {unit} = {commas(n)} cm.",
                ),
                f"So the ratio is 1 : {commas(n)}.",
            ],
            distractors=[f"1 : {k}", f"1 : {commas(n // 10)}", f"1 : {commas(n * 10)}"],
            title="A scale as a ratio",
        )

    if kind == 2:
        n = rng.choice([10_000, 20_000, 25_000, 50_000, 100_000])
        d = r(2, 20)
        km = Fraction(d * n, 100_000)
        return Problem(
            f"On a map of scale 1 : {commas(n)}, a road is {d} cm long. What is its "
            "real length, in km?",
            dstr(km),
            [
                both(
                    f"1 : {commas(n)} means 1 cm on the map is {commas(n)} cm in real "
                    f"life. Real length = {d} × {commas(n)} = {commas(d * n)} cm.",
                    f"Real length = {d} × {commas(n)} = {commas(d * n)} cm.",
                ),
                both(
                    f"Change cm to km. 1 km = 100,000 cm, so divide by 100,000: "
                    f"{commas(d * n)} ÷ 100,000 = {dstr(km)} km.",
                    f"{commas(d * n)} cm ÷ 100,000 = {dstr(km)} km.",
                ),
            ],
            shown=f"{dstr(km)} km",
            title="Map distances",
        )

    if kind == 3:
        n = rng.choice([100, 200, 250, 500, 1000])
        real = r(10, 200)

        while (Fraction(real * 100, n) * 10).denominator != 1:
            real = r(10, 200)

        drawn = Fraction(real * 100, n)

        return Problem(
            f"A field {real} m long is drawn with a scale of 1 : {commas(n)}. How long "
            "is it on the drawing, in cm?",
            dstr(drawn),
            [
                both(
                    f"Use the same unit as the drawing: 1 m = 100 cm, so {real} m = "
                    f"{commas(real * 100)} cm.",
                    f"{real} m = {commas(real * 100)} cm.",
                ),
                both(
                    f"Real life to drawing: the drawing is smaller, so divide by "
                    f"{commas(n)}. Drawing length = {commas(real * 100)} ÷ {commas(n)} = "
                    f"{dstr(drawn)} cm.",
                    f"Drawing length = {commas(real * 100)} ÷ {commas(n)} = {dstr(drawn)} cm.",
                ),
            ],
            shown=f"{dstr(drawn)} cm",
            title="From real size to drawing",
        )

    n = rng.choice([100, 200, 50])
    a, b = r(2, 8), r(2, 6)
    real_a, real_b = Fraction(a * n, 100), Fraction(b * n, 100)
    area = real_a * real_b
    return Problem(
        f"On a plan of scale 1 : {n}, a room is {a} cm by {b} cm. What is the real "
        "floor area of the room, in m²?",
        dstr(area),
        [
            simple(
                "Change each length to real size first, then find the area. (Do not "
                "use the scale on the area itself.)"
            ),
            (
                f"Real lengths: {a} × {n} = {a * n} cm = {dstr(real_a)} m, and {b} × {n} "
                f"= {b * n} cm = {dstr(real_b)} m."
            ),
            both(
                f"Area of a rectangle = length × width = {dstr(real_a)} × "
                f"{dstr(real_b)} = {dstr(area)} m².",
                f"Area = {dstr(real_a)} × {dstr(real_b)} = {dstr(area)} m².",
            ),
        ],
        shown=f"{dstr(area)} m²",
        title="Real area from a plan",
    )


# ---------------------------------------------------------------- circles


def circle_measure(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(5, int(level * 6))

    if kind == 0:
        radius = 7 * r(1, 6)
        c = 2 * PI_7 * radius
        return Problem(
            f"Find the circumference of a circle of radius {radius} cm. Take π = 22/7. "
            "Give the number of cm.",
            int(c),
            [
                simple(
                    "The circumference is the distance round the circle. Use "
                    "C = 2πr, where r is the radius."
                ),
                both(
                    f"C = 2 × 22/7 × {radius}. Divide {radius} by 7 first: "
                    f"{radius} ÷ 7 = {radius // 7}. Then 2 × 22 × {radius // 7} = "
                    f"{int(c)} cm.",
                    f"C = 2πr = 2 × 22/7 × {radius} = {int(c)} cm.",
                ),
            ],
            shown=f"{int(c)} cm",
            title="Circumference",
        )

    if kind == 1:
        radius = 7 * r(1, 5)
        a = PI_7 * radius * radius
        return Problem(
            f"Find the area of a circle of radius {radius} cm. Take π = 22/7. Give the "
            "number of cm².",
            int(a),
            [
                simple("The area is the space inside the circle. Use A = πr²."),
                both(
                    f"A = 22/7 × {radius} × {radius}. Divide one {radius} by 7: "
                    f"{radius // 7}. Then 22 × {radius // 7} × {radius} = "
                    f"{commas(int(a))} cm².",
                    f"A = πr² = 22/7 × {radius} × {radius} = {commas(int(a))} cm².",
                ),
            ],
            shown=f"{commas(int(a))} cm²",
            title="Area of a circle",
        )

    if kind == 2:
        d = 2 * r(1, 15)
        a = PI_D * (d // 2) ** 2
        return Problem(
            f"Find the area of a circle of diameter {d} m. Take π = 3.14. Give the "
            "number of m².",
            dstr(a),
            [
                both(
                    f"The area formula A = πr² needs the radius. The radius is half "
                    f"the diameter: {d} ÷ 2 = {d // 2} m.",
                    f"The radius is half the diameter: {d // 2} m.",
                ),
                both(
                    f"A = 3.14 × {d // 2} × {d // 2} = 3.14 × {(d // 2) ** 2} = "
                    f"{dstr(a)} m².",
                    f"A = 3.14 × {d // 2}² = {dstr(a)} m².",
                ),
            ],
            shown=f"{dstr(a)} m²",
            title="Area from the diameter",
        )

    if kind == 3:
        radius = 7 * r(1, 10)
        c = 2 * PI_7 * radius
        return Problem(
            f"A wheel has circumference {int(c)} cm. What is its radius, in cm? Take "
            "π = 22/7.",
            radius,
            [
                both(
                    "C = 2πr. To find r, undo the multiplying: divide C by 2π. So "
                    "r = C ÷ (2π).",
                    "C = 2πr, so r = C ÷ (2π).",
                ),
                both(
                    f"2π = 2 × 22/7 = 44/7. Dividing by 44/7 is the same as "
                    f"multiplying by 7/44: r = {int(c)} × 7/44 = {radius} cm.",
                    f"r = {int(c)} ÷ (2 × 22/7) = {int(c)} × 7/44 = {radius} cm.",
                ),
                simple(f"Check: 2 × 22/7 × {radius} = {int(c)}. ✓"),
            ],
            shown=f"{radius} cm",
            title="Radius from circumference",
        )

    if kind == 4:
        radius = 7 * r(1, 4)
        perim = PI_7 * radius + 2 * radius
        return Problem(
            f"A semicircle has radius {radius} cm. What is its perimeter (curved edge "
            "plus diameter), in cm? Take π = 22/7.",
            int(perim),
            [
                simple(
                    "A semicircle is half a circle. Its edge has two parts: the "
                    "curved part and the straight diameter."
                ),
                f"Curved edge = half of 2πr = 22/7 × {radius} = {int(PI_7 * radius)} cm.",
                both(
                    f"The diameter is 2 × {radius} = {2 * radius} cm. Add it: "
                    f"{int(PI_7 * radius)} + {2 * radius} = {int(perim)} cm.",
                    f"Add the diameter, {2 * radius} cm: {int(perim)} cm.",
                ),
            ],
            shown=f"{int(perim)} cm",
            title="Perimeter of a semicircle",
        )

    radius = 7 * r(3, 5)
    turns = r(10, 100)
    distance = 2 * PI_7 * radius * turns
    return Problem(
        f"A bicycle wheel of radius {radius} cm turns {turns} times. How far does the "
        "bicycle move, in metres? Take π = 22/7.",
        dstr(distance / 100),
        [
            both(
                f"In one turn the wheel rolls its own circumference along the "
                f"ground. One turn = 2 × 22/7 × {radius} = {int(2 * PI_7 * radius)} cm.",
                f"One turn = circumference = 2 × 22/7 × {radius} = {int(2 * PI_7 * radius)} cm.",
            ),
            both(
                f"{turns} turns = {turns} × {int(2 * PI_7 * radius)} = "
                f"{commas(int(distance))} cm. Divide by 100 to change cm to m: "
                f"{dstr(distance / 100)} m.",
                f"{turns} turns = {commas(int(distance))} cm = {dstr(distance / 100)} m.",
            ),
        ],
        shown=f"{dstr(distance / 100)} m",
        title="Distance travelled by a wheel",
    )


def cylinder(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    radius = 7 * r(1, 3)
    h = r(2, 20)

    if kind == 0:
        v = PI_7 * radius * radius * h
        return Problem(
            f"Find the volume of a cylinder with radius {radius} cm and height {h} cm. "
            "Take π = 22/7. Give the number of cm³.",
            int(v),
            [
                simple(
                    "Volume of a cylinder = area of the circle at the bottom × height: "
                    "V = πr²h."
                ),
                both(
                    f"Area of the bottom: 22/7 × {radius} × {radius} = "
                    f"{commas(int(PI_7 * radius * radius))} cm². Times the height: "
                    f"{commas(int(PI_7 * radius * radius))} × {h} = {commas(int(v))} cm³.",
                    f"V = πr²h = 22/7 × {radius}² × {h} = {commas(int(v))} cm³.",
                ),
            ],
            shown=f"{commas(int(v))} cm³",
            title="Volume of a cylinder",
        )

    if kind == 1:
        csa = 2 * PI_7 * radius * h
        return Problem(
            f"Find the curved surface area of a cylinder with radius {radius} cm and "
            f"height {h} cm. Take π = 22/7. Give the number of cm².",
            int(csa),
            [
                simple(
                    "The curved side unrolls into a rectangle. Its length is the "
                    "circumference 2πr and its width is the height h. So the curved "
                    "area = 2πrh."
                ),
                both(
                    f"Circumference: 2 × 22/7 × {radius} = {int(2 * PI_7 * radius)} cm. "
                    f"Times the height: {int(2 * PI_7 * radius)} × {h} = "
                    f"{commas(int(csa))} cm².",
                    f"Curved area = 2πrh = 2 × 22/7 × {radius} × {h} = {commas(int(csa))} cm².",
                ),
            ],
            shown=f"{commas(int(csa))} cm²",
            title="Curved surface area",
        )

    if kind == 2:
        total = 2 * PI_7 * radius * h + 2 * PI_7 * radius * radius
        return Problem(
            f"Find the total surface area of a closed cylinder with radius {radius} cm "
            f"and height {h} cm. Take π = 22/7. Give the number of cm².",
            int(total),
            [
                simple(
                    "A closed cylinder has three parts to cover: the curved side and "
                    "two circle ends."
                ),
                both(
                    f"Curved surface: 2πrh = 2 × 22/7 × {radius} × {h} = "
                    f"{commas(int(2 * PI_7 * radius * h))} cm².",
                    f"Curved surface: 2πrh = {commas(int(2 * PI_7 * radius * h))} cm².",
                ),
                both(
                    f"One end: πr² = 22/7 × {radius} × {radius} = "
                    f"{commas(int(PI_7 * radius * radius))} cm². Two ends: "
                    f"{commas(int(2 * PI_7 * radius * radius))} cm².",
                    f"Two circular ends: 2πr² = {commas(int(2 * PI_7 * radius * radius))} cm².",
                ),
                both(
                    f"Total = {commas(int(2 * PI_7 * radius * h))} + "
                    f"{commas(int(2 * PI_7 * radius * radius))} = {commas(int(total))} cm².",
                    f"Total = {commas(int(total))} cm².",
                ),
            ],
            shown=f"{commas(int(total))} cm²",
            title="Total surface area",
        )

    if kind == 3:
        v = PI_7 * radius * radius * h
        return Problem(
            f"A cylinder has volume {commas(int(v))} cm³ and radius {radius} cm. What "
            "is its height, in cm? Take π = 22/7.",
            h,
            [
                simple("Volume = base area × height. So height = volume ÷ base area."),
                f"Base area = πr² = 22/7 × {radius}² = {commas(int(PI_7 * radius * radius))} cm².",
                (
                    f"Height = volume ÷ base area = {commas(int(v))} ÷ "
                    f"{commas(int(PI_7 * radius * radius))} = {h} cm."
                ),
                simple(
                    f"Check: {commas(int(PI_7 * radius * radius))} × {h} = {commas(int(v))}. ✓"
                ),
            ],
            shown=f"{h} cm",
            title="Height from volume",
        )

    radius = 7 * r(1, 4) * 10
    h = r(5, 15) * 10
    v = PI_7 * radius * radius * h
    litres = v / 1000
    return Problem(
        f"A cylindrical water tank has radius {radius} cm and height {h} cm. How many "
        "litres does it hold when full? Take π = 22/7.",
        dstr(litres),
        [
            both(
                f"Volume V = πr²h = 22/7 × {radius} × {radius} × {h} = "
                f"{commas(int(v))} cm³.",
                f"V = 22/7 × {radius}² × {h} = {commas(int(v))} cm³.",
            ),
            both(
                f"1 litre = 1,000 cm³, so divide by 1,000: {commas(int(v))} ÷ 1,000 = "
                f"{commas(int(litres))} litres.",
                f"1 litre = 1,000 cm³, so it holds {commas(int(litres))} litres.",
            ),
        ],
        shown=f"{commas(int(litres))} litres",
        title="Capacity of a tank",
    )


def cone_volume(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        v = r(2, 40) * 300
        return Problem(
            f"A cylinder holds {commas(v)} cm³. A cone with the same radius and height "
            "holds how many cm³?",
            v // 3,
            [
                "A cone holds one third of a cylinder with the same base and height.",
                both(
                    f"One third means divide by 3: {commas(v)} ÷ 3 = {commas(v // 3)} cm³.",
                    f"{commas(v)} ÷ 3 = {commas(v // 3)} cm³.",
                ),
            ],
            shown=f"{commas(v // 3)} cm³",
            title="A cone and a cylinder",
        )

    if kind in (1, 2):
        radius, h = 7 * r(1, 3), 3 * r(1, 8)
        v = PI_7 * radius * radius * h / 3
        return Problem(
            f"Find the volume of a cone with radius {radius} cm and height {h} cm. Take "
            "π = 22/7. Give the number of cm³.",
            int(v),
            [
                simple(
                    "A cone holds one third of the cylinder with the same base and "
                    "height: V = 1/3 × πr²h."
                ),
                both(
                    f"Base area: 22/7 × {radius} × {radius} = "
                    f"{commas(int(PI_7 * radius * radius))}. Times the height: "
                    f"{commas(int(PI_7 * radius * radius))} × {h} = "
                    f"{commas(int(PI_7 * radius * radius * h))}. One third: "
                    f"{commas(int(PI_7 * radius * radius * h))} ÷ 3 = "
                    f"{commas(int(v))} cm³.",
                    f"V = 1/3 πr²h = 1/3 × 22/7 × {radius}² × {h} = {commas(int(v))} cm³.",
                ),
            ],
            shown=f"{commas(int(v))} cm³",
            title="Volume of a cone",
        )

    if kind == 3:
        radius, h = r(2, 10), 3 * r(1, 6)
        v = PI_D * radius * radius * h / 3
        return Problem(
            f"Find the volume of a cone with radius {radius} cm and height {h} cm. Take "
            "π = 3.14. Give the number of cm³.",
            dstr(v),
            [
                simple("Volume of a cone: V = 1/3 × πr²h. Here π = 3.14."),
                both(
                    f"h = {h}, so 1/3 × {h} = {h // 3}. Now V = 3.14 × {radius} × "
                    f"{radius} × {h // 3} = 3.14 × {radius * radius * h // 3} = "
                    f"{dstr(v)} cm³.",
                    f"V = 1/3 × 3.14 × {radius}² × {h} = {dstr(v)} cm³.",
                ),
            ],
            shown=f"{dstr(v)} cm³",
            title="Volume of a cone",
        )

    radius, h = 7 * r(1, 2), 3 * r(1, 8)
    v = PI_7 * radius * radius * h / 3
    return Problem(
        f"A cone has volume {commas(int(v))} cm³ and radius {radius} cm. What is its "
        "height, in cm? Take π = 22/7.",
        h,
        [
            both(
                "V = 1/3 πr²h. Multiply both sides by 3 and divide by πr²: "
                "h = 3V ÷ (πr²).",
                "V = 1/3 πr²h, so h = 3V ÷ (πr²).",
            ),
            f"3V = {commas(3 * int(v))}; πr² = 22/7 × {radius}² = {commas(int(PI_7 * radius * radius))}.",
            f"h = {commas(3 * int(v))} ÷ {commas(int(PI_7 * radius * radius))} = {h} cm.",
            simple(
                f"Check: 1/3 × {commas(int(PI_7 * radius * radius))} × {h} = {commas(int(v))}. ✓"
            ),
        ],
        shown=f"{h} cm",
        title="Height of a cone",
    )


# ---------------------------------------------------------------- polygons

POLYGON_NAMES = {
    5: "pentagon",
    6: "hexagon",
    7: "heptagon",
    8: "octagon",
    9: "nonagon",
    10: "decagon",
    12: "dodecagon",
}


def polygon_angles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        n = rng.choice(list(POLYGON_NAMES))
        total = (n - 2) * 180
        return Problem(
            f"What is the sum of the interior angles of {'an' if n == 8 else 'a'} {POLYGON_NAMES[n]} "
            f"({n} sides), in degrees?",
            total,
            [
                simple(
                    f"From one corner, a polygon with n sides splits into (n - 2) "
                    f"triangles. A {POLYGON_NAMES[n]} has {n} sides, so it makes "
                    f"{n - 2} triangles, each with 180°."
                ),
                f"Sum = (n - 2) × 180° = ({n} - 2) × 180 = {commas(total)}°.",
            ],
            shown=f"{commas(total)}°",
            title="Sum of interior angles",
        )

    if kind == 1:
        n = rng.choice([5, 6, 8, 9, 10, 12, 15, 18, 20])
        each = Fraction((n - 2) * 180, n)
        return Problem(
            f"What is each interior angle of a regular polygon with {n} sides, in "
            "degrees?",
            int(each),
            [
                both(
                    f"The exterior angles of any polygon add up to 360°. In a regular "
                    f"polygon they are all equal, so each exterior angle = 360 ÷ {n} = "
                    f"{360 // n}°.",
                    f"Each exterior angle = 360 ÷ {n} = {360 // n}°.",
                ),
                both(
                    f"At each corner, interior + exterior = 180° (a straight line). So "
                    f"each interior angle = 180 - {360 // n} = {int(each)}°.",
                    f"Each interior angle = 180 - {360 // n} = {int(each)}°.",
                ),
            ],
            shown=f"{int(each)}°",
            title="Interior angle of a regular polygon",
        )

    if kind == 2:
        n = rng.choice([5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36])
        return Problem(
            f"Each exterior angle of a regular polygon is {360 // n}°. How many sides "
            "does it have?",
            n,
            [
                "The exterior angles add up to 360°.",
                both(
                    f"Each one is {360 // n}°, so count how many {360 // n}s make 360: "
                    f"360 ÷ {360 // n} = {n} sides.",
                    f"360 ÷ {360 // n} = {n} sides.",
                ),
                simple(f"Check: {n} × {360 // n}° = 360°. ✓"),
            ],
            title="Sides from the exterior angle",
        )

    if kind == 3:
        n = rng.choice([5, 6, 8, 9, 10, 12, 15, 18, 20])
        interior = 180 - 360 // n
        return Problem(
            f"Each interior angle of a regular polygon is {interior}°. How many sides "
            "does it have?",
            n,
            [
                both(
                    f"Interior + exterior = 180° at each corner. So each exterior angle "
                    f"= 180 - {interior} = {360 // n}°.",
                    f"Each exterior angle = 180 - {interior} = {360 // n}°.",
                ),
                both(
                    f"The exterior angles add up to 360°. Number of sides = 360 ÷ "
                    f"{360 // n} = {n}.",
                    f"Number of sides = 360 ÷ {360 // n} = {n}.",
                ),
            ],
            title="Sides from the interior angle",
        )

    n = rng.choice([5, 6])
    total = (n - 2) * 180
    known = [r(95, 150) for _ in range(n - 1)]

    while not 60 <= total - sum(known) <= 170:
        known = [r(95, 150) for _ in range(n - 1)]

    return Problem(
        f"{'Four' if n == 5 else 'Five'} angles of a {POLYGON_NAMES[n]} are "
        f"{', '.join(f'{a}°' for a in known[:-1])} and {known[-1]}°. What is the last "
        "angle, in degrees?",
        total - sum(known),
        [
            f"The angles of a {POLYGON_NAMES[n]} add to ({n} - 2) × 180 = {total}°.",
            simple(
                f"Add the angles we know: {' + '.join(map(str, known))} = {sum(known)}."
            ),
            both(
                f"The last angle is what is left: {total} - {sum(known)} = "
                f"{total - sum(known)}°.",
                f"{total} - {sum(known)} = {total - sum(known)}°.",
            ),
        ],
        shown=f"{total - sum(known)}°",
        title="A missing angle",
    )


# ---------------------------------------------- elevation and depression


def elevation_depression(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    names = ["Tobi", "Amaka", "Sani", "Kemi", "Uche"]

    if kind == 0:
        a = r(10, 70)
        up = rng.random() < 0.5
        prompt = (
            f"A boy on the ground looks up at the top of a tree. The angle between "
            f"the horizontal and his line of sight is {a}°. What is this angle called?"
            if up
            else f"A woman on a cliff looks down at a boat. The angle between the "
            f"horizontal and her line of sight is {a}°. What is this angle called?"
        )
        answer = "Angle of elevation" if up else "Angle of depression"
        return Problem(
            prompt,
            answer,
            [
                (
                    "Both angles are measured from the horizontal: elevation when looking "
                    "up, depression when looking down."
                ),
                simple(
                    f"Here the person is looking {'up' if up else 'down'}, so it is the "
                    f"{answer.lower()}."
                ),
            ],
            distractors=[
                "Angle of depression" if up else "Angle of elevation",
                "Bearing",
                "Reflex angle",
            ],
            title="Elevation or depression?",
        )

    if kind == 1:
        a, name = r(15, 75), rng.choice(names)
        return Problem(
            f"The angle of elevation of a kite from {name} is {a}°. What is the angle "
            f"of depression of {name} from the kite, in degrees?",
            a,
            [
                simple(
                    f"Picture a flat (horizontal) line at {name}'s eyes and another at "
                    "the kite. The line of sight joins them."
                ),
                (
                    "The two horizontal lines are parallel, so the angles are alternate "
                    "angles."
                ),
                both(
                    f"Alternate angles are equal, so the angle of depression is {a}°.",
                    f"They are equal: {a}°.",
                ),
            ],
            shown=f"{a}°",
            title="Elevation equals depression",
        )

    if kind == 2:
        a = r(10, 80)
        return Problem(
            f"From the top of a tower, the line of sight to a car makes {90 - a}° with "
            "the vertical. What is the angle of depression of the car, in degrees?",
            a,
            [
                both(
                    "An angle of depression is measured from the horizontal, not the "
                    "vertical. The horizontal and the vertical are at 90° to each other.",
                    "The horizontal and the vertical are at 90°.",
                ),
                both(
                    f"So the angle from the horizontal is what is left of 90°: "
                    f"90 - {90 - a} = {a}°.",
                    f"Angle of depression = 90 - {90 - a} = {a}°.",
                ),
            ],
            shown=f"{a}°",
            title="From the vertical to the horizontal",
        )

    if kind == 3:
        d = r(5, 60)
        return Problem(
            f"From a point {d} m from the foot of a pole, the angle of elevation of its "
            "top is 45°. How tall is the pole, in metres?",
            d,
            [
                simple(
                    "The pole, the ground and the line of sight make a right-angled "
                    "triangle. Its angles are 90°, 45° and 180 - 90 - 45 = 45°."
                ),
                (
                    "With a 45° angle, the right-angled triangle has two equal angles, so "
                    "it is isosceles."
                ),
                both(
                    "In an isosceles triangle, the sides opposite the equal angles are "
                    f"equal. So the height equals the distance along the ground: {d} m.",
                    f"The height equals the distance along the ground: {d} m.",
                ),
            ],
            shown=f"{d} m",
            title="The 45° case",
        )

    d = r(8, 50)
    eye = Fraction(rng.choice([12, 14, 15, 16, 18]), 10)
    return Problem(
        f"A girl whose eyes are {dstr(eye)} m above the ground stands {d} m from a "
        "building. The angle of elevation of the top of the building from her eyes is "
        "45°. How tall is the building, in metres?",
        dstr(d + eye),
        [
            simple(
                "The 45° angle is measured from her eyes, not from the ground. So the "
                "triangle starts at eye level."
            ),
            f"From eye level, the 45° triangle rises {d} m (equal to the distance).",
            both(
                f"The building also has the part below her eye level. Add her eye "
                f"height: {d} + {dstr(eye)} = {dstr(d + eye)} m.",
                f"Add her eye height: {d} + {dstr(eye)} = {dstr(d + eye)} m.",
            ),
        ],
        shown=f"{dstr(d + eye)} m",
        title="Allowing for eye height",
    )


# ---------------------------------------------------------------- bearings

COMPASS = {
    "N": 0,
    "NE": 45,
    "E": 90,
    "SE": 135,
    "S": 180,
    "SW": 225,
    "W": 270,
    "NW": 315,
}
COMPASS_NAMES = {
    "N": "due north",
    "NE": "north-east",
    "E": "due east",
    "SE": "south-east",
    "S": "due south",
    "SW": "south-west",
    "W": "due west",
    "NW": "north-west",
}


def _three(b: int) -> str:
    return f"{b % 360:03d}°"


def bearings(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        key = rng.choice([k for k in COMPASS if k != "N"])
        b = COMPASS[key]
        return Problem(
            f"What is the three-figure bearing of {COMPASS_NAMES[key]}?",
            _three(b),
            [
                "Bearings are measured clockwise from north, with three figures.",
                simple(
                    "Going clockwise from north: east is 090°, south is 180°, west is "
                    "270°. The in-between points (NE, SE, SW, NW) are 45° more than the "
                    "point before them."
                ),
                f"{COMPASS_NAMES[key].capitalize()} is {_three(b)}.",
            ],
            distractors=rng.sample(
                [_three(v) for v in sorted(set(COMPASS.values()) - {b})], 3
            ),
            title="Compass directions as bearings",
        )

    if kind in (1, 2):
        b = r(1, 359)

        while b % 10 == 0 and kind == 1:
            b = r(1, 359)

        back = (b + 180) % 360
        return Problem(
            f"The bearing of Q from P is {_three(b)}. What is the bearing of P from Q? "
            "Give the three digits only.",
            f"{back:03d}",
            [
                both(
                    "The bearing of P from Q points the opposite way, so it differs by "
                    "180°. Add 180° if the bearing is less than 180°; otherwise take "
                    "180° away.",
                    "The back bearing differs by 180°.",
                ),
                (
                    f"{b} {'+ 180' if b < 180 else '- 180'} = {back}, so the bearing is "
                    f"{_three(back)}."
                ),
            ],
            title="Back bearings",
        )

    if kind == 3:
        a = r(5, 85)
        quarter = rng.choice([("N", "E"), ("S", "E"), ("S", "W"), ("N", "W")])
        b = {
            ("N", "E"): a,
            ("S", "E"): 180 - a,
            ("S", "W"): 180 + a,
            ("N", "W"): 360 - a,
        }[quarter]
        return Problem(
            f"Which three-figure bearing is the same as {quarter[0]} {a}° {quarter[1]}?",
            _three(b),
            [
                (
                    f"Start facing {'north' if quarter[0] == 'N' else 'south'} and turn "
                    f"{a}° towards the {'east' if quarter[1] == 'E' else 'west'}."
                ),
                both(
                    "Measured clockwise from north, that is "
                    + {
                        ("N", "E"): f"just {a}°, so {_three(b)}.",
                        ("S", "E"): f"180° - {a}° = {_three(b)} (south is 180°, and we "
                        "turned back towards east).",
                        ("S", "W"): f"180° + {a}° = {_three(b)} (past south, towards "
                        "west).",
                        ("N", "W"): f"360° - {a}° = {_three(b)} (back from north "
                        "towards west).",
                    }[quarter],
                    f"Measured clockwise from north, that is {_three(b)}.",
                ),
            ],
            distractors=[_three(a), _three(180 - a), _three(180 + a), _three(360 - a)],
            title="Compass bearings to three figures",
        )

    b1, b2 = sorted(rng.sample(range(10, 350, 5), 2))
    gap = b2 - b1
    angle = min(gap, 360 - gap)
    return Problem(
        f"From a school, the bearing of a market is {_three(b1)} and the bearing of a "
        f"church is {_three(b2)}. What is the angle between the two directions, in "
        "degrees?",
        angle,
        [
            both(
                f"Both bearings are measured from the same north line, so the angle "
                f"between them is the difference: {b2} - {b1} = {gap}°.",
                f"{b2} - {b1} = {gap}°.",
            ),
            f"The smaller angle between them is {angle}°."
            if angle == gap
            else f"That is more than 180°, so the smaller angle is 360 - {gap} = {angle}°.",
        ],
        shown=f"{angle}°",
        title="Angle between two bearings",
    )


# ---------------------------------------------------------------- Pythagoras

TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def pythagoras(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    a, b, c = rng.choice(TRIPLES[: 2 + int(level * 4)])
    k = r(1, 4) if c * 4 < 120 else 1
    a, b, c = a * k, b * k, c * k

    if kind == 0:
        return Problem(
            f"The two shorter sides of a right-angled triangle are {a} cm and {b} cm. "
            "How long is the hypotenuse, in cm?",
            c,
            [
                simple(
                    "The hypotenuse is the longest side, opposite the right angle. "
                    "Pythagoras: c² = a² + b²."
                ),
                f"c² = {a}² + {b}² = {commas(a * a)} + {commas(b * b)} = {commas(c * c)}.",
                both(
                    f"Take the square root: c = √{commas(c * c)} = {c} cm, because "
                    f"{c} × {c} = {commas(c * c)}.",
                    f"c = √{commas(c * c)} = {c} cm.",
                ),
            ],
            shown=f"{c} cm",
            title="Finding the hypotenuse",
        )

    if kind == 1:
        return Problem(
            f"A right-angled triangle has hypotenuse {c} m and one side {a} m. How long "
            "is the other side, in m?",
            b,
            [
                simple(
                    "We know the hypotenuse and want a shorter side, so subtract: "
                    "b² = c² - a²."
                ),
                f"b² = {c}² - {a}² = {commas(c * c)} - {commas(a * a)} = {commas(b * b)}.",
                both(
                    f"Take the square root: b = √{commas(b * b)} = {b} m, because "
                    f"{b} × {b} = {commas(b * b)}.",
                    f"b = √{commas(b * b)} = {b} m.",
                ),
            ],
            shown=f"{b} m",
            title="Finding a shorter side",
        )

    if kind == 2:
        x, y, z = a, b, c

        if rng.random() < 0.5:
            z = c + rng.choice([-1, 1])

        right = x * x + y * y == z * z
        return Problem(
            f"True or false: a triangle with sides {x} cm, {y} cm and {z} cm has a "
            "right angle.",
            None,
            [
                (
                    "Check whether the squares of the two shorter sides add up to the "
                    "square of the longest side."
                ),
                f"{x}² + {y}² = {commas(x * x + y * y)} and {z}² = {commas(z * z)}, so "
                + (
                    "they are equal: it has a right angle."
                    if right
                    else "they are not equal: no right angle."
                ),
            ],
            truth=right,
            title="Testing for a right angle",
        )

    if kind == 3:
        return Problem(
            f"A rectangular field is {b} m long and {a} m wide. How long is the path "
            "straight across it from corner to corner, in metres?",
            c,
            [
                both(
                    "The corners of a rectangle are right angles. The diagonal cuts the "
                    "field into two right-angled triangles, and the diagonal is the "
                    "hypotenuse.",
                    "The diagonal is the hypotenuse of a right-angled triangle.",
                ),
                both(
                    f"Diagonal² = {b}² + {a}² = {commas(b * b)} + {commas(a * a)} = "
                    f"{commas(c * c)}. Diagonal = √{commas(c * c)} = {c} m.",
                    f"√({b}² + {a}²) = √{commas(c * c)} = {c} m.",
                ),
            ],
            shown=f"{c} m",
            title="Diagonal of a rectangle",
        )

    base = rng.choice([(3, 4, 5), (5, 12, 13)])
    scale = Fraction(rng.choice([4, 5, 6, 7, 8, 9, 10, 12]), 10)

    if base == (5, 12, 13):
        scale = Fraction(rng.choice([2, 3, 4, 5, 6]), 10)

    a, b, c = (scale * side for side in base)
    a_s, b_s, c_s = dstr(a), dstr(b), dstr(c)

    if rng.random() < 0.5:
        return Problem(
            f"A ladder {c_s} m long leans against a wall. Its foot is {a_s} m from the "
            "wall. How high up the wall does it reach, in metres?",
            b_s,
            [
                (
                    "The ladder is the hypotenuse; the wall and the ground make the right "
                    "angle."
                ),
                (
                    f"Height² = {c_s}² - {a_s}² = {dstr(c * c)} - {dstr(a * a)} = "
                    f"{dstr(b * b)}."
                ),
                f"Height = √{dstr(b * b)} = {b_s} m.",
            ],
            shown=f"{b_s} m",
            title="A ladder against a wall",
        )

    return Problem(
        f"A ladder {c_s} m long leans against a wall and reaches {b_s} m up the wall. "
        "How far is its foot from the wall, in metres?",
        a_s,
        [
            "The ladder is the hypotenuse; the wall and the ground make the right angle.",
            f"Distance² = {c_s}² - {b_s}² = {dstr(c * c)} - {dstr(b * b)} = {dstr(a * a)}.",
            f"Distance = √{dstr(a * a)} = {a_s} m.",
        ],
        shown=f"{a_s} m",
        title="A ladder against a wall",
    )


# ---------------------------------------------------------------- data


def _many(n: int, word: str) -> str:
    plural = word + ("es" if word.endswith("ch") else "s")
    return f"{n} {word}" if n == 1 else f"{n} {plural}"


def _nth(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"

    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def _table(values: list[int], freqs: list[int], value_word: str, freq_word: str) -> str:
    return "; ".join(
        f"{value_word} {v}: {_many(f, freq_word)}"
        for v, f in zip(values, freqs, strict=True)
    )


def averages_frequency_tables(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))

    if kind == 0:
        values = [r(1, 40) for _ in range(r(5, 8))]
        spread_ = max(values) - min(values)
        return Problem(
            f"What is the range of the data {', '.join(map(str, values))}?",
            spread_,
            [
                simple(
                    "The range shows how spread out the data is. Find the largest and "
                    "the smallest values."
                ),
                f"Range = largest - smallest = {max(values)} - {min(values)} = {spread_}.",
            ],
            title="Range",
        )

    if kind == 1:
        start = r(36, 40)
        values = list(range(start, start + r(4, 5)))
        freqs = [r(1, 9) for _ in values]

        while freqs.count(max(freqs)) > 1:
            freqs = [r(1, 9) for _ in values]

        mode = values[freqs.index(max(freqs))]
        return Problem(
            f"Shoe sizes of a class: {_table(values, freqs, 'size', 'pupil')}. What "
            "is the modal size?",
            mode,
            [
                both(
                    "The mode is the value with the highest frequency (the one that "
                    "happens most often). Look for the biggest number of pupils.",
                    "The mode is the value with the highest frequency.",
                ),
                f"Size {mode} has the most pupils ({max(freqs)}).",
            ],
            title="Mode from a table",
        )

    if kind == 2:
        start = r(0, 2)
        values = list(range(start, start + r(4, 5)))

        while True:
            freqs = [r(1, 9) for _ in values]
            total = sum(freqs)
            weighted = sum(v * f for v, f in zip(values, freqs, strict=True))

            if (Fraction(weighted, total) * 100).denominator == 1:
                break

        mean = Fraction(weighted, total)
        products = " + ".join(f"{v} × {f}" for v, f in zip(values, freqs, strict=True))
        return Problem(
            f"Goals scored by a team in {total} matches: "
            f"{'; '.join(f'{_many(v, "goal")} in {_many(f, "match")}' for v, f in zip(values, freqs, strict=True))}. "
            "What is the mean number of goals per match?",
            dstr(mean),
            [
                both(
                    f"Find the total number of goals. For each row, multiply the goals "
                    f"by the number of matches, then add: Σfx = {products} = {weighted}.",
                    f"Total goals = Σfx = {products} = {weighted}.",
                ),
                both(
                    f"Add the matches to get the total number of matches: Σf = {total}.",
                    f"Number of matches = Σf = {total}.",
                ),
                both(
                    f"Mean = total goals ÷ number of matches = {weighted} ÷ {total} = "
                    f"{dstr(mean)}.",
                    f"Mean = {weighted} ÷ {total} = {dstr(mean)}.",
                ),
            ],
            title="Mean from a table",
        )

    if kind == 3:
        start = r(1, 5)
        values = list(range(start, start + r(4, 5)))
        freqs = [r(1, 9) for _ in values]
        ordered = [v for v, f in zip(values, freqs, strict=True) for _ in range(f)]
        n = len(ordered)

        if n % 2 == 0:
            median = Fraction(ordered[n // 2 - 1] + ordered[n // 2], 2)
            where = f"the mean of the {_nth(n // 2)} and {_nth(n // 2 + 1)} marks"
        else:
            median = Fraction(ordered[n // 2])
            where = f"the {_nth(n // 2 + 1)} mark"

        running, cumulative = 0, []

        for f in freqs:
            running += f
            cumulative.append(str(running))

        return Problem(
            f"Test marks out of 10: {_table(values, freqs, 'mark', 'pupil')}. What is "
            "the median mark?",
            dstr(median),
            [
                simple(
                    "The median is the middle value when all the marks are put in order."
                ),
                f"There are {n} pupils, so the median is {where} in order.",
                both(
                    f"Add up the frequencies as you go down the table (running "
                    f"totals): {', '.join(cumulative)}. These tell you how far through "
                    "the ordered list each mark goes.",
                    f"Running totals of the frequencies: {', '.join(cumulative)}.",
                ),
                both(
                    (
                        f"The {_nth(n // 2)} mark is {ordered[n // 2 - 1]} and the "
                        f"{_nth(n // 2 + 1)} is {ordered[n // 2]}, so the median is "
                        f"({ordered[n // 2 - 1]} + {ordered[n // 2]}) ÷ 2 = "
                        f"{dstr(median)}."
                    )
                    if n % 2 == 0 and ordered[n // 2 - 1] != ordered[n // 2]
                    else f"Find the first running total that reaches the middle "
                    f"position. That row's mark is the median: {dstr(median)}.",
                    f"Reading off the table, the median is {dstr(median)}.",
                ),
            ],
            title="Median from a table",
        )

    while True:
        known = [r(2, 15) for _ in range(4)]
        mean = r(5, 12)
        x = 5 * mean - sum(known)

        if 1 <= x <= 20:
            break

    return Problem(
        f"The mean of five numbers is {mean}. Four of them are "
        f"{', '.join(map(str, known[:3]))} and {known[3]}. What is the fifth number?",
        x,
        [
            both(
                f"Mean = total ÷ how many, so total = mean × how many. Total of all "
                f"five = 5 × {mean} = {5 * mean}.",
                f"Total of all five = 5 × {mean} = {5 * mean}.",
            ),
            simple(
                f"The four we know add up to {' + '.join(map(str, known))} = "
                f"{sum(known)}."
            ),
            f"Fifth = {5 * mean} - {sum(known)} = {x}.",
            simple(f"Check: ({sum(known)} + {x}) ÷ 5 = {5 * mean} ÷ 5 = {mean}. ✓"),
        ],
        title="A missing value",
    )


def experimental_probability(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    tail = "Give a fraction in lowest terms, for example 2/5."

    if kind == 0:
        n = r(2, 10) * 10
        h = r(n * 3 // 10, n * 7 // 10)

        p = Fraction(h, n)
        return Problem(
            f"A coin is tossed {n} times and lands heads {h} times. What is the "
            f"experimental probability of heads? {tail}",
            frac(p),
            [
                simple(
                    "Experimental probability = number of times it happened ÷ number "
                    "of trials."
                ),
                both(
                    f"Heads happened {h} times in {n} tosses: {h}/{n}. "
                    + (
                        f"In lowest terms that is {frac(p)}."
                        if p.denominator != n
                        else "This is already in lowest terms."
                    ),
                    f"Experimental probability = {h}/{n} = {frac(p)}.",
                ),
            ],
            title="Relative frequency",
        )

    if kind == 1:
        rate = rng.choice(
            [
                Fraction(3, 4),
                Fraction(4, 5),
                Fraction(17, 20),
                Fraction(9, 10),
                Fraction(7, 10),
            ]
        )
        planted = r(2, 20) * rate.denominator * 2
        return Problem(
            f"Records show that {int(rate * 100)} "
            f"out of 100 seeds germinate. If you plant {planted} seeds, how many would "
            "you expect to germinate?",
            int(rate * planted),
            [
                both(
                    f"{int(rate * 100)} out of 100 is {int(rate * 100)}/100 = "
                    f"{frac(rate)}. This is the probability that a seed germinates.",
                    f"The germination rate is {frac(rate)}.",
                ),
                both(
                    f"Expected number = probability × number planted = {frac(rate)} × "
                    f"{planted} = {int(rate * planted)}.",
                    f"Expected = {frac(rate)} × {planted} = {int(rate * planted)}.",
                ),
            ],
            title="Expected number",
        )

    if kind == 2:
        n = rng.choice([100, 120, 200, 240, 300])
        p = rng.choice(
            [
                Fraction(1, 2),
                Fraction(1, 4),
                Fraction(1, 5),
                Fraction(3, 10),
                Fraction(1, 3),
            ]
        )

        while (p * n).denominator != 1:
            n = rng.choice([120, 240, 300, 600])

        count = int(p * n)
        wrong = [
            frac(Fraction(1, count)) if count > 1 else "0",
            frac(Fraction(count + n // 10, n)),
            frac(Fraction(n - count, n)),
        ]
        return Problem(
            f"A spinner is spun {n} times and lands on red {count} times. What is the "
            "best estimate of the probability of red?",
            frac(p),
            [
                simple(
                    "The best estimate is the experimental probability: times it "
                    "landed on red ÷ number of spins."
                ),
                both(
                    f"{count}/{n}. Simplify: {count}/{n} = {frac(p)}.",
                    f"Estimate = {count}/{n} = {frac(p)}.",
                ),
            ],
            distractors=wrong,
            title="Estimating a probability",
        )

    if kind == 3:
        p = Fraction(r(1, 9), 10)
        trials = r(2, 10) * 50
        return Problem(
            f"A basketball player scores with {frac(p)} of her shots. About how many "
            f"of her next {trials} shots would you expect her to score?",
            int(p * trials),
            [
                simple("Expected number = probability × number of tries."),
                f"{frac(p)} × {trials} = {int(p * trials)}.",
            ],
            title="Expected number",
        )

    facts = [
        (
            "True or false: after 10 tosses of a fair coin you will always get exactly 5 heads.",
            False,
            "Results vary; 5 heads is only the most likely single outcome.",
        ),
        (
            "True or false: the more trials you do, the closer the experimental probability usually gets to the true probability.",
            True,
            "This is why larger experiments give better estimates.",
        ),
        (
            "True or false: if a coin lands heads 5 times in a row, tails is more likely next time.",
            False,
            "Each toss is independent; the coin has no memory.",
        ),
        (
            "True or false: an experimental probability can be different from the theoretical probability.",
            True,
            "It is based on what actually happened in the trials.",
        ),
    ]
    facts += [
        (
            "True or false: a die rolled 60 times must show a six exactly 10 times.",
            False,
            "10 sixes is what we expect on average, but the actual count varies.",
        ),
        (
            "True or false: an experimental probability is always between 0 and 1.",
            True,
            (
                "It is a count of successes divided by the number of trials, which "
                "can never be more than the trials."
            ),
        ),
        (
            (
                "True or false: an estimate from 500 trials is usually more reliable "
                "than one from 20 trials."
            ),
            True,
            "More trials smooth out chance variation.",
        ),
        (
            (
                "True or false: if an event happened in every one of 10 trials, it is "
                "certain to happen next time."
            ),
            False,
            (
                "An experimental probability of 1 from a few trials does not prove the "
                "event is certain."
            ),
        ),
        (
            (
                "True or false: two groups doing the same experiment can get different "
                "experimental probabilities."
            ),
            True,
            "Each group's results depend on chance.",
        ),
    ]
    prompt, truth, reason = rng.choice(facts)
    return Problem(
        prompt, None, [reason], truth=truth, title="Thinking about experiments"
    )


GENERATORS = {
    "jss2_quadrilateral_properties": _wrap(quadrilateral_properties, "Quadrilaterals"),
    "jss2_scale_drawing": _wrap(scale_drawing, "Scale drawing"),
    "jss2_circle_measure": _wrap(circle_measure, "Circles"),
    "jss2_cylinder": _wrap(cylinder, "Cylinders"),
    "jss2_cone_volume": _wrap(cone_volume, "Cones"),
    "jss2_polygon_angles": _wrap(polygon_angles, "Polygons"),
    "jss2_elevation_depression": _wrap(
        elevation_depression, "Elevation and depression"
    ),
    "jss2_bearings": _wrap(bearings, "Bearings"),
    "jss2_pythagoras": _wrap(pythagoras, "Pythagoras"),
    "jss2_averages_frequency_tables": _wrap(averages_frequency_tables, "Averages"),
    "jss2_experimental_probability": _wrap(experimental_probability, "Probability"),
}
