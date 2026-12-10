"""Generated examples and questions: SS3 vectors and transformations."""

from __future__ import annotations

import random

from ..qlib import Problem, simple
from .sss2_geometry_trig import _wrap

TRIPLES = [
    (3, 4, 5),
    (6, 8, 10),
    (5, 12, 13),
    (8, 15, 17),
    (9, 12, 15),
    (12, 16, 20),
    (7, 24, 25),
]


def _col(x: int, y: int) -> str:
    return f"({x}; {y})"


def _pt(x: int, y: int) -> str:
    return f"({x}, {y})"


def _p(v: int) -> str:
    return f"({v})" if v < 0 else str(v)


def _distinct(answer: str, options) -> list[str]:
    out = []
    for o in options:
        if o != answer and o not in out:
            out.append(o)
    return out[:3]


def _nz(rng: random.Random, lo: int, hi: int) -> int:
    return rng.choice([v for v in range(lo, hi + 1) if v])


def _triple(rng: random.Random) -> tuple[int, int, int]:
    a, b, c = rng.choice(TRIPLES)
    if rng.random() < 0.5:
        a, b = b, a
    return a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c


# ------------------------------------------------------------------ vectors


def vectors_components(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        x, y, m = _triple(rng)
        return Problem(
            f"What is the magnitude of the vector {_col(x, y)}?",
            m,
            [
                simple(
                    "The magnitude is the length of the arrow. The two components make a right-angled triangle, so use Pythagoras."
                ),
                "|(x; y)| = √(x² + y²).",
                f"√({_p(x)}² + {_p(y)}²) = √{x * x + y * y} = {m}.",
            ],
            title="Magnitude of a vector",
        )

    x1, y1 = r(-8, 8), r(-8, 8)
    x2, y2 = r(-8, 8), r(-8, 8)
    while (x1, y1) == (x2, y2) or x1 == x2 or y1 == y2:
        x2, y2 = r(-8, 8), r(-8, 8)
    dx, dy = x2 - x1, y2 - y1

    if kind == 1:
        answer = _col(dx, dy)
        return Problem(
            f"P is {_pt(x1, y1)} and Q is {_pt(x2, y2)}. What is the vector PQ?",
            answer,
            [
                simple(
                    "The vector from P to Q is where you finish minus where you start."
                ),
                "PQ = q - p: subtract the coordinates of P from those of Q.",
                f"PQ = ({x2} - {_p(x1)}; {y2} - {_p(y1)}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [_col(-dx, -dy), _col(x1 + x2, y1 + y2), _col(dy, dx), _col(dx, -dy)],
            ),
            title="The vector between two points",
        )

    if kind == 2:
        if rng.random() < 0.5:
            answer = _pt(x1, y1)
            return Problem(
                f"AB = {_col(dx, dy)} and B is {_pt(x2, y2)}. What is A?",
                answer,
                [
                    simple(
                        "AB tells you how to get from A to B. Go backwards from B to find A."
                    ),
                    "AB = b - a, so a = b - AB.",
                    f"A = ({x2} - {_p(dx)}, {y2} - {_p(dy)}) = {answer}.",
                ],
                distractors=_distinct(
                    answer,
                    [
                        _pt(x2 + dx, y2 + dy),
                        _pt(dx - x2, dy - y2),
                        _pt(x2 - dy, y2 - dx),
                        _pt(-x1, -y1),
                    ],
                ),
                title="Finding a point",
            )
        answer = _pt(x2, y2)
        return Problem(
            f"AB = {_col(dx, dy)} and A is {_pt(x1, y1)}. What is B?",
            answer,
            [
                simple(
                    "AB tells you how to get from A to B. Start at A and add AB to reach B."
                ),
                "AB = b - a, so b = a + AB.",
                f"B = ({x1} + {_p(dx)}, {y1} + {_p(dy)}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _pt(x1 - dx, y1 - dy),
                    _pt(dx - x1, dy - y1),
                    _pt(x1 + dy, y1 + dx),
                    _pt(-x2, -y2),
                ],
            ),
            title="Finding a point",
        )

    dx, dy, m = _triple(rng)
    x1, y1 = r(-6, 6), r(-6, 6)
    x2, y2 = x1 + dx, y1 + dy
    return Problem(
        f"The position vectors of A and B are {_col(x1, y1)} and {_col(x2, y2)}. What is |AB|?",
        m,
        [
            simple(
                "Find the vector AB first (finish minus start), then its length with Pythagoras."
            ),
            f"AB = b - a = ({x2} - {_p(x1)}; {y2} - {_p(y1)}) = {_col(dx, dy)}.",
            f"|AB| = √({_p(dx)}² + {_p(dy)}²) = √{m * m} = {m}.",
        ],
        title="Length from position vectors",
    )


