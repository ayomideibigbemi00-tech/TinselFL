"""Generated examples and questions: SS1 mensuration (chords, cones, surface
areas, volumes, frustums, compound solids) and grouped frequency
distributions."""

from __future__ import annotations

import random
from dataclasses import replace
from fractions import Fraction

from ..qlib import Problem, build, commas, dec, dstr, frac, simple

PI = Fraction(22, 7)
PI_NOTE = "(π = 22/7)"
TRIPLES = [
    (3, 4, 5),
    (5, 12, 13),
    (8, 15, 17),
    (7, 24, 25),
    (6, 8, 10),
    (9, 12, 15),
    (12, 16, 20),
    (20, 21, 29),
]
ANGLES = [30, 36, 45, 60, 72, 90, 120, 135, 144, 150, 180, 210, 225, 240, 270, 300]


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, _tidy(maker), title=title, avoid=avoid)

    return generate


def _tidy(maker):
    """Write exact fractional answers as decimals (38.5, not 77/2), and
    re-roll a problem whose rounded answer ends in '.0'."""

    def make(rng: random.Random, level: float) -> Problem:
        while True:
            problem = maker(rng, level)

            if isinstance(problem.answer, Fraction):
                if not _terminates(problem.answer, 4):
                    raise ValueError(f"inexact answer for {problem.prompt!r}")
                problem = replace(problem, answer=dstr(problem.answer))

            if not str(problem.answer).endswith(".0"):
                return problem

    return make


def _n(value: Fraction | int) -> str:
    """Exact decimal with thousands separators: 5544 -> 5,544."""

    value = Fraction(value)
    whole = int(value)
    return commas(whole) + dstr(value - whole)[1:] if value != whole else commas(whole)


def _terminates(value: Fraction, places: int) -> bool:
    return (value * 10**places).denominator == 1


def _val(value: Fraction, places: int = 1) -> tuple[str, str, str]:
    """(answer, note for the prompt, working) for a measurement. Exact
    answers with few decimal places are given exactly; others are rounded."""

    value = Fraction(value)

    if _terminates(value, places):
        return dstr(value), "", _n(value)

    rounded = dec(value, places)
    note = f" Give your answer correct to {places} decimal place{'s' if places > 1 else ''}."
    shown = dstr(value) if _terminates(value, 4) else frac(value)
    return rounded, note, f"{shown} ≈ {rounded}"


# ---------------------------------------------------------- chords and segments


SINES = {
    30: ("0.5", Fraction(1, 2)),
    60: ("0.866", Fraction(866, 1000)),
    90: ("1", Fraction(1)),
    120: ("0.866", Fraction(866, 1000)),
    150: ("0.5", Fraction(1, 2)),
}


