"""Generated examples and questions: SS3 spheres, the earth as a sphere,
coordinate geometry and trigonometric equations."""

from __future__ import annotations

import random
from fractions import Fraction

from ..qlib import Problem, commas, dec, dstr, frac, linear, simple
from .sss2_geometry_trig import _tidy, _trig, _wrap

PI = Fraction(22, 7)
PI_314 = Fraction(314, 100)
R_EARTH = 6400


def _n(v) -> str:
    v = Fraction(v)
    return (
        commas(int(v)) if v.denominator == 1 else commas(int(v)) + dstr(v - int(v))[1:]
    )


def _distinct(answer: str, options) -> list[str]:
    out = []
    for o in options:
        if o != answer and o not in out:
            out.append(o)
    return out[:3]


def _p(v) -> str:
    return f"({v})" if str(v).startswith("-") else str(v)


# ------------------------------------------------------------------ spheres


def sphere_surface_area(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    radius = 7 * r(1, 6) if rng.random() < 0.7 else Fraction(7 * (2 * r(0, 3) + 1), 2)
    rt = dstr(radius)

    if kind == 0:
        area = 4 * PI * radius**2
        return Problem(
            f"What is the surface area of a sphere of radius {rt} cm, in cm²? (π = 22/7)",
            area,
            [
                simple(
                    "The surface area of a sphere is 4 times the area of a circle with the same radius."
                ),
                "Surface area = 4πr².",
                f"4 × 22/7 × {rt}² = {_n(area)} cm².",
            ],
            title="Surface area of a sphere",
        )

    if kind == 1:
        area = 3 * PI * radius**2
        return Problem(
            f"What is the total surface area of a solid hemisphere of radius {rt} cm, in cm²? (π = 22/7)",
            area,
            [
                simple(
                    "A solid hemisphere has a curved part (half a sphere) and a flat circle on top."
                ),
                "Curved surface = 2πr² and the flat face = πr², so the total is 3πr².",
                f"3 × 22/7 × {rt}² = {_n(area)} cm².",
            ],
            title="Surface area of a hemisphere",
        )

    if kind == 2:
        area = 4 * PI * radius**2
        return Problem(
            f"A sphere has surface area {_n(area)} cm². What is its radius, in cm? (π = 22/7)",
            radius,
            [
                simple(
                    "Go backwards: divide the area by 4π to get r², then take the square root."
                ),
                "4πr² = area, so r² = area ÷ 4π.",
                f"r² = {_n(area)} ÷ (4 × 22/7) = {_n(radius**2)}, so r = {rt} cm.",
            ],
            title="Radius from surface area",
        )

    area = 2 * PI * radius**2
    if rng.random() < 0.5:
        return Problem(
            f"An open hemispherical bowl has radius {rt} cm. What is the area of its outer curved surface, in cm²? (π = 22/7)",
            area,
            [
                simple(
                    "The curved part of a hemisphere is half of a sphere's surface, 4πr² ÷ 2."
                ),
                "Curved surface of a hemisphere = 2πr².",
                f"2 × 22/7 × {rt}² = {_n(area)} cm².",
            ],
            title="Curved surface of a hemisphere",
        )
    radius = 7 * r(1, 6)
    area = 2 * PI * radius**2
    rate = r(2, 30) * 50
    cost = area * rate
    return Problem(
        f"The outside of a hemispherical dome of radius {radius} m is painted at ₦{commas(rate)} per m². What does it cost, in naira? (π = 22/7)",
        cost,
        [
            simple(
                "A dome is a hemisphere with no flat face, so only the curved surface is painted."
            ),
            f"Curved surface = 2πr² = 2 × 22/7 × {radius}² = {_n(area)} m².",
            f"Cost = {_n(area)} × {commas(rate)} = ₦{_n(cost)}.",
        ],
        title="Painting a dome",
    )


def sphere_volume(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.5:
            radius = 3 * r(1, 5)
            vol = Fraction(4, 3) * PI_314 * radius**3
            return Problem(
                f"What is the volume of a sphere of radius {radius} cm, in cm³? (π = 3.14)",
                vol,
                [
                    simple("The volume of a sphere uses r³, which means r × r × r."),
                    "Volume = (4/3)πr³.",
                    f"4/3 × 3.14 × {radius}³ = {_n(vol)} cm³.",
                ],
                title="Volume of a sphere",
            )
        radius = 21 * r(1, 2) if rng.random() < 0.4 else Fraction(21, 2) * r(1, 2)
        vol = Fraction(4, 3) * PI * radius**3
        return Problem(
            f"What is the volume of a sphere of radius {dstr(radius)} cm, in cm³? (π = 22/7)",
            vol,
            [
                simple("The volume of a sphere uses r³, which means r × r × r."),
                "Volume = (4/3)πr³.",
                f"4/3 × 22/7 × {dstr(radius)}³ = {_n(vol)} cm³.",
            ],
            title="Volume of a sphere",
        )

    if kind == 1:
        if rng.random() < 0.6:
            radius = 3 * r(1, 10)
            vol = Fraction(2, 3) * PI_314 * radius**3
            return Problem(
                f"What is the volume of a hemisphere of radius {radius} cm, in cm³? (π = 3.14)",
                vol,
                [
                    simple(
                        "A hemisphere is half a sphere, so its volume is half of (4/3)πr³."
                    ),
                    "Volume of a hemisphere = (2/3)πr³.",
                    f"2/3 × 3.14 × {radius}³ = {_n(vol)} cm³.",
                ],
                title="Volume of a hemisphere",
            )
        radius = rng.choice([7, 14, 21, 28, 35, 42])
        vol = Fraction(4, 3) * PI * radius**3
        if vol.denominator != 1:
            radius = 21
            vol = Fraction(4, 3) * PI * radius**3
        return Problem(
            f"A sphere has volume {_n(vol)} cm³. What is its radius, in cm? (π = 22/7)",
            radius,
            [
                simple(
                    "Go backwards: rearrange the volume formula to get r³, then find the cube root."
                ),
                "(4/3)πr³ = volume, so r³ = volume × 3 ÷ (4π).",
                f"r³ = {_n(vol)} × 3 ÷ (4 × 22/7) = {radius**3}, so r = {radius} cm.",
            ],
            title="Radius from volume",
        )

    if kind == 2:
        outer = 3 * r(2, 5)
        inner = 3 * r(1, outer // 3 - 1)
        vol = Fraction(4, 3) * PI_314 * (outer**3 - inner**3)
        return Problem(
            f"A hollow ball has outer radius {outer} cm and inner radius {inner} cm. What volume of material is it made of, in cm³? (π = 3.14)",
            vol,
            [
                simple(
                    "A hollow ball is the big ball with the empty middle taken away."
                ),
                "Material = outer volume - inner volume = (4/3)π(R³ - r³).",
                f"4/3 × 3.14 × ({outer}³ - {inner}³) = 4/3 × 3.14 × {outer**3 - inner**3} = {_n(vol)} cm³.",
            ],
            title="Hollow spheres",
        )

    small = r(1, 4)
    k = r(2, 5)
    big = small * k
    if rng.random() < 0.5:
        return Problem(
            f"A solid sphere of radius {big} cm is melted and recast into spheres of radius {small} cm. How many spheres are made?",
            k**3,
            [
                simple(
                    "Melting does not lose any metal, so the volume stays the same."
                ),
                "The volume is unchanged, and (4/3)π cancels.",
                f"Number = ({big} ÷ {small})³ = {k}³ = {k**3}.",
            ],
            title="Melting and recasting",
        )
    n = k**3
    return Problem(
        f"{n} identical lead balls of radius {small} cm are melted into one solid sphere. What is its radius, in cm?",
        big,
        [
            simple("Melting does not lose any metal, so the volume stays the same."),
            "The total volume is unchanged: R³ = n × r³.",
            f"R³ = {n} × {small}³ = {n * small**3}, so R = {big} cm.",
        ],
        title="Melting and recasting",
    )


# ------------------------------------------------------- earth as a sphere


def _lat(v: int) -> str:
    return "0°" if v == 0 else f"{abs(v)}°{'N' if v > 0 else 'S'}"


def _long(v: int) -> str:
    return "0°" if v == 0 else f"{abs(v)}°{'E' if v > 0 else 'W'}"


def earth_latitude_longitude(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b = r(-80, 80), r(-80, 80)
        while a == b or a == 0 or b == 0:
            a, b = r(-80, 80), r(-80, 80)
        diff = abs(a - b)
        return Problem(
            f"What is the difference in latitude between {_lat(a)} and {_lat(b)}, in degrees?",
            diff,
            [
                simple("Latitude is measured north or south of the equator."),
                "Same hemisphere: subtract. Opposite hemispheres: add.",
                f"Opposite hemispheres: {abs(a)} + {abs(b)} = {diff}°."
                if (a > 0) != (b > 0)
                else f"Same hemisphere: {max(abs(a), abs(b))} - {min(abs(a), abs(b))} = {diff}°.",
            ],
            title="Difference in latitude",
        )

    if kind == 1:
        a, b = r(-170, 170), r(-170, 170)
        while a == b or a == 0 or b == 0 or abs(a - b) > 180:
            a, b = r(-170, 170), r(-170, 170)
        diff = abs(a - b)
        opp = (a > 0) != (b > 0)
        return Problem(
            f"What is the difference in longitude between {_long(a)} and {_long(b)}, in degrees?",
            diff,
            [
                simple("Longitude is measured east or west of the Greenwich meridian."),
                "Same side of Greenwich: subtract. Opposite sides: add.",
                f"{abs(a)} + {abs(b)} = {diff}°."
                if opp
                else f"{max(abs(a), abs(b))} - {min(abs(a), abs(b))} = {diff}°.",
            ],
            title="Difference in longitude",
        )

    if kind == 2:
        theta = rng.choice([60, 20, 30, 35, 40, 45, 50, 55, 65, 70, 75])
        hemi = rng.choice(["N", "S"])
        c = Fraction(1, 2) if theta == 60 else _trig("cos", theta)
        radius = R_EARTH * c
        answer = int(radius) if radius.denominator == 1 else int(dec(radius, 0))
        return Problem(
            f"Taking R = 6400 km and cos {theta}° = {dstr(c)}, what is the radius of the parallel of latitude {theta}°{hemi}, to the nearest km?",
            answer,
            [
                simple(
                    "A parallel of latitude is a small circle. The further from the equator, the smaller it is."
                ),
                "Radius of a parallel = R cos θ.",
                f"6400 × {dstr(c)} = {_n(radius)} ≈ {commas(answer)} km."
                if radius.denominator != 1
                else f"6400 × {dstr(c)} = {commas(answer)} km.",
            ],
            title="Radius of a parallel of latitude",
        )

    lat, lon = r(-75, 75), r(-170, 170)
    while lat == 0 or lon == 0:
        lat, lon = r(-75, 75), r(-170, 170)
    opp_long = lon - 180 if lon > 0 else lon + 180
    answer = f"({_lat(-lat)}, {_long(opp_long)})"
    return Problem(
        f"A point P is at ({_lat(lat)}, {_long(lon)}). Which point on the earth is diametrically opposite P?",
        answer,
        [
            simple(
                "The point straight through the centre of the earth is on the other side of both the equator and the Greenwich meridian."
            ),
            "The opposite point has the same latitude in the other hemisphere,",
            f"and its longitude differs by 180°: {abs(lon)}°{'E' if lon > 0 else 'W'} becomes {abs(opp_long)}°{'E' if opp_long > 0 else 'W'}. So it is {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                f"({_lat(-lat)}, {_long(lon)})",
                f"({_lat(lat)}, {_long(opp_long)})",
                f"({_lat(-lat)}, {_long(-lon)})",
                f"({_lat(lat)}, {_long(-lon)})",
            ],
        ),
        title="The opposite point",
    )


def _arc(theta: int, radius: Fraction) -> Fraction:
    return Fraction(theta, 360) * 2 * PI * radius


def distance_along_meridian(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b = r(-70, 70), r(-70, 70)
        while a == b or 0 in (a, b):
            a, b = r(-70, 70), r(-70, 70)
        diff = abs(a - b)
        return Problem(
            f"Two towns on the same meridian have latitudes {_lat(a)} and {_lat(b)}. What is the distance between them along the meridian, in nautical miles?",
            60 * diff,
            [
                simple("Along a meridian, each 1° of latitude is 60 nautical miles."),
                f"Difference in latitude = {diff}°.",
                f"1° along a meridian is 60 nautical miles: 60 × {diff} = {commas(60 * diff)} nm.",
            ],
            title="Distance in nautical miles",
        )

    if kind == 1:
        a, b = r(-70, 70), r(-70, 70)
        while a == b or 0 in (a, b):
            a, b = r(-70, 70), r(-70, 70)
        lon = r(-170, 170) or 5
        diff = abs(a - b)
        dist = _arc(diff, R_EARTH)
        answer = int(dec(dist, 0))
        return Problem(
            f"A is at ({_lat(a)}, {_long(lon)}) and B is at ({_lat(b)}, {_long(lon)}). Taking R = 6400 km and π = 22/7, find AB along the meridian to the nearest km.",
            answer,
            [
                simple(
                    "A meridian is a great circle of radius R, so the distance is a fraction θ/360 of 2πR."
                ),
                f"Difference in latitude = {diff}°.",
                f"AB = {diff}/360 × 2 × 22/7 × 6400 = {_n(dist) if dist.denominator in (1, 2, 4, 5) else dec(dist, 2) + '…'} ≈ {commas(answer)} km.",
            ],
            title="Distance in kilometres",
        )

    if kind == 2:
        start = r(-40, 40)
        while start == 0:
            start = r(-40, 40)
        north = rng.random() < 0.5
        move = r(5, 40)
        end = start + move if north else start - move
        if end == 0 or abs(end) > 80:
            return distance_along_meridian(rng, level)
        answer = _lat(end)
        return Problem(
            f"A ship sails due {'north' if north else 'south'} along a meridian for {commas(60 * move)} nautical miles, starting from {_lat(start)}. What is its new latitude?",
            answer,
            [
                simple("Each 60 nautical miles along a meridian is 1° of latitude."),
                f"{commas(60 * move)} ÷ 60 = {move}° of latitude.",
                f"From {_lat(start)}, moving {move}° {'north' if north else 'south'} gives {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _lat(start - move if north else start + move),
                    _lat(-end),
                    _lat(end + (10 if end > 0 else -10)),
                    _lat(-(start - move if north else start + move)),
                ],
            ),
            title="Finding a new latitude",
        )

    diff = rng.choice([9, 18, 27, 36, 45, 63, 72, 90])
    dist = _arc(diff, R_EARTH)
    shown = int(dec(dist, 0))
    return Problem(
        f"Two places on the same meridian are {commas(shown)} km apart, measured along the meridian. Taking R = 6400 km and π = 22/7, what is their difference in latitude, in degrees, to the nearest degree?",
        diff,
        [
            simple(
                "Go backwards: rearrange the arc length formula to find the angle θ."
            ),
            "θ/360 × 2πR = distance, so θ = distance × 360 ÷ (2πR).",
            f"θ = {commas(shown)} × 360 ÷ (2 × 22/7 × 6400) ≈ {diff}°.",
        ],
        title="Latitude from a distance",
    )


def distance_along_parallel(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        diff = r(5, 120)
        a = r(-170, 170)
        b = a + diff if a + diff <= 180 else a - diff
        return Problem(
            f"Two places on the equator are at {_long(a)} and {_long(b)}. What is the distance between them, in nautical miles?",
            60 * diff,
            [
                simple(
                    "The equator is a great circle, so each 1° of longitude is 60 nautical miles."
                ),
                f"Difference in longitude = {diff}°.",
                f"On the equator, 1° = 60 nm: 60 × {diff} = {commas(60 * diff)} nm.",
            ],
            title="Along the equator",
        )

    if kind == 1:
        a, b = r(5, 90), r(5, 90)
        lat = rng.choice([60, -60])
        diff = a + b
        dist = 60 * diff * Fraction(1, 2)
        return Problem(
            f"P is at ({_lat(lat)}, {a}°E) and Q is at ({_lat(lat)}, {b}°W). Find PQ along the parallel in nautical miles. (cos 60° = 0.5)",
            dist,
            [
                simple(
                    "On a parallel of latitude θ, each 1° of longitude is 60 cos θ nautical miles, because the circle is smaller."
                ),
                f"Difference in longitude = {a} + {b} = {diff}°.",
                f"PQ = 60 × {diff} × cos 60° = 60 × {diff} × 0.5 = {_n(dist)} nm.",
            ],
            title="Along a parallel, in nautical miles",
        )

    theta = rng.choice([60, 30, 40, 45, 50, 20])
    c = Fraction(1, 2) if theta == 60 else _trig("cos", theta)
    diff = rng.choice([10, 15, 20, 30, 36, 40, 45, 60, 72, 90, 120])
    dist = Fraction(diff, 360) * 2 * PI * R_EARTH * c
    answer = int(dec(dist, 0))
    hemi = rng.choice(["N", "S"])
    if kind == 2:
        return Problem(
            f"Two towns on latitude {theta}°{hemi} differ in longitude by {diff}°. Taking R = 6400 km, π = 22/7 and cos {theta}° = {dstr(c)}, find the distance along the parallel to the nearest km.",
            answer,
            [
                simple("A parallel of latitude α is a small circle of radius R cos α."),
                "Distance = θ/360 × 2πR cos α, where θ is the longitude difference and α the latitude.",
                f"{diff}/360 × 2 × 22/7 × 6400 × {dstr(c)} ≈ {commas(answer)} km.",
            ],
            title="Along a parallel, in kilometres",
        )
    a = r(5, diff - 5) if diff > 10 else 5
    b = diff - a
    return Problem(
        f"X is at ({theta}°{hemi}, {a}°W) and Y is at ({theta}°{hemi}, {b}°E). Taking R = 6400 km, π = 22/7 and cos {theta}° = {dstr(c)}, find XY along the parallel to the nearest km.",
        answer,
        [
            simple("A parallel of latitude α is a small circle of radius R cos α."),
            f"Difference in longitude = {a} + {b} = {diff}°.",
            f"XY = {diff}/360 × 2 × 22/7 × 6400 × {dstr(c)} ≈ {commas(answer)} km.",
        ],
        title="Along a parallel, in kilometres",
    )


def _clock(minutes: int) -> str:
    minutes %= 24 * 60
    if minutes == 12 * 60:
        return "12 noon"
    if minutes == 0:
        return "12 midnight"
    h, m = divmod(minutes, 60)
    suffix = "a.m." if h < 12 else "p.m."
    h12 = h % 12 or 12
    return f"{h12}{':' + format(m, '02d') if m else ''} {suffix}"


def _day(minutes: int) -> str:
    if minutes >= 24 * 60:
        return " the next day"
    if minutes < 0:
        return " the day before"
    return ""


def longitude_time(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        diff = r(2, 150)
        mins = 4 * diff
        h, m = divmod(mins, 60)
        if rng.random() < 0.5:
            return Problem(
                f"Two places differ in longitude by {diff}°. What is the difference in their local times, in minutes?",
                mins,
                [
                    simple(
                        "The earth turns 360° in 24 hours, which is 1° every 4 minutes."
                    ),
                    "Each 1° of longitude is 4 minutes of time (360° in 24 hours).",
                    f"4 × {diff} = {mins} minutes.",
                ],
                title="Time from longitude",
            )
        if m:
            return longitude_time(rng, level)
        return Problem(
            f"Two places differ in longitude by {diff}°. What is the difference in their local times, in hours?",
            h,
            [
                simple("The earth turns 360° in 24 hours, which is 15° every hour."),
                "Each 15° of longitude is 1 hour.",
                f"{diff} ÷ 15 = {h} hours.",
            ],
            title="Time from longitude",
        )

    if kind in (1, 2):
        if kind == 1:
            a, base = 0, 12 * 60
            b = rng.choice([-1, 1]) * 15 * r(1, 11)
            if rng.random() < 0.5:
                b = rng.choice([-1, 1]) * r(1, 170)
            place_a = "Greenwich (0°)"
        else:
            a = rng.choice([-1, 1]) * r(5, 120)
            b = rng.choice([-1, 1]) * r(5, 120)
            while a == b:
                b = rng.choice([-1, 1]) * r(5, 120)
            base = 60 * r(1, 23)
            place_a = f"a town on {_long(a)}"
        shift = 4 * (b - a)
        answer = _clock(base + shift)
        return Problem(
            f"It is {_clock(base)} at {place_a}. What is the local time at a town on {_long(b)}?",
            answer,
            [
                simple(
                    "Places further east are ahead in time. Each 1° of longitude is 4 minutes."
                ),
                f"Difference in longitude = {abs(b - a)}°, so the time difference is 4 × {abs(b - a)} = {abs(shift)} minutes.",
                f"{_long(b)} is {'east' if b > a else 'west'} of {_long(a)}, so its time is {abs(shift)} minutes {'ahead' if b > a else 'behind'}: it is {answer}{_day(base + shift)} there.",
            ],
            distractors=_distinct(
                answer,
                [
                    _clock(base - shift),
                    _clock(base + shift + 60),
                    _clock(base + shift // 4 * 1) if shift else _clock(base + 60),
                    _clock(base - shift + 60),
                ],
            ),
            title="Local time",
        )

    mins = 4 * r(3, 150)
    h, m = divmod(mins, 60)
    text = (
        (f"{h} hour{'s' if h != 1 else ''}" if h else "")
        + (" " if h and m else "")
        + (f"{m} minutes" if m else "")
    )
    return Problem(
        f"Two places have a local time difference of {text}. What is their difference in longitude, in degrees?",
        mins // 4,
        [
            simple(
                "Each 4 minutes of time is 1° of longitude. Change the time to minutes first."
            ),
            f"{text} = {mins} minutes.",
            f"Each degree is 4 minutes: {mins} ÷ 4 = {mins // 4}°.",
        ],
        title="Longitude from time",
    )


# -------------------------------------------------------- coordinate geometry

TRIPLES = [
    (3, 4, 5),
    (6, 8, 10),
    (5, 12, 13),
    (8, 15, 17),
    (9, 12, 15),
    (7, 24, 25),
    (12, 16, 20),
]


def _pt(x, y) -> str:
    return f"({dstr(Fraction(x))}, {dstr(Fraction(y))})"


def distance_midpoint(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    x1, y1 = r(-6, 6), r(-6, 6)

    if kind == 0:
        dx, dy, d = rng.choice(TRIPLES)
        if rng.random() < 0.5:
            dx, dy = dy, dx
        x2, y2 = x1 + rng.choice([-1, 1]) * dx, y1 + rng.choice([-1, 1]) * dy
        return Problem(
            f"What is the distance between {_pt(x1, y1)} and {_pt(x2, y2)}?",
            d,
            [
                simple(
                    "The changes in x and y make a right-angled triangle. Use Pythagoras."
                ),
                "Distance = √((x₂ - x₁)² + (y₂ - y₁)²).",
                f"√({x2 - x1}² + {y2 - y1}²) = √{dx * dx + dy * dy} = {d}.".replace(
                    f"√({x2 - x1}²",
                    f"√(({x2 - x1})²" if x2 - x1 < 0 else f"√({x2 - x1}²",
                ).replace(
                    f" + {y2 - y1}²",
                    f" + ({y2 - y1})²" if y2 - y1 < 0 else f" + {y2 - y1}²",
                ),
            ],
            title="Distance between two points",
        )

    x2, y2 = r(-8, 8), r(-8, 8)
    while (x2, y2) == (x1, y1):
        x2, y2 = r(-8, 8), r(-8, 8)

    if kind == 1:
        mx, my = Fraction(x1 + x2, 2), Fraction(y1 + y2, 2)
        answer = _pt(mx, my)
        return Problem(
            f"What is the mid-point of the line joining {_pt(x1, y1)} and {_pt(x2, y2)}?",
            answer,
            [
                simple(
                    "The mid-point is halfway: add the x's and halve, add the y's and halve."
                ),
                "Mid-point = ((x₁ + x₂)/2, (y₁ + y₂)/2).",
                f"(({x1} + {_p(x2)})/2, ({y1} + {_p(y2)})/2) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _pt(x2 - x1, y2 - y1),
                    _pt(Fraction(x2 - x1, 2), Fraction(y2 - y1, 2)),
                    _pt(x1 + x2, y1 + y2),
                    _pt(my, mx),
                ],
            ),
            title="Mid-point",
        )

    if kind == 2:
        mx, my = r(-5, 5), r(-5, 5)
        qx, qy = 2 * mx - x1, 2 * my - y1
        answer = _pt(qx, qy)
        return Problem(
            f"M{_pt(mx, my)} is the mid-point of PQ and P is {_pt(x1, y1)}. What is Q?",
            answer,
            [
                simple("Q is as far past the mid-point M as P is before it."),
                "Q = 2M - P, coordinate by coordinate.",
                f"Q = (2 × {_p(mx)} - {_p(x1)}, 2 × {_p(my)} - {_p(y1)}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _pt(Fraction(mx + x1, 2), Fraction(my + y1, 2)),
                    _pt(mx - x1, my - y1),
                    _pt(x1 - 2 * mx, y1 - 2 * my),
                    _pt(2 * mx + x1, 2 * my + y1),
                ],
            ),
            title="Finding an end point",
        )

    dx, dy, d = rng.choice(TRIPLES)
    if rng.random() < 0.5:
        dx, dy = dy, dx
    x2 = x1 + dx
    k = y1 + dy
    other = y1 - dy
    return Problem(
        f"The distance from ({x2}, k) to {_pt(x1, y1)} is {d} and k > {y1}. What is k?",
        k,
        [
            simple("Use the distance formula, then solve for the unknown."),
            f"({x2} - {_p(x1)})² + (k - {_p(y1)})² = {d}², so (k - {_p(y1)})² = {d * d} - {dx * dx} = {dy * dy}.",
            f"k - {_p(y1)} = ±{dy}, so k = {k} or {other}. Since k > {y1}, k = {k}.",
        ],
        title="An unknown coordinate",
    )


def _line(m: Fraction, c: Fraction) -> str:
    """y = mx + c with fractional m and c written as fractions."""

    def term(v: Fraction, letter: str, first: bool) -> str:
        if v == 0:
            return ""
        sign = "-" if v < 0 else "+"
        size = abs(v)
        if letter:
            body = (
                letter
                if size == 1
                else f"{frac(size)}{letter}"
                if size.denominator == 1
                else f"{'' if size.numerator == 1 else size.numerator}{letter}/{size.denominator}"
            )
        else:
            body = frac(size)
        if first:
            return ("-" if v < 0 else "") + body
        return f" {sign} {body}"

    m, c = Fraction(m), Fraction(c)
    text = term(m, "x", True) + term(c, "", m == 0)
    return "y = " + (text or "0")


def line_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        b = rng.choice([v for v in range(-6, 7) if v])
        c0 = r(-8, 8)
        cc = b * c0
        a = rng.choice([v for v in range(-6, 7) if v])
        return Problem(
            f"What is the y-intercept of {linear([(a, 'x'), (b, 'y')])} = {cc}?",
            c0,
            [
                simple(
                    "The y-intercept is where the line crosses the y-axis; the x-intercept is where it crosses the x-axis."
                ),
                "The y-intercept is where x = 0.",
                f"{linear([(b, 'y')])} = {cc}, so y = {c0}.",
            ],
            title="Intercepts",
        )

    if kind == 1:
        a = rng.choice([v for v in range(-9, 10) if v])
        b = rng.choice([v for v in range(-9, 10) if v not in (0,)])
        c = r(-9, 9)
        m = Fraction(-a, b)
        return Problem(
            f"What is the gradient of {linear([(a, 'x'), (b, 'y'), (c, '')])} = 0? Give a fraction or whole number.",
            frac(m),
            [
                simple(
                    "Make y the subject. Then the number in front of x is the gradient."
                ),
                f"Make y the subject: {linear([(b, 'y')])} = {linear([(-a, 'x'), (-c, '')])}.",
                f"Gradient = -(coefficient of x) ÷ (coefficient of y) = {-a}/{_p(b)}"
                + ("." if f"{-a}/{b}" == frac(m) else f" = {frac(m)}."),
            ],
            title="Gradient from ax + by + c = 0",
        )

    x0, y0 = r(-5, 5), r(-6, 6)
    m = Fraction(rng.choice([v for v in range(-4, 5) if v]))
    c_given = r(-6, 6)

    if kind == 2:
        c = y0 - m * x0
        answer = _line(m, c)
        given = _line(m, c_given)
        if given == answer:
            return line_equations(rng, level)
        return Problem(
            f"Which is the equation of the line through {_pt(x0, y0)} parallel to {given}?",
            answer,
            [
                simple("Parallel lines never meet, so they have the same steepness."),
                f"Parallel lines have equal gradients: m = {frac(m)}.",
                f"{y0} = {frac(m)} × {_p(x0)} + c, so c = {frac(c)}: {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    given,
                    _line(-1 / m, y0 + x0 / m),
                    _line(m, y0 + m * x0),
                    _line(m, y0),
                ],
            ),
            title="Parallel lines",
        )

    perp = -1 / m
    c = y0 - perp * x0
    answer = _line(perp, c)
    return Problem(
        f"Which line is perpendicular to {_line(m, c_given)} and passes through {_pt(x0, y0)}?",
        answer,
        [
            simple(
                "Perpendicular lines meet at a right angle. Flip the gradient and change its sign."
            ),
            f"Perpendicular gradients multiply to -1: m = -1 ÷ {_p(frac(m))} = {frac(perp)}.",
            f"{y0} = {frac(perp)} × {_p(x0)} + c, so c = {frac(c)}: {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                _line(m, y0 - m * x0),
                _line(-perp, y0 + perp * x0),
                _line(1 / m, y0 - x0 / m),
                _line(perp, y0),
                _line(perp, c_given),
                _line(m, c_given),
            ],
        ),
        title="Perpendicular lines",
    )


def equal_area_parallelograms(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    area = 2 * r(6, 60)

    if kind == 0:
        name = rng.choice(["ABCD", "PQRS", "KLMN", "WXYZ"])
        a, b, c, d = name
        point = rng.choice("EFGHT")
        return Problem(
            f"{name} is a parallelogram of area {area} cm². {point} is a point on {d}{c}. What is the area of triangle {a}{b}{point}, in cm²?",
            area // 2,
            [
                simple(
                    "A triangle on the same base and between the same parallels as a parallelogram has half its area."
                ),
                f"Triangle {a}{b}{point} and the parallelogram share base {a}{b} and lie between the same parallels.",
                f"So the triangle has half the area: {area} ÷ 2 = {area // 2} cm².",
            ],
            title="Triangle and parallelogram",
        )

    if kind == 1:
        return _two_parallelograms(area)

    if kind == 2:
        p, q, s, t = rng.choice(["PQRS", "ABCD", "LMNK", "EFGH"])
        return Problem(
            f"Triangles {p}{q}{s} and {p}{q}{t} lie on the same base {p}{q}, with {s}{t} parallel to {p}{q}. Triangle {p}{q}{s} has area {area // 2} cm². What is the area of triangle {p}{q}{t}, in cm²?",
            area // 2,
            [
                simple(
                    "Between the same parallels means the same height. Same base and same height give the same area."
                ),
                "Triangles on the same base and between the same parallels are equal in area.",
                f"So triangle {p}{q}{t} also has area {area // 2} cm².",
            ],
            title="Triangles between parallels",
        )

    base = r(4, 20)
    height = r(3, 15)
    tri = Fraction(base * height, 2)
    if rng.random() < 0.5:
        return Problem(
            f"A triangle and a parallelogram stand on the same {base} cm base between the same parallels. The triangle's area is {dstr(tri)} cm². What is the distance between the parallels, in cm?",
            height,
            [
                simple(
                    "Between the same parallels means the same height. Find the height from the area."
                ),
                "Triangle area = ½ × base × height.",
                f"{dstr(tri)} = ½ × {base} × h, so h = {height} cm.",
            ],
            title="Height between parallels",
        )
    return Problem(
        f"A triangle and a parallelogram stand on the same {base} cm base between the same parallels. The triangle's area is {dstr(tri)} cm². What is the area of the parallelogram, in cm²?",
        base * height,
        [
            simple(
                "Same base, same parallels: the triangle is half the parallelogram, so the parallelogram is double."
            ),
            "The parallelogram has twice the triangle's area.",
            f"2 × {dstr(tri)} = {base * height} cm².",
        ],
        title="Parallelogram from a triangle",
    )


def _two_parallelograms(area: int) -> Problem:
    return Problem(
        f"Two parallelograms stand on the same base and between the same parallels. One has area {area} cm². What is the area of the other, in cm²?",
        area,
        [
            simple(
                "Between the same parallels means the same height. Same base and same height give the same area."
            ),
            "Parallelograms on the same base and between the same parallels are equal in area.",
            f"So the other also has area {area} cm².",
        ],
        title="Parallelograms between parallels",
    )


# ---------------------------------------------------- trigonometric equations

# (name, value as (rational part, coefficient of √2, coefficient of √3))
EXACT = {
    "sin 30°": (Fraction(1, 2), 0, 0),
    "cos 60°": (Fraction(1, 2), 0, 0),
    "tan 45°": (Fraction(1), 0, 0),
    "sin 60°": (0, 0, Fraction(1, 2)),
    "cos 30°": (0, 0, Fraction(1, 2)),
    "tan 60°": (0, 0, Fraction(1)),
    "tan 30°": (0, 0, Fraction(1, 3)),
    "sin 45°": (0, Fraction(1, 2), 0),
    "cos 45°": (0, Fraction(1, 2), 0),
}


def _product(a, b):
    """Product of two exact values, or None if it is not rational."""

    ra, sa2, sa3 = (Fraction(v) for v in a)
    rb, sb2, sb3 = (Fraction(v) for v in b)
    if ra and rb:
        return ra * rb
    if sa2 and sb2:
        return sa2 * sb2 * 2
    if sa3 and sb3:
        return sa3 * sb3 * 3
    return None


SOLVE = {
    ("sin", "1/2"): (30, 150),
    ("sin", "-1/2"): (210, 330),
    ("cos", "1/2"): (60, 300),
    ("cos", "-1/2"): (120, 240),
    ("tan", "1"): (45, 225),
    ("tan", "-1"): (135, 315),
    ("sin", "√3/2"): (60, 120),
    ("sin", "-√3/2"): (240, 300),
    ("cos", "√3/2"): (30, 330),
    ("cos", "-√3/2"): (150, 210),
    ("tan", "√3"): (60, 240),
    ("tan", "-√3"): (120, 300),
    ("sin", "√2/2"): (45, 135),
    ("cos", "√2/2"): (45, 315),
    ("cos", "-√2/2"): (135, 225),
    ("sin", "-√2/2"): (225, 315),
}


def _roots_text(a: int, b: int) -> str:
    a, b = sorted((a, b))
    return f"x = {a}° or {b}°"


def trig_equations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        names = list(EXACT)
        while True:
            n1, n2 = rng.choice(names), rng.choice(names)
            value = _product(EXACT[n1], EXACT[n2])
            if value is not None:
                break
        k = rng.choice([1, 1, 2, 4])
        value *= k
        expr = (
            f"{'' if k == 1 else str(k) + ' × '}{n1} × {n2}"
            if n1 != n2
            else f"{'' if k == 1 else str(k) + ' '}{n1.split()[0]}² {n1.split()[1]}"
        )
        return Problem(
            f"What is the exact value of {expr}? Give a fraction or whole number.",
            frac(value),
            [
                simple("Put in the exact values, then use the surd rules."),
                f"{n1} = {_exact_text(EXACT[n1])} and {n2} = {_exact_text(EXACT[n2])}.",
                f"{expr} = {'' if k == 1 else str(k) + ' × '}{_exact_text(EXACT[n1])} × {_exact_text(EXACT[n2])} = {frac(value)}.",
            ],
            title="Exact values",
        )

    (fn, val), roots = rng.choice(list(SOLVE.items()))

    if kind == 1:
        answer = _roots_text(*roots)
        return Problem(
            f"Solve {fn} x = {val} for 0° ≤ x ≤ 360°.",
            answer,
            [
                simple(
                    "Find the reference angle first, then use the signs in the four quarters to find every answer."
                ),
                *_solve_steps(fn, val, roots),
            ],
            distractors=_wrong_roots(answer, fn, roots),
            title="Solving trig equations",
        )

    if kind == 2:
        # a·fn x + b = c with a·val + b = c, written with integers where possible
        if val in ("1/2", "-1/2"):
            a = 2 * rng.choice([1, 2, 3])
            b = r(-6, 6)
            c = a * Fraction(val) + b
            eq = f"{_lhs(a, fn, b)} = {frac(c)}"
            step = f"{a} {fn} x = {frac(c - b)}, so {fn} x = {val}."
        elif val in ("1", "-1"):
            a = rng.choice([2, 3, 4])
            b = r(-6, 6)
            c = a * int(val) + b
            eq = f"{_lhs(a, fn, b)} = {c}"
            step = f"{a} {fn} x = {c - b}, so {fn} x = {val}."
        else:
            sign = "-" if val.startswith("-") else ""
            surd = val.lstrip("-")
            if surd == "√3":
                eq = f"{fn} x {'+' if sign else '-'} √3 = 0"
            elif surd == "√3/2":
                eq = f"2 {fn} x {'+' if sign else '-'} √3 = 0"
            else:
                eq = f"2 {fn} x {'+' if sign else '-'} √2 = 0"
            step = f"Rearrange: {fn} x = {val}."
        answer = _roots_text(*roots)
        return Problem(
            f"Solve {eq} for 0° ≤ x ≤ 360°.",
            answer,
            [
                simple("Rearrange to get sin x, cos x or tan x on its own first."),
                step,
                *_solve_steps(fn, val, roots)[1:],
            ],
            distractors=_wrong_roots(answer, fn, roots),
            title="Rearranging first",
        )

    a, b, h = rng.choice(
        [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]
    )
    if rng.random() < 0.5:
        a, b = b, a
    given = rng.choice(["sin", "cos", "tan"])
    ask = rng.choice([v for v in ["sin", "cos", "tan"] if v != given])
    val = {"sin": Fraction(a, h), "cos": Fraction(b, h), "tan": Fraction(a, b)}
    return Problem(
        f"θ is acute and {given} θ = {frac(val[given])}. What is {ask} θ? Give a fraction.",
        frac(val[ask]),
        [
            simple(
                "Draw a right-angled triangle with sides that fit the given ratio, then read off the other ratios."
            ),
            f"Draw a right-angled triangle: opposite {a}, adjacent {b}, hypotenuse {h} (since {a}² + {b}² = {h}²).",
            f"{ask} θ = {frac(val[ask])}.",
        ],
        title="Using a right-angled triangle",
    )


def _lhs(a: int, fn: str, b: int) -> str:
    if b == 0:
        return f"{a} {fn} x"
    return f"{a} {fn} x {'+' if b > 0 else '-'} {abs(b)}"


def _exact_text(v) -> str:
    r_, s2, s3 = (Fraction(x) for x in v)
    if r_:
        return frac(r_)
    if s2:
        return "√2/2"
    return "√3/2" if s3 == Fraction(1, 2) else "√3" if s3 == 1 else "√3/3"


def _solve_steps(fn: str, val: str, roots) -> list[str]:
    neg = val.startswith("-")
    base = {
        "1/2": 30 if fn == "sin" else 60,
        "1": 45,
        "√3/2": 60 if fn == "sin" else 30,
        "√3": 60,
        "√2/2": 45,
    }[val.lstrip("-")]
    quads = {
        ("sin", False): "1st and 2nd",
        ("sin", True): "3rd and 4th",
        ("cos", False): "1st and 4th",
        ("cos", True): "2nd and 3rd",
        ("tan", False): "1st and 3rd",
        ("tan", True): "2nd and 4th",
    }[(fn, neg)]
    return [
        f"The acute angle with {fn} = {val.lstrip('-')} is {base}°.",
        f"{fn} is {'negative' if neg else 'positive'} in the {quads} quadrants, so x = {roots[0]}° or {roots[1]}°.",
    ]


def _wrong_roots(answer: str, fn: str, roots) -> list[str]:
    a, b = roots
    return _distinct(
        answer,
        [
            _roots_text((180 - a) % 360, (180 + a) % 360)
            if fn != "sin"
            else _roots_text(a, 360 - a),
            _roots_text(a, 360 - a) if fn == "sin" else _roots_text(a, (180 - a) % 360),
            f"x = {a}° only",
            _roots_text((a + 90) % 360, (b + 90) % 360),
        ],
    )


GENERATORS = {
    "sss3_sphere_surface_area": _wrap(
        _tidy(sphere_surface_area), "Surface area of a sphere"
    ),
    "sss3_sphere_volume": _wrap(_tidy(sphere_volume), "Volume of a sphere"),
    "sss3_earth_latitude_longitude": _wrap(
        earth_latitude_longitude, "Latitude and longitude"
    ),
    "sss3_distance_along_meridian": _wrap(
        distance_along_meridian, "Distance along a meridian"
    ),
    "sss3_distance_along_parallel": _wrap(
        _tidy(distance_along_parallel), "Distance along a parallel"
    ),
    "sss3_longitude_time": _wrap(longitude_time, "Longitude and time"),
    "sss3_distance_midpoint": _wrap(distance_midpoint, "Distance and mid-point"),
    "sss3_line_equations": _wrap(line_equations, "Equations of lines"),
    "sss3_equal_area_parallelograms": _wrap(
        equal_area_parallelograms, "Areas between parallels"
    ),
    "sss3_trig_equations": _wrap(trig_equations, "Trigonometric equations"),
}