def vector_operations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a = (_nz(rng, -6, 6), _nz(rng, -6, 6))
    b = (_nz(rng, -6, 6), _nz(rng, -6, 6))
    while a == b:
        b = (_nz(rng, -6, 6), _nz(rng, -6, 6))

    if kind == 0:
        if rng.random() < 0.5:
            s = (a[0] + b[0], a[1] + b[1])
            answer = _col(*s)
            return Problem(
                f"a = {_col(*a)} and b = {_col(*b)}. What is a + b?",
                answer,
                [
                    simple(
                        "Add the top numbers together, and add the bottom numbers together."
                    ),
                    "Add the matching components.",
                    f"({a[0]} + {_p(b[0])}; {a[1]} + {_p(b[1])}) = {answer}.",
                ],
                distractors=_distinct(
                    answer,
                    [
                        _col(a[0] - b[0], a[1] - b[1]),
                        _col(a[0] * b[0], a[1] * b[1]),
                        _col(a[0] + b[1], a[1] + b[0]),
                        _col(s[0], -s[1]),
                    ],
                ),
                title="Adding vectors",
            )
        d = (a[0] - b[0], a[1] - b[1])
        answer = _col(*d)
        return Problem(
            f"a = {_col(*a)} and b = {_col(*b)}. What is a - b?",
            answer,
            [
                simple("Take away the top numbers, and take away the bottom numbers."),
                "Subtract the matching components.",
                f"({a[0]} - {_p(b[0])}; {a[1]} - {_p(b[1])}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _col(-d[0], -d[1]),
                    _col(a[0] + b[0], a[1] + b[1]),
                    _col(d[0], -d[1]),
                    _col(a[0] - b[1], a[1] - b[0]),
                ],
            ),
            title="Subtracting vectors",
        )

    if kind == 1:
        m = r(2, 4)
        n = rng.choice([-3, -2, -1, 1, 2, 3])
        s = (m * a[0] + n * b[0], m * a[1] + n * b[1])
        answer = _col(*s)
        expr = f"{m}p {'+' if n > 0 else '-'} {'' if abs(n) == 1 else abs(n)}q"
        return Problem(
            f"p = {_col(*a)} and q = {_col(*b)}. What is {expr}?",
            answer,
            [
                simple(
                    "Multiply each vector by its number first, then add or take away."
                ),
                f"{m}p = {_col(m * a[0], m * a[1])} and {({1: '', -1: '-'}).get(n, n)}q = {_col(n * b[0], n * b[1])}.",
                f"Add the components: {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _col(m * a[0] - n * b[0], m * a[1] - n * b[1]),
                    _col(a[0] + n * b[0], a[1] + n * b[1]),
                    _col(m * a[0] + b[0], m * a[1] + b[1]),
                    _col(s[0], -s[1]),
                ],
            ),
            title="Combining vectors",
        )

    if kind == 2:
        p, q = _nz(rng, -6, 6), _nz(rng, -6, 6)
        k = _nz(rng, -4, 4)
        if abs(k) == 1:
            k = 3
        if rng.random() < 0.5:
            return Problem(
                f"({k * p}; t) is parallel to {_col(p, q)}. What is t?",
                k * q,
                [
                    simple(
                        "Parallel vectors point along the same line, so one is a number times the other."
                    ),
                    f"Parallel vectors are multiples: ({k * p}; t) = k{_col(p, q)}.",
                    f"k = {k * p} ÷ {_p(p)} = {k}, so t = {k} × {_p(q)} = {k * q}.",
                ],
                title="Parallel vectors",
            )
        return Problem(
            f"(t; {k * q}) is parallel to {_col(p, q)}. What is t?",
            k * p,
            [
                simple(
                    "Parallel vectors point along the same line, so one is a number times the other."
                ),
                f"Parallel vectors are multiples: (t; {k * q}) = k{_col(p, q)}.",
                f"k = {k * q} ÷ {_p(q)} = {k}, so t = {k} × {_p(p)} = {k * p}.",
            ],
            title="Parallel vectors",
        )

    tx, ty, mag = _triple(rng)
    m = r(2, 3)
    a = (r(-5, 5), r(-5, 5))
    b = (tx - m * a[0], ty - m * a[1])
    return Problem(
        f"a = {_col(*a)} and b = {_col(*b)}. What is |{m}a + b|?",
        mag,
        [
            simple(
                "Work out the combined vector first, then its length with Pythagoras."
            ),
            f"{m}a + b = {_col(m * a[0], m * a[1])} + {_col(*b)} = {_col(tx, ty)}.",
            f"|{_col(tx, ty)}| = √({_p(tx)}² + {_p(ty)}²) = √{mag * mag} = {mag}.",
        ],
        title="Magnitude of a combination",
    )