def chords_segments(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        d, h, radius = rng.choice(TRIPLES)
        k = r(1, 3)
        d, h, radius = d * k, h * k, radius * k
        if rng.random() < 0.5:
            d, h = h, d
        if rng.random() < 0.5:
            return Problem(
                f"A circle has radius {radius} cm. A chord is {2 * h} cm long. How far is the chord from the centre, in cm?",
                d,
                [
                    simple(
                        "A chord is a straight line across a circle. A line from the centre at a right angle to the chord cuts it in half."
                    ),
                    "The perpendicular from the centre bisects the chord, making a right-angled triangle.",
                    f"Half the chord is {h} cm, so distance = √({radius}² - {h}²) = √{radius**2 - h**2} = {d} cm.",
                ],
                title="Perpendicular from the centre",
            )
        return Problem(
            f"A chord is {d} cm from the centre of a circle of radius {radius} cm. How long is the chord, in cm?",
            2 * h,
            [
                simple(
                    "The radius, half the chord and the distance from the centre make a right-angled triangle. The radius is the hypotenuse."
                ),
                f"Half the chord = √({radius}² - {d}²) = √{radius**2 - d**2} = {h} cm.",
                f"The chord is 2 × {h} = {2 * h} cm.",
            ],
            title="Perpendicular from the centre",
        )

    radius = 7 * r(1, 6)
    angle = rng.choice(ANGLES)

    if kind == 1:
        length = Fraction(angle, 360) * 2 * PI * radius
        text, note, work = _val(length)
        return Problem(
            f"Find the length of the arc of a sector with angle {angle}° and radius {radius} cm, in cm. {PI_NOTE}{note}",
            text,
            [
                simple(
                    "An arc is part of the circle's edge. The whole edge is 2πr, and the arc is θ/360 of it."
                ),
                "Arc length = (θ/360) × 2πr.",
                f"({angle}/360) × 2 × 22/7 × {radius} = {work} cm.",
            ],
            title="Arc length",
        )

    if kind == 2:
        area = Fraction(angle, 360) * PI * radius * radius
        text, note, work = _val(area)
        if rng.random() < 0.5:
            return Problem(
                f"Find the area of a sector with angle {angle}° and radius {radius} cm, in cm². {PI_NOTE}{note}",
                text,
                [
                    simple(
                        "A sector is a slice of the circle. The whole area is πr², and the sector is θ/360 of it."
                    ),
                    "Sector area = (θ/360) × πr².",
                    f"({angle}/360) × 22/7 × {radius}² = {work} cm².",
                ],
                title="Sector area",
            )
        length = Fraction(angle, 360) * 2 * PI * radius
        if length.denominator != 1:
            angle = 90
            length = Fraction(angle, 360) * 2 * PI * radius
        return Problem(
            f"An arc of length {_n(length)} cm subtends an angle at the centre of a circle of radius {radius} cm. "
            f"What is the angle, in degrees? {PI_NOTE}",
            angle,
            [
                simple(
                    "Put the numbers you know into the arc formula, then solve for θ."
                ),
                "Arc length = (θ/360) × 2πr.",
                f"{_n(length)} = (θ/360) × 2 × 22/7 × {radius} = (θ/360) × {_n(2 * PI * radius)}.",
                f"θ = {_n(length)} × 360 ÷ {_n(2 * PI * radius)} = {angle}°.",
            ],
            title="Angle from an arc",
        )

    angle = rng.choice(list(SINES))
    shown, sine = SINES[angle]
    sector = Fraction(angle, 360) * PI * radius * radius
    triangle = Fraction(1, 2) * radius * radius * sine
    segment = sector - triangle
    text, note, work = _val(segment, 2)
    sine_note = f", sin {angle}° = {shown}" if angle != 90 else ""
    return Problem(
        f"A chord subtends {angle}° at the centre of a circle of radius {radius} cm. Find the area of the minor "
        f"segment, in cm². (π = 22/7{sine_note}){note}",
        text,
        [
            simple(
                "A segment is the part between a chord and the arc. Segment = sector - triangle, and the triangle has area ½r² sin θ."
            ),
            f"Sector = ({angle}/360) × 22/7 × {radius}² = {_n(sector) if _terminates(sector, 4) else frac(sector)} cm².",
            f"Triangle = ½ × {radius}² × sin {angle}° = ½ × {radius * radius} × {shown} = {_n(triangle)} cm².",
            f"Segment = sector - triangle = {_n(sector) if _terminates(sector, 4) else frac(sector)} - {_n(triangle)} = {work} cm².",
        ],
        title="Area of a segment",
    )


# ---------------------------------------------------------- sector to cone


CONE_TRIPLES = [
    (3, 4, 5),
    (5, 12, 13),
    (8, 15, 17),
    (7, 24, 25),
    (20, 21, 29),
    (12, 35, 37),
    (9, 40, 41),
]


def sector_to_cone(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        slant = rng.choice([6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36])
        while True:
            base = r(1, slant - 1)
            if (360 * base) % slant == 0:
                break
        angle = 360 * base // slant
        return Problem(
            f"A sector of angle {angle}° and radius {slant} cm is formed into a cone. What is the base radius, in cm?",
            base,
            [
                simple(
                    "Bending a sector into a cone: the arc goes round the base, and the sector's radius runs down the sloping side."
                ),
                "The arc becomes the base circumference, and the sector radius becomes the slant height.",
                f"2πr = ({angle}/360) × 2π × {slant}, so r = {angle} × {slant} ÷ 360 = {base} cm.",
            ],
            title="Base radius from a sector",
        )

    if kind == 1:
        slant = rng.choice([6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36])
        while True:
            base = r(1, slant - 1)
            if (360 * base) % slant == 0:
                break
        angle = 360 * base // slant
        return Problem(
            f"A cone has base radius {base} cm and slant height {slant} cm. What angle, in degrees, must the sector have to make it?",
            angle,
            [
                simple(
                    "The arc of the sector becomes the base circle: (θ/360) × 2πl = 2πr. Dividing by 2πl gives the rule below."
                ),
                "θ/360 = r/l.",
                f"θ = 360 × {base} ÷ {slant} = {angle}°.",
            ],
            title="Sector angle for a cone",
        )

    if kind == 2:
        a, b, c = rng.choice(CONE_TRIPLES)
        k = r(1, 3)
        base, height, slant = a * k, b * k, c * k
        if rng.random() < 0.5:
            base, height = height, base
        angle = Fraction(360 * base, slant)
        angle_text = str(angle.numerator) if angle.denominator == 1 else None
        lead = (
            f"A sector of angle {angle_text}° and radius {slant} cm is formed into a cone with base radius {base} cm."
            if angle_text
            else f"A sector of radius {slant} cm is formed into a cone with base radius {base} cm."
        )
        return Problem(
            f"{lead} What is the vertical height of the cone, in cm?",
            height,
            [
                simple(
                    "The height, the base radius and the slant height make a right-angled triangle. The slant height is the hypotenuse."
                ),
                f"The slant height is {slant} cm.",
                f"h = √({slant}² - {base}²) = √{slant**2 - base**2} = {height} cm.",
            ],
            title="Height of the cone",
        )

    base = 7 * r(1, 4)
    slant = base + r(2, 20)
    area = PI * base * slant
    if rng.random() < 0.5:
        return Problem(
            f"What is the curved surface area of a cone with base radius {base} cm and slant height {slant} cm, in cm²? {PI_NOTE}",
            area,
            [
                simple(
                    "The curved surface of a cone is the sector it was made from. Its area is π × radius × slant height."
                ),
                "Curved surface area = πrl.",
                f"22/7 × {base} × {slant} = {_n(area)} cm².",
            ],
            title="Curved surface area",
        )
    angle_parts = Fraction(360 * base, slant)
    text, note, work = _val(angle_parts)
    return Problem(
        f"A cone of base radius {base} cm and slant height {slant} cm is opened out into a sector. "
        f"What is the angle of the sector, in degrees?{note}",
        text,
        [
            simple(
                "The arc of the sector becomes the base circle, so θ/360 = r/l. Multiply both sides by 360."
            ),
            "θ = 360 × r ÷ l.",
            f"360 × {base} ÷ {slant} = {work}°.",
        ],
        title="Sector angle for a cone",
    )


# ------------------------------------------------------------ surface areas


def surface_areas(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.3:
            a = r(2, 20)
            return Problem(
                f"What is the total surface area of a cube of side {a} cm, in cm²?",
                6 * a * a,
                [
                    simple("Surface area is the total area of all the faces."),
                    "A cube has 6 equal square faces.",
                    f"6 × {a}² = 6 × {a * a} = {_n(6 * a * a)} cm².",
                ],
                title="Cube",
            )
        l, b, h = r(3, 20), r(2, 15), r(2, 12)
        total = 2 * (l * b + b * h + l * h)
        return Problem(
            f"What is the total surface area of a cuboid {l} cm by {b} cm by {h} cm, in cm²?",
            total,
            [
                simple(
                    "A cuboid has 3 pairs of equal rectangles: top and bottom, front and back, two ends."
                ),
                "TSA = 2(lb + bh + lh).",
                f"2({l} × {b} + {b} × {h} + {l} × {h}) = 2({l * b} + {b * h} + {l * h}) = {_n(total)} cm².",
            ],
            title="Cuboid",
        )

    radius = 7 * r(1, 3)
    if kind == 1:
        height = r(3, 30)
        if rng.random() < 0.5:
            total = 2 * PI * radius * (radius + height)
            return Problem(
                f"What is the total surface area of a closed cylinder of radius {radius} cm and height {height} cm, in cm²? {PI_NOTE}",
                total,
                [
                    simple(
                        "A closed cylinder has two circles (top and bottom) and a curved side. The curved side unrolls into a rectangle 2πr long and h high."
                    ),
                    "TSA = 2πr² + 2πrh = 2πr(r + h).",
                    f"2 × 22/7 × {radius} × ({radius} + {height}) = {_n(total)} cm².",
                ],
                title="Cylinder",
            )
        total = PI * radius * radius + 2 * PI * radius * height
        return Problem(
            f"A cylindrical tank of radius {radius} m and height {height} m is open at the top. What is its outer surface area, in m²? {PI_NOTE}",
            total,
            [
                simple("Check which faces are there. An open tank has no lid."),
                "Open at the top: one circle plus the curved surface, πr² + 2πrh.",
                f"22/7 × {radius}² + 2 × 22/7 × {radius} × {height} = {_n(PI * radius * radius)} + {_n(2 * PI * radius * height)} = {_n(total)} m².",
            ],
            title="Open cylinder",
        )

    if kind == 2:
        if rng.random() < 0.5:
            slant = radius + r(3, 25)
            total = PI * radius * (radius + slant)
            return Problem(
                f"What is the total surface area of a solid cone with base radius {radius} cm and slant height {slant} cm, in cm²? {PI_NOTE}",
                total,
                [
                    simple(
                        "A cone with a base has a circle (πr²) and a curved surface (πrl)."
                    ),
                    "TSA = πr² + πrl = πr(r + l).",
                    f"22/7 × {radius} × ({radius} + {slant}) = {_n(total)} cm².",
                ],
                title="Cone",
            )
        a, b, c = rng.choice(TRIPLES)
        length = r(5, 25)
        total = a * b + (a + b + c) * length
        return Problem(
            f"A triangular prism is {length} cm long. Its cross-section is a right-angled triangle with sides {a} cm, {b} cm and {c} cm. "
            "What is its total surface area, in cm²?",
            total,
            [
                simple(
                    "A triangular prism has two triangle ends and three rectangle sides. Add them all."
                ),
                f"Two triangular ends: 2 × ½ × {a} × {b} = {a * b} cm².",
                f"Three rectangles: ({a} + {b} + {c}) × {length} = {(a + b + c) * length} cm².",
                f"Total = {a * b} + {(a + b + c) * length} = {_n(total)} cm².",
            ],
            title="Triangular prism",
        )

    side = 2 * r(2, 10)
    half = side // 2
    choices = [
        (4, 5),
        (12, 13),
        (15, 17),
        (24, 25),
        (8, 10),
        (6, 10),
        (9, 15),
        (16, 20),
        (20, 25),
    ]
    pairs = [
        (height, slant)
        for height, slant in choices
        if slant * slant - height * height == half * half
    ]
    if pairs:
        height, slant = rng.choice(pairs)
        total = side * side + 2 * side * slant
        return Problem(
            f"A square-based pyramid has base side {side} cm and vertical height {height} cm. What is its total surface area, in cm²?",
            total,
            [
                simple(
                    "Each triangular face needs its slant height (up the middle of the face), not the vertical height. Use Pythagoras."
                ),
                f"Slant height of each face = √({height}² + {half}²) = {slant} cm.",
                f"Four triangles: 4 × ½ × {side} × {slant} = {2 * side * slant} cm². Base: {side}² = {side * side} cm².",
                f"Total = {2 * side * slant} + {side * side} = {_n(total)} cm².",
            ],
            title="Square-based pyramid",
        )
    slant = half + r(2, 15)
    total = side * side + 2 * side * slant
    return Problem(
        f"A square-based pyramid has base side {side} cm, and each triangular face has slant height {slant} cm. "
        "What is its total surface area, in cm²?",
        total,
        [
            simple("A square-based pyramid has 1 square base and 4 equal triangles."),
            f"Four triangles: 4 × ½ × {side} × {slant} = {2 * side * slant} cm².",
            f"Base: {side}² = {side * side} cm². Total = {_n(total)} cm².",
        ],
        title="Square-based pyramid",
    )


# ------------------------------------------------------------------ volumes


def volume_prisms_pyramids(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b, _ = rng.choice(TRIPLES)
        length = r(4, 30)
        if rng.random() < 0.5:
            volume = Fraction(a * b, 2) * length
            return Problem(
                f"A prism is {length} cm long. Its cross-section is a right-angled triangle with shorter sides {a} cm and {b} cm. "
                "What is its volume, in cm³?",
                volume,
                [
                    simple(
                        "A prism has the same cross-section all along. Volume = cross-section area × length."
                    ),
                    f"Cross-section area = ½ × {a} × {b} = {dstr(Fraction(a * b, 2))} cm².",
                    f"V = area × length = {dstr(Fraction(a * b, 2))} × {length} = {_n(volume)} cm³.",
                ],
                title="Prism",
            )
        area = r(6, 60)
        return Problem(
            f"A prism has cross-section area {area} cm² and length {length} cm. What is its volume, in cm³?",
            area * length,
            [
                simple("A prism has the same cross-section all along its length."),
                "V = cross-section area × length.",
                f"{area} × {length} = {_n(area * length)} cm³.",
            ],
            title="Prism",
        )

    if kind == 1:
        radius = 7 * r(1, 3)
        height = r(2, 20)
        volume = PI * radius * radius * height
        return Problem(
            f"What is the volume of a cylinder of radius {radius} cm and height {height} cm, in cm³? {PI_NOTE}",
            volume,
            [
                simple("A cylinder is a prism with a circle as its cross-section."),
                "V = πr²h.",
                f"22/7 × {radius}² × {height} = {_n(volume)} cm³.",
            ],
            title="Cylinder",
        )

    if kind == 2:
        a, b = r(3, 15), r(3, 15)
        height = 3 * r(1, 8)
        volume = Fraction(a * b * height, 3)
        if rng.random() < 0.5:
            shape = (
                f"square base of side {a} cm"
                if a == b
                else f"rectangular base {a} cm by {b} cm"
            )
            return Problem(
                f"A pyramid has a {shape} and height {height} cm. What is its volume, in cm³?",
                volume,
                [
                    simple(
                        "A pyramid holds one third of the prism with the same base and height."
                    ),
                    "V = ⅓ × base area × height.",
                    f"⅓ × {a * b} × {height} = {_n(volume)} cm³.",
                ],
                title="Pyramid",
            )
        return Problem(
            f"A rectangular-based pyramid has volume {_n(volume)} cm³ and base {a} cm by {b} cm. What is its height, in cm?",
            height,
            [
                simple(
                    "Put the numbers into the volume formula, then rearrange to find h."
                ),
                "V = ⅓ × base area × h, so h = 3V ÷ base area.",
                f"h = 3 × {_n(volume)} ÷ {a * b} = {height} cm.",
            ],
            title="Height of a pyramid",
        )

    radius = 7 * r(1, 3)
    height = 3 * r(1, 8)
    volume = Fraction(1, 3) * PI * radius * radius * height
    if rng.random() < 0.6:
        return Problem(
            f"What is the volume of a cone with base radius {radius} cm and height {height} cm, in cm³? {PI_NOTE}",
            volume,
            [
                simple(
                    "A cone holds one third of the cylinder with the same base and height."
                ),
                "V = ⅓πr²h.",
                f"⅓ × 22/7 × {radius}² × {height} = {_n(volume)} cm³.",
            ],
            title="Cone",
        )
    return Problem(
        f"A cone of base radius {radius} cm has volume {_n(volume)} cm³. What is its height, in cm? {PI_NOTE}",
        height,
        [
            simple("Put the numbers into V = ⅓πr²h, then rearrange to find h."),
            "h = 3V ÷ (πr²).",
            f"πr² = 22/7 × {radius}² = {_n(PI * radius * radius)}; h = 3 × {_n(volume)} ÷ {_n(PI * radius * radius)} = {height} cm.",
        ],
        title="Height of a cone",
    )


# ------------------------------------------------------------------ frustums


def frustums(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(2, 6)
        k = r(1, n - 1)
        part = Fraction(k, n)
        solid = rng.choice(["cone", "pyramid"])
        ask = rng.choice(["small", "frustum"])
        fraction = part**3 if ask == "small" else 1 - part**3
        what = f"the small {solid} on top" if ask == "small" else "the frustum"
        return Problem(
            f"A {solid} is cut parallel to its base, {frac(part)} of the way down from the vertex. "
            f"What fraction of the {solid}'s volume is {what}?",
            frac(fraction),
            [
                simple(
                    "Similar solids: if lengths are k times as long, volumes are k³ times as big."
                ),
                f"The small {solid} is similar, with length scale factor {frac(part)}.",
                f"Volume scale factor = ({frac(part)})³ = {frac(part**3)}."
                + (
                    ""
                    if ask == "small"
                    else f" Frustum = 1 - {frac(part**3)} = {frac(fraction)}."
                ),
            ],
            title="Volume scale factor",
        )

    if kind == 1:
        m = r(2, 5)
        volume = m**3 * r(2, 30)
        top = Fraction(volume, m**3)
        return Problem(
            f"A cone has volume {_n(volume)} cm³. The top part, of 1/{m} the height, is cut off parallel to the base. "
            "What is the volume of the frustum, in cm³?",
            volume - top,
            [
                simple(
                    "Frustum = whole cone - small cone cut off. The small cone is similar, so its volume is the whole volume × (scale factor)³."
                ),
                f"The top cone is similar with scale factor 1/{m}, so its volume is {_n(volume)} × (1/{m})³ = {_n(top)} cm³.",
                f"Frustum = {_n(volume)} - {_n(top)} = {_n(volume - top)} cm³.",
            ],
            title="Frustum of a cone",
        )

    if kind == 2:
        while True:
            side, height = 2 * r(3, 10), r(6, 24)
            cut = r(1, height - 1)
            top_h = height - cut
            top_side = Fraction(side * top_h, height)
            big = Fraction(side * side * height, 3)
            small = top_side * top_side * top_h / 3
            if top_side.denominator == 1 and (big - small).denominator == 1:
                break
        return Problem(
            f"A square pyramid of base side {side} cm and height {height} cm has its top cut off at height {cut} cm "
            "(parallel to the base). What is the volume of the frustum, in cm³?",
            big - small,
            [
                simple(
                    "Frustum = whole pyramid - small pyramid cut off. Use similar triangles to find the small pyramid's size."
                ),
                f"The cut-off pyramid has height {height} - {cut} = {top_h} cm and base side {side} × {top_h}/{height} = {dstr(top_side)} cm.",
                f"Whole pyramid: ⅓ × {side}² × {height} = {_n(big)} cm³. Top: ⅓ × {dstr(top_side)}² × {top_h} = {_n(small)} cm³.",
                f"Frustum = {_n(big)} - {_n(small)} = {_n(big - small)} cm³.",
            ],
            title="Frustum of a pyramid",
        )

    big_r = 7 * r(2, 4)
    small_r = 7 * r(1, big_r // 7 - 1)
    depth = 3 * r(1, 10)
    volume = Fraction(1, 3) * PI * depth * (big_r**2 + big_r * small_r + small_r**2)
    thing = rng.choice(["bucket", "flower pot", "lampshade", "drinking cup"])
    return Problem(
        f"A {thing} is a cone frustum with top radius {big_r} cm, bottom radius {small_r} cm and depth {depth} cm. "
        f"Using V = (1/3)πh(R² + Rr + r²) and π = 22/7, find its volume in cm³.",
        volume,
        [
            simple(
                "For a cone frustum, V = ⅓πh(R² + Rr + r²), where R and r are the radii of the two ends."
            ),
            f"R² + Rr + r² = {big_r**2} + {big_r * small_r} + {small_r**2} = {_n(big_r**2 + big_r * small_r + small_r**2)}.",
            f"V = ⅓ × 22/7 × {depth} × {_n(big_r**2 + big_r * small_r + small_r**2)} = {_n(volume)} cm³.",
        ],
        title="Frustum formula",
    )


# ------------------------------------------------------------ compound solids


def compound_solids(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        side = r(3, 14)
        box_h = r(2, 12)
        top_h = 3 * r(1, 5)
        box, top = side * side * box_h, Fraction(side * side * top_h, 3)
        return Problem(
            f"A cuboid {side} cm by {side} cm by {box_h} cm has a square pyramid of height {top_h} cm on its "
            f"{side} cm by {side} cm top face. What is the total volume, in cm³?",
            box + top,
            [
                simple("Split the solid into parts, find each volume, then add."),
                f"Cuboid: {side} × {side} × {box_h} = {_n(box)} cm³.",
                f"Pyramid: ⅓ × {side}² × {top_h} = {_n(top)} cm³.",
                f"Total = {_n(box + top)} cm³.",
            ],
            title="Cuboid and pyramid",
        )

    radius = 7 * r(1, 2)
    if kind == 1:
        cyl_h = r(3, 20)
        cone_h = 3 * r(1, 6)
        cylinder = PI * radius * radius * cyl_h
        cone = Fraction(1, 3) * PI * radius * radius * cone_h
        return Problem(
            f"A cone of radius {radius} cm and height {cone_h} cm sits on a cylinder of radius {radius} cm and "
            f"height {cyl_h} cm. What is the total volume, in cm³? {PI_NOTE}",
            cylinder + cone,
            [
                simple("Split the solid into parts, find each volume, then add."),
                f"Cylinder: 22/7 × {radius}² × {cyl_h} = {_n(cylinder)} cm³.",
                f"Cone: ⅓ × 22/7 × {radius}² × {cone_h} = {_n(cone)} cm³.",
                f"Total = {_n(cylinder + cone)} cm³.",
            ],
            title="Cone on a cylinder",
        )

    if kind == 2:
        hole = rng.choice([Fraction(7, 2), Fraction(7, 4), Fraction(7)])
        side = r(int(2 * hole) + 2, 20)
        cube = side**3
        removed = PI * hole * hole * side
        text, note, work = _val(cube - removed, 2)
        return Problem(
            f"A cylindrical hole of radius {dstr(hole)} cm is drilled right through a {side} cm cube, from one face "
            f"to the opposite face. What volume of the cube remains, in cm³? {PI_NOTE}{note}",
            text,
            [
                simple("Find the volume of the whole solid, then take away the hole."),
                f"Cube: {side}³ = {_n(cube)} cm³.",
                f"Hole: 22/7 × {dstr(hole)}² × {side} = {_n(removed) if _terminates(removed, 4) else frac(removed)} cm³.",
                f"Remaining = {_n(cube)} - {_n(removed) if _terminates(removed, 4) else frac(removed)} = {work} cm³.",
            ],
            title="Solid with a hole",
        )

    a, b, c = rng.choice(
        [(7, 24, 25), (21, 20, 29), (14, 48, 50), (21, 28, 35), (7, 24, 25)]
    )
    radius, cone_h, slant = a, b, c
    cyl_h = r(3, 20)
    cone_area = PI * radius * slant
    side_area = 2 * PI * radius * cyl_h
    base = PI * radius * radius
    total = cone_area + side_area + base
    return Problem(
        f"A solid is a cone of radius {radius} cm and vertical height {cone_h} cm on top of a cylinder of radius "
        f"{radius} cm and height {cyl_h} cm. What is its total outside surface area, in cm²? {PI_NOTE}",
        total,
        [
            simple(
                "Count only the outside surfaces. The face where the two solids join is hidden."
            ),
            f"Slant height of the cone = √({radius}² + {cone_h}²) = {slant} cm.",
            f"Cone: πrl = 22/7 × {radius} × {slant} = {_n(cone_area)} cm². Cylinder side: 2πrh = {_n(side_area)} cm².",
            f"Base: πr² = {_n(base)} cm². The joined faces are hidden, so total = {_n(total)} cm².",
        ],
        title="Surface area of a compound solid",
    )


# ------------------------------------------------- frequency distributions


def _classes(rng: random.Random) -> tuple[int, int, list[tuple[int, int]]]:
    width = rng.choice([5, 10, 10, 4, 3, 20])
    start = width * rng.randint(0, 8)
    count = rng.randint(4, 6)
    return (
        width,
        start,
        [(start + i * width, start + (i + 1) * width - 1) for i in range(count)],
    )


def frequency_distributions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    _width, _start, classes = _classes(rng)
    low, high = rng.choice(classes)

    if kind == 0:
        mark = Fraction(low + high, 2)
        return Problem(
            f"What is the class mark (mid-point) of the class {low}-{high}?",
            dstr(mark),
            [
                simple("The class mark is the middle of the class."),
                "Class mark = (lower limit + upper limit) ÷ 2.",
                f"({low} + {high}) ÷ 2 = {dstr(mark)}.",
            ],
            title="Class marks",
        )

    if kind == 1:
        if rng.random() < 0.5:
            return Problem(
                f"Marks are recorded as whole numbers. What are the class boundaries of the class {low}-{high}?",
                f"{dstr(Fraction(2 * low - 1, 2))} and {dstr(Fraction(2 * high + 1, 2))}",
                [
                    simple(
                        "Class boundaries close the gaps between classes, halfway between one class and the next."
                    ),
                    "Boundaries lie halfway between neighbouring classes.",
                    f"{low} - 0.5 and {high} + 0.5.",
                ],
                distractors=[
                    f"{low} and {high}",
                    f"{low} and {high + 1}",
                    f"{low - 1} and {high + 1}",
                ],
                title="Class boundaries",
            )
        return Problem(
            f"Ages are recorded in whole years. What is the class width of the class {low}-{high}?",
            high - low + 1,
            [
                simple(
                    "Class width = upper boundary - lower boundary. Find the boundaries first."
                ),
                f"Boundaries: {dstr(Fraction(2 * low - 1, 2))} and {dstr(Fraction(2 * high + 1, 2))}.",
                f"Width = {dstr(Fraction(2 * high + 1, 2))} - {dstr(Fraction(2 * low - 1, 2))} = {high - low + 1}.",
            ],
            title="Class width",
        )

    freqs = [r(2, 20) for _ in classes]
    table = ", ".join(
        f"{a}-{b} ({f})" for (a, b), f in zip(classes, freqs, strict=True)
    )

    if kind == 2:
        cut = r(1, len(classes) - 2)
        above = sum(freqs[cut:])
        unit = rng.choice(["marks", "kg", "cm"])
        return Problem(
            f"Results ({unit}, recorded to the nearest whole number): {table}. How many are {classes[cut][0]} {unit} or more?",
            above,
            [
                simple(
                    "Read the question carefully to see which classes count, then add their frequencies."
                ),
                f"Add the frequencies of the classes from {classes[cut][0]}-{classes[cut][1]} upwards.",
                f"{' + '.join(map(str, freqs[cut:]))} = {above}.",
            ],
            title="Reading a frequency table",
        )

    if kind == 3:
        top = max(freqs)
        modal = [c for c, f in zip(classes, freqs, strict=True) if f == top]
        if len(modal) > 1:
            freqs[freqs.index(top)] += 1
            top = max(freqs)
            modal = [c for c, f in zip(classes, freqs, strict=True) if f == top]
            table = ", ".join(
                f"{a}-{b} ({f})" for (a, b), f in zip(classes, freqs, strict=True)
            )
        if rng.random() < 0.5:
            answer = f"{modal[0][0]}-{modal[0][1]}"
            return Problem(
                f"Marks: {table}. What is the modal class?",
                answer,
                [
                    simple(
                        "Frequency means how many. The modal class is the class with the most."
                    ),
                    "The modal class has the highest frequency.",
                    f"The highest frequency is {top}, in class {answer}.",
                ],
                distractors=[f"{a}-{b}" for a, b in classes if f"{a}-{b}" != answer],
                title="Modal class",
            )
        total = sum(freqs)
        return Problem(
            f"Marks: {table}. What is the total frequency?",
            total,
            [
                simple(
                    "The total frequency is how many values there are altogether. Add up the frequency column."
                ),
                f"{' + '.join(map(str, freqs))} = {total}.",
            ],
            title="Total frequency",
        )

    widths = rng.sample([2, 4, 5, 10, 15, 20], 2)
    w = rng.choice(widths)
    density = r(1, 12)
    if rng.random() < 0.5:
        return Problem(
            f"In a histogram with unequal class widths, a class of width {w} has frequency {w * density}. "
            "What is the height of its bar (frequency density)?",
            density,
            [
                simple(
                    "When class widths are different, bar heights show frequency density, so that the area of each bar shows the frequency."
                ),
                "Frequency density = frequency ÷ class width.",
                f"{w * density} ÷ {w} = {density}.",
            ],
            title="Frequency density",
        )
    return Problem(
        f"In a histogram with unequal class widths, the bar for a class of width {w} has height (frequency density) {density}. "
        "What is the frequency of that class?",
        w * density,
        [
            simple(
                "In a histogram, the area of a bar shows the frequency: area = height × width."
            ),
            "Frequency = frequency density × class width.",
            f"{density} × {w} = {w * density}.",
        ],
        title="Frequency from a histogram",
    )


GENERATORS = {
    "sss1_chords_segments": _wrap(chords_segments, "Chords, arcs and segments"),
    "sss1_sector_to_cone": _wrap(sector_to_cone, "Cones from sectors"),
    "sss1_surface_areas": _wrap(surface_areas, "Surface areas"),
    "sss1_volume_prisms_pyramids": _wrap(volume_prisms_pyramids, "Volumes"),
    "sss1_frustums": _wrap(frustums, "Frustums"),
    "sss1_compound_solids": _wrap(compound_solids, "Compound solids"),
    "sss1_frequency_distributions": _wrap(
        frequency_distributions, "Grouped frequency distributions"
    ),
}