# --------------------------------------------------------- transformations

REFLECT = {
    "the x-axis": lambda x, y: (x, -y),
    "the y-axis": lambda x, y: (-x, y),
    "the line y = x": lambda x, y: (y, x),
    "the line y = -x": lambda x, y: (-y, -x),
}

RULES = {
    "the x-axis": "(x, y) → (x, -y)",
    "the y-axis": "(x, y) → (-x, y)",
    "the line y = x": "(x, y) → (y, x)",
    "the line y = -x": "(x, y) → (-y, -x)",
}


def _point(rng: random.Random) -> tuple[int, int]:
    x, y = _nz(rng, -9, 9), _nz(rng, -9, 9)
    while abs(x) == abs(y):
        y = _nz(rng, -9, 9)
    return x, y


def _wrong_images(answer: str, x: int, y: int) -> list[str]:
    return _distinct(
        answer,
        [
            _pt(x, -y),
            _pt(-x, y),
            _pt(y, x),
            _pt(-y, -x),
            _pt(-x, -y),
            _pt(-y, x),
            _pt(y, -x),
        ],
    )


def reflection(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))
    x, y = _point(rng)

    if kind in (0, 1):
        line = rng.choice(
            ["the x-axis", "the y-axis"]
            if kind == 0
            else ["the line y = x", "the line y = -x"]
        )
        ix, iy = REFLECT[line](x, y)
        answer = _pt(ix, iy)
        return Problem(
            f"What is the image of {_pt(x, y)} after reflection in {line}?",
            answer,
            [
                simple(
                    "A reflection flips the point over the mirror line. Use the rule for that line."
                ),
                f"Reflection in {line}: {RULES[line]}.",
                f"{_pt(x, y)} → {answer}.",
            ],
            distractors=_wrong_images(answer, x, y),
            title="Reflection",
        )

    if kind == 2:
        k = _nz(rng, -4, 4)
        while k in (x, y):
            k = _nz(rng, -4, 4)
        if rng.random() < 0.5:
            ix = 2 * k - x
            answer = _pt(ix, y)
            return Problem(
                f"What is the image of {_pt(x, y)} after reflection in the line x = {k}?",
                answer,
                [
                    simple(
                        "The image is the same distance from the mirror line, on the other side."
                    ),
                    f"The point is {abs(x - k)} unit{'s' if abs(x - k) != 1 else ''} {'right' if x > k else 'left'} of x = {k}; the image is the same distance on the other side.",
                    f"x-coordinate = 2 × {_p(k)} - {_p(x)} = {ix}, so the image is {answer}.",
                ],
                distractors=_distinct(
                    answer,
                    [_pt(-x, y), _pt(x, 2 * k - y), _pt(x + k, y), _pt(2 * k + x, y)],
                ),
                title="Reflection in x = k",
            )
        iy = 2 * k - y
        answer = _pt(x, iy)
        return Problem(
            f"What is the image of {_pt(x, y)} after reflection in the line y = {k}?",
            answer,
            [
                simple(
                    "The image is the same distance from the mirror line, on the other side."
                ),
                f"The point is {abs(y - k)} unit{'s' if abs(y - k) != 1 else ''} {'above' if y > k else 'below'} y = {k}; the image is the same distance on the other side.",
                f"y-coordinate = 2 × {_p(k)} - {_p(y)} = {iy}, so the image is {answer}.",
            ],
            distractors=_distinct(
                answer,
                [_pt(x, -y), _pt(2 * k - x, y), _pt(x, y + k), _pt(x, 2 * k + y)],
            ),
            title="Reflection in y = k",
        )

    first, second = rng.sample(list(REFLECT), 2)
    mx, my = REFLECT[first](x, y)
    ix, iy = REFLECT[second](mx, my)
    answer = _pt(ix, iy)
    return Problem(
        f"{_pt(x, y)} is reflected in {first}, and the image is then reflected in {second}. What is the final image?",
        answer,
        [
            simple(
                "Do the first reflection, then reflect that image in the second line."
            ),
            f"Reflection in {first}: {_pt(x, y)} → {_pt(mx, my)}.",
            f"Reflection in {second}: {_pt(mx, my)} → {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                _pt(mx, my),
                _pt(*REFLECT[first](*REFLECT[second](x, y))),
                _pt(*REFLECT[second](x, y)),
                _pt(-ix, -iy),
            ],
        ),
        title="Two reflections",
    )


def _rot(x: int, y: int, angle: int) -> tuple[int, int]:
    """Anticlockwise rotation about the origin."""

    for _ in range((angle // 90) % 4):
        x, y = -y, x
    return x, y


ROT_RULES = {
    90: "(x, y) → (-y, x)",
    180: "(x, y) → (-x, -y)",
    270: "(x, y) → (y, -x)",
}


def _turn(angle: int, clockwise: bool) -> str:
    if angle == 180:
        return "180°"
    return f"90° {'clockwise' if clockwise else 'anticlockwise'}"


def rotation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    x, y = _point(rng)

    if kind in (0, 1, 2):
        if kind == 0:
            clockwise, quarter = False, 180
        elif kind == 1:
            clockwise, quarter = False, 90
        else:
            clockwise, quarter = True, 270
            if rng.random() < 0.5:
                # 270° anticlockwise is the same as 90° clockwise
                ix, iy = _rot(x, y, 270)
                answer = _pt(ix, iy)
                return Problem(
                    f"What is the image of {_pt(x, y)} after a rotation of 270° anticlockwise about the origin?",
                    answer,
                    [
                        simple(
                            "Turning 270° one way ends in the same place as turning 90° the other way."
                        ),
                        "270° anticlockwise is the same as 90° clockwise: (x, y) → (y, -x).",
                        f"{_pt(x, y)} → {answer}.",
                    ],
                    distractors=_wrong_images(answer, x, y),
                    title="Rotation through 270°",
                )
        ix, iy = _rot(x, y, quarter)
        answer = _pt(ix, iy)
        return Problem(
            f"What is the image of {_pt(x, y)} after a rotation of {_turn(quarter, clockwise)} about the origin?",
            answer,
            [
                simple(
                    "A rotation turns the point about the origin. Use the rule for that angle and direction."
                ),
                f"Rotation of {_turn(quarter, clockwise)} about O: {ROT_RULES[quarter]}.",
                f"{_pt(x, y)} → {answer}.",
            ],
            distractors=_wrong_images(answer, x, y),
            title="Rotation about the origin",
        )

    cx, cy = r(-3, 3), r(-3, 3)
    while (cx, cy) == (0, 0):
        cx, cy = r(-3, 3), r(-3, 3)
    angle = rng.choice([90, 180])
    rx, ry = _rot(x - cx, y - cy, angle)
    ix, iy = rx + cx, ry + cy
    answer = _pt(ix, iy)
    ox, oy = _rot(x, y, angle)
    return Problem(
        f"What is the image of {_pt(x, y)} after a rotation of {_turn(angle, False)} about the point {_pt(cx, cy)}?",
        answer,
        [
            simple(
                "Rotating about a point that is not the origin: move everything so the centre is at the origin, rotate, then move back."
            ),
            f"Move the centre to the origin: {_pt(x, y)} - {_pt(cx, cy)} = {_pt(x - cx, y - cy)}.",
            f"Rotate: {_pt(x - cx, y - cy)} → {_pt(rx, ry)}. Move back: + {_pt(cx, cy)} gives {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                _pt(ox, oy),
                _pt(ox + cx, oy + cy),
                _pt(rx, ry),
                _pt(rx - cx, ry - cy),
                _pt(ox - cx, oy - cy),
            ],
        ),
        title="Rotation about a point",
    )


def translation(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))
    x, y = _point(rng)
    a, b = _nz(rng, -7, 7), _nz(rng, -7, 7)
    ix, iy = x + a, y + b

    if kind == 0:
        answer = _pt(ix, iy)
        return Problem(
            f"What is the image of {_pt(x, y)} after a translation by {_col(a, b)}?",
            answer,
            [
                simple(
                    "A translation slides the point. Add the vector to the coordinates."
                ),
                "Add the translation vector to the point.",
                f"({x} + {_p(a)}, {y} + {_p(b)}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [_pt(x - a, y - b), _pt(x + b, y + a), _pt(x * a, y * b), _pt(ix, -iy)],
            ),
            title="Translation",
        )

    if kind == 1:
        answer = _col(a, b)
        return Problem(
            f"A translation maps {_pt(x, y)} to {_pt(ix, iy)}. What is the translation vector?",
            answer,
            [
                simple("The vector is how far the point moved: image minus object."),
                "Vector = image - object.",
                f"({ix} - {_p(x)}; {iy} - {_p(y)}) = {answer}.",
            ],
            distractors=_distinct(
                answer, [_col(-a, -b), _col(x + ix, y + iy), _col(b, a), _col(a, -b)]
            ),
            title="Finding the translation vector",
        )

    if kind == 2:
        answer = _pt(x, y)
        return Problem(
            f"A translation by {_col(a, b)} maps P to {_pt(ix, iy)}. What are the coordinates of P?",
            answer,
            [
                simple("The object is where the point started. Undo the slide."),
                "Work backwards: subtract the translation vector from the image.",
                f"({ix} - {_p(a)}, {iy} - {_p(b)}) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _pt(ix + a, iy + b),
                    _pt(ix - b, iy - a),
                    _pt(-x, -y),
                    _pt(a - ix, b - iy),
                    _pt(y, x),
                    _pt(x, -y),
                ],
            ),
            title="Finding the object",
        )

    line = rng.choice(list(REFLECT))
    mx, my = REFLECT[line](x, y)
    fx, fy = mx + a, my + b
    answer = _pt(fx, fy)
    return Problem(
        f"{_pt(x, y)} is reflected in {line}, and the image is then translated by {_col(a, b)}. What is the final image?",
        answer,
        [
            simple(
                "Do the transformations in the order given. Use each image as the start of the next step."
            ),
            f"Reflection in {line}: {_pt(x, y)} → {_pt(mx, my)}.",
            f"Translation: ({mx} + {_p(a)}, {my} + {_p(b)}) = {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                _pt(*REFLECT[line](x + a, y + b)),
                _pt(mx - a, my - b),
                _pt(mx, my),
                _pt(x + a, y + b),
            ],
        ),
        title="Reflection then translation",
    )


GENERATORS = {
    "sss3_vectors_components": _wrap(vectors_components, "Vectors in components"),
    "sss3_vector_operations": _wrap(vector_operations, "Operations on vectors"),
    "sss3_reflection": _wrap(reflection, "Reflection"),
    "sss3_rotation": _wrap(rotation, "Rotation"),
    "sss3_translation": _wrap(translation, "Translation"),
}
