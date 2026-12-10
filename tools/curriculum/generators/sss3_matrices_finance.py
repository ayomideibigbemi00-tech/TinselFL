"""Generated examples and questions: SS3 matrices and financial arithmetic."""

from __future__ import annotations

import random
from fractions import Fraction

from ..qlib import Problem, article, commas, dstr, linear, simple
from .sss2_geometry_trig import _tidy, _val, _wrap


def _m(rows) -> str:
    """(a  b; c  d), the notation the bundle uses for matrices."""

    return "(" + "; ".join("  ".join(str(v) for v in row) for row in rows) + ")"


def _col(values) -> str:
    return "(" + "; ".join(str(v) for v in values) + ")"


def _rand(
    rng: random.Random, rows: int, cols: int, lo: int = -5, hi: int = 9
) -> list[list[int]]:
    return [[rng.randint(lo, hi) for _ in range(cols)] for _ in range(rows)]


def _mul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def _det2(a) -> int:
    return a[0][0] * a[1][1] - a[0][1] * a[1][0]


def _det3(a) -> int:
    return (
        a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
        - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
        + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0])
    )


def _p(v) -> str:
    return f"({v})" if str(v).startswith("-") else str(v)


def _distinct(answer: str, options) -> list[str]:
    out = []
    for o in options:
        if o != answer and o not in out:
            out.append(o)
    return out[:3]


# ---------------------------------------------------------- matrix basics

ORDINAL = {1: "1st", 2: "2nd", 3: "3rd"}


def matrix_operations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.4:
            rows, cols = rng.sample(range(1, 6), 2)
            return Problem(
                f"What is the order of a matrix with {rows} row{'s' if rows > 1 else ''} and {cols} column{'s' if cols > 1 else ''}?",
                f"{rows} × {cols}",
                [
                    simple("Rows go across and columns go down. Count both."),
                    "The order is (number of rows) × (number of columns).",
                    f"So the order is {rows} × {cols}.",
                ],
                distractors=[f"{cols} × {rows}", str(rows * cols), str(rows + cols)],
                title="Order of a matrix",
            )
        rows, cols = r(2, 3), r(2, 3)
        a = _rand(rng, rows, cols)
        i, j = r(1, rows), r(1, cols)
        return Problem(
            f"A = {_m(a)}. What is the entry a{i}{j} (row {i}, column {j})?",
            a[i - 1][j - 1],
            [
                simple("Entry aᵢⱼ is in row i (across) and column j (down)."),
                f"Go to row {i}, then column {j}.",
                f"a{i}{j} = {a[i - 1][j - 1]}.",
            ],
            title="Reading an entry",
        )

    a, b = _rand(rng, 2, 2), _rand(rng, 2, 2)

    if kind == 1:
        op = rng.choice(["+", "-"])
        s = 1 if op == "+" else -1
        c = [[a[i][j] + s * b[i][j] for j in range(2)] for i in range(2)]
        wrong = [[a[i][j] - s * b[i][j] for j in range(2)] for i in range(2)]
        prod = [[a[i][j] * b[i][j] for j in range(2)] for i in range(2)]
        swap = [[c[0][0], c[1][0]], [c[0][1], c[1][1]]]
        return Problem(
            f"A = {_m(a)} and B = {_m(b)}. What is A {op} B?",
            _m(c),
            [
                simple(
                    "You can add or take away matrices only when they have the same order."
                ),
                f"{'Add' if op == '+' else 'Subtract'} the entries in the same positions.",
                f"A {op} B = {_m(c)}.",
            ],
            distractors=_distinct(
                _m(c),
                [
                    _m(wrong),
                    _m(prod),
                    _m(swap),
                    _m([[v + 1 for v in row] for row in c]),
                ],
            ),
            title="Adding and subtracting matrices",
        )

    if kind == 2:
        if rng.random() < 0.5:
            k = rng.choice([2, 3, 4, 5, -2, -3])
            c = [[k * v for v in row] for row in a]
            return Problem(
                f"A = {_m(a)}. What is {k}A?",
                _m(c),
                [
                    simple("Multiplying by a number (a scalar) changes every entry."),
                    f"Multiply every entry by {k}.",
                    f"{k}A = {_m(c)}.",
                ],
                distractors=_distinct(
                    _m(c),
                    [
                        _m([[k * a[0][0], a[0][1]], [k * a[1][0], a[1][1]]]),
                        _m([[v + k for v in row] for row in a]),
                        _m([[k * a[0][0], k * a[1][0]], [k * a[0][1], k * a[1][1]]]),
                        _m([[-v for v in row] for row in c]),
                    ],
                ),
                title="Multiplying by a number",
            )
        a = _rand(rng, 2, 3)
        t = [[a[i][j] for i in range(2)] for j in range(3)]
        return Problem(
            f"What is the transpose of {_m(a)}?",
            _m(t),
            [
                simple(
                    "The transpose turns the matrix on its side: row 1 becomes column 1, and so on."
                ),
                "The rows of A become the columns of Aᵀ.",
                f"Aᵀ = {_m(t)}.",
            ],
            distractors=_distinct(
                _m(t),
                [
                    _m(a),
                    _m([row[::-1] for row in t]),
                    _m([[a[1][j] for j in range(3)], [a[0][j] for j in range(3)]]),
                    _m(t[::-1]),
                ],
            ),
            title="Transpose",
        )

    x, yv = r(-6, 9), r(-6, 9)
    p, q = r(2, 5), r(-6, 6)
    e1 = r(-9, 12)
    known = r(-9, 9)
    left = _m(
        [[f"{p}x", known], [e1, f"y {'+' if q >= 0 else '-'} {abs(q)}" if q else "y"]]
    )
    right = _m([[p * x, known], [e1, yv + q]])
    ask = rng.choice(["x + y", "x - y", "xy"])
    value = {"x + y": x + yv, "x - y": x - yv, "xy": x * yv}[ask]
    return Problem(
        f"{left} = {right}. What is {ask}?",
        value,
        [
            simple(
                "Two matrices are equal only if every entry matches the one in the same place."
            ),
            "Equal matrices have equal entries in the same positions.",
            f"{p}x = {p * x}, so x = {x}. "
            + (
                f"y {'+' if q > 0 else '-'} {abs(q)} = {yv + q}, so y = {yv}."
                if q
                else f"y = {yv}."
            ),
            f"{ask} = {value}.",
        ],
        title="Equal matrices",
    )


def matrix_multiplication(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        m, n, p, q = r(1, 4), r(1, 4), r(1, 4), r(1, 4)
        if rng.random() < 0.7:
            p, q = n, r(1, 4)
            while m == n == q:
                q = r(1, 4)
            answer = f"{m} × {q}"
            return Problem(
                f"A is a {m} × {n} matrix and B is a {n} × {q} matrix. What is the order of AB?",
                answer,
                [
                    simple(
                        "Write the two orders side by side. The middle numbers must match; the outside numbers give the answer's order."
                    ),
                    f"The inner numbers match ({n} = {n}), so AB exists.",
                    f"AB takes the outer numbers: {answer}.",
                ],
                distractors=_distinct(
                    answer,
                    [
                        f"{n} × {n}",
                        f"{q} × {m}",
                        f"{m} × {n}",
                        f"{n} × {q}",
                        f"{n} × {m}",
                        "AB is not defined",
                    ],
                ),
                title="Order of a product",
            )
        while p == n:
            p = r(1, 4)
        return Problem(
            f"A is a {m} × {n} matrix and B is a {p} × {q} matrix. What is the order of AB?",
            "AB is not defined",
            [
                simple(
                    "Write the two orders side by side. The middle numbers must match for the product to exist."
                ),
                f"AB needs the columns of A ({n}) to equal the rows of B ({p}).",
                "They differ, so AB is not defined.",
            ],
            distractors=[f"{m} × {q}", f"{n} × {p}", f"{p} × {n}"]
            if f"{m} × {q}" != f"{n} × {p}"
            else [f"{m} × {q}", f"{q} × {m}", f"{p} × {n}"],
            title="When a product exists",
        )

    a = _rand(rng, 2, 2, -4, 7)

    if kind == 1:
        v = _rand(rng, 2, 1, -4, 8)
        while 0 in (v[0][0], v[1][0]) or not any(row[0] for row in _mul(a, v)):
            v = _rand(rng, 2, 1, -4, 8)
        c = _mul(a, v)
        flat = [x[0] for x in c]
        wrong1 = [
            a[0][0] * v[0][0] + a[1][0] * v[1][0],
            a[0][1] * v[0][0] + a[1][1] * v[1][0],
        ]
        wrong2 = [a[0][0] * v[0][0], a[1][1] * v[1][0]]
        return Problem(
            f"What is {_m(a)} × {_col([x[0] for x in v])}?",
            _col(flat),
            [
                simple(
                    "Each row of the matrix times the column gives one number: multiply matching entries and add."
                ),
                f"Row 1: {a[0][0]} × {_p(v[0][0])} + {_p(a[0][1])} × {_p(v[1][0])} = {flat[0]}.",
                f"Row 2: {a[1][0]} × {_p(v[0][0])} + {_p(a[1][1])} × {_p(v[1][0])} = {flat[1]}.",
            ],
            distractors=_distinct(
                _col(flat),
                [
                    _col(wrong1),
                    _col(wrong2),
                    _col([flat[1], flat[0]]),
                    _col([flat[0] + 1, flat[1]]),
                ],
            ),
            title="Matrix times a column",
        )

    b = _rand(rng, 2, 2, -4, 7)
    c = _mul(a, b)

    if kind == 2:
        ba = _mul(b, a)
        piece = [[a[i][j] * b[i][j] for j in range(2)] for i in range(2)]
        transposed = [[c[0][0], c[1][0]], [c[0][1], c[1][1]]]
        return Problem(
            f"What is {_m(a)} × {_m(b)}?",
            _m(c),
            [
                simple(
                    "For each entry of the answer, take a row of the first matrix and a column of the second."
                ),
                "Each entry is a row of the first matrix times a column of the second.",
                f"Row 1: {c[0][0]}, {c[0][1]}. Row 2: {c[1][0]}, {c[1][1]}.",
                f"The product is {_m(c)}.",
            ],
            distractors=_distinct(
                _m(c),
                [
                    _m(ba),
                    _m(piece),
                    _m(transposed),
                    _m([[c[0][0], c[0][1]], [c[1][0] + 1, c[1][1]]]),
                ],
            ),
            title="Multiplying two matrices",
        )

    i, j = r(1, 2), r(1, 2)
    if rng.random() < 0.5:
        sq = _mul(a, a)
        return Problem(
            f"A = {_m(a)}. In A², what is the entry in row {i}, column {j}?",
            sq[i - 1][j - 1],
            [
                simple(
                    "Squaring a matrix means multiplying it by itself, row times column."
                ),
                "A² = A × A.",
                f"Row {i} of A times column {j} of A: {a[i - 1][0]} × {_p(a[0][j - 1])} + {_p(a[i - 1][1])} × {_p(a[1][j - 1])} = {sq[i - 1][j - 1]}.",
            ],
            title="Squaring a matrix",
        )
    return Problem(
        f"In {_m(a)} × {_m(b)}, what is the entry in row {i}, column {j}?",
        c[i - 1][j - 1],
        [
            simple(
                "You only need one row and one column: multiply matching entries and add."
            ),
            f"Row {i} of the first matrix times column {j} of the second.",
            f"{a[i - 1][0]} × {_p(b[0][j - 1])} + {_p(a[i - 1][1])} × {_p(b[1][j - 1])} = {c[i - 1][j - 1]}.",
        ],
        title="One entry of a product",
    )


def determinants_inverse(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a = _rand(rng, 2, 2, -6, 12)
        d = _det2(a)
        return Problem(
            f"What is the determinant of {_m(a)}?",
            d,
            [
                simple(
                    "The determinant is one number: multiply down the leading diagonal, then take away the other diagonal."
                ),
                "For (a  b; c  d), the determinant is ad - bc.",
                f"{a[0][0]} × {_p(a[1][1])} - {_p(a[0][1])} × {_p(a[1][0])} = {d}.",
            ],
            title="Determinant of a 2 × 2 matrix",
        )

    if kind == 1:
        while True:
            b, c, d = r(-8, 12), r(-8, 12), rng.choice([v for v in range(-6, 10) if v])
            if (b * c) % d == 0 and b * c:
                break
        x = b * c // d
        return Problem(
            f"For what value of x is {_m([['x', b], [c, d]])} singular?",
            x,
            [
                simple(
                    "A singular matrix has no inverse because its determinant is 0. Set the determinant to 0 and solve."
                ),
                "A singular matrix has determinant 0.",
                f"{linear([(d, 'x')])} - {_p(b)} × {_p(c)} = 0, so {linear([(d, 'x')])} = {b * c} and x = {x}."
                if d != 1
                else f"x - {_p(b * c)} = 0, so x = {x}.",
            ],
            title="Singular matrices",
        )

    if kind == 2:
        while True:
            a = _rand(rng, 2, 2, -4, 8)
            d = _det2(a)
            # a matrix with a zero diagonal can be its own inverse, and then
            # the usual wrong answers coincide with the right one
            if d in (1, -1) and (a[0][0] or a[1][1]):
                break
        inv = [[a[1][1] * d, -a[0][1] * d], [-a[1][0] * d, a[0][0] * d]]
        return Problem(
            f"What is the inverse of {_m(a)}?",
            _m(inv),
            [
                simple(
                    "Find the determinant first. Then swap the leading diagonal, change the signs of the other two, and divide by the determinant."
                ),
                f"Determinant = {a[0][0]} × {_p(a[1][1])} - {_p(a[0][1])} × {_p(a[1][0])} = {d}.",
                "Swap the leading diagonal, change the signs of the other two, then divide by the determinant.",
                f"Inverse = {_m(inv)}.",
            ],
            distractors=_distinct(
                _m(inv),
                [
                    _m([[-v for v in row] for row in inv]),
                    _m([[a[1][1], a[0][1]], [a[1][0], a[0][0]]]),
                    _m([[a[0][0], -a[0][1]], [-a[1][0], a[1][1]]]),
                    _m([[inv[0][0], inv[1][0]], [inv[0][1], inv[1][1]]]),
                ],
            ),
            title="Inverse of a 2 × 2 matrix",
        )

    a = _rand(rng, 3, 3, -3, 5)
    d = _det3(a)
    m1 = a[1][1] * a[2][2] - a[1][2] * a[2][1]
    m2 = a[1][0] * a[2][2] - a[1][2] * a[2][0]
    m3 = a[1][0] * a[2][1] - a[1][1] * a[2][0]
    return Problem(
        f"Find the determinant of {_m(a)}.",
        d,
        [
            simple(
                "Go along the first row with signs + - +. Each entry multiplies the small determinant left when you cover its row and column."
            ),
            "Expand along the first row: a(ei - fh) - b(di - fg) + c(dh - eg).",
            f"= {a[0][0]} × {_p(m1)} - {_p(a[0][1])} × {_p(m2)} + {_p(a[0][2])} × {_p(m3)}",
            f"= {a[0][0] * m1} - {_p(a[0][1] * m2)} + {_p(a[0][2] * m3)} = {d}.",
        ],
        title="Determinant of a 3 × 3 matrix",
    )


def _system(rng: random.Random) -> tuple[int, int, int, int, int, int, int, int]:
    while True:
        a, b, c, d = (rng.choice([v for v in range(-5, 7) if v]) for _ in range(4))
        det = a * d - b * c
        if det:
            x, y = rng.randint(-5, 8), rng.randint(-5, 8)
            return a, b, c, d, x, y, a * x + b * y, c * x + d * y


def _eq(a: int, b: int, rhs: int) -> str:
    return f"{linear([(a, 'x'), (b, 'y')])} = {rhs}"


def matrix_simultaneous(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))
    a, b, c, d, x, y, p, q = _system(rng)
    det = a * d - b * c
    system = f"{_eq(a, b, p)} and {_eq(c, d, q)}"

    if kind == 0:
        answer = f"{_m([[a, b], [c, d]])}{_col(['x', 'y'])} = {_col([p, q])}"
        return Problem(
            f"Which matrix equation represents {system}?",
            answer,
            [
                simple(
                    "Each equation gives one row: the number in front of x, then the number in front of y."
                ),
                "Coefficients of x and y form the rows of the matrix.",
                answer,
            ],
            distractors=_distinct(
                answer,
                [
                    f"{_m([[a, c], [b, d]])}{_col(['x', 'y'])} = {_col([p, q])}",
                    f"{_m([[b, a], [d, c]])}{_col(['x', 'y'])} = {_col([p, q])}",
                    f"{_m([[a, b], [c, d]])}{_col(['x', 'y'])} = {_col([q, p])}",
                    f"{_m([[a, b], [c, d]])}{_col(['x', 'y'])} = {_col([-p, -q])}",
                ],
            ),
            title="Writing a matrix equation",
        )

    if kind == 1:
        return Problem(
            f"For {system}, what is the determinant D of the coefficient matrix?",
            det,
            [
                simple(
                    "The coefficient matrix holds the numbers in front of x and y. Then find its determinant."
                ),
                f"The coefficient matrix is {_m([[a, b], [c, d]])}.",
                f"D = {a} × {_p(d)} - {_p(b)} × {_p(c)} = {det}.",
            ],
            title="The coefficient determinant",
        )

    ask = rng.choice(["x", "y"])
    value = x if ask == "x" else y
    if kind == 2:
        return Problem(
            f"Use matrices to solve {system}. What is {ask}?",
            value,
            [
                simple("Write the equations as AX = B. Then X = A⁻¹B."),
                f"D = {a} × {_p(d)} - {_p(b)} × {_p(c)} = {det}.",
                f"(x; y) = (1/{_p(det)}) {_m([[d, -b], [-c, a]])}{_col([p, q])} = (1/{_p(det)}){_col([d * p - b * q, -c * p + a * q])}.",
                f"So x = {x} and y = {y}.",
            ],
            title="Solving with the inverse matrix",
        )

    dx, dy = p * d - b * q, a * q - p * c
    return Problem(
        f"Use Cramer's rule to solve {system}. What is {ask}?",
        value,
        [
            simple(
                "Cramer's rule: x = Dₓ ÷ D and y = Dᵧ ÷ D. Replace a column with the answers to get Dₓ and Dᵧ."
            ),
            f"D = {a} × {_p(d)} - {_p(b)} × {_p(c)} = {det}.",
            f"Dx = det{_m([[p, b], [q, d]])} = {dx}; Dy = det{_m([[a, p], [c, q]])} = {dy}.",
            f"{ask} = D{ask} ÷ D = {dx if ask == 'x' else dy} ÷ {_p(det)} = {value}.",
        ],
        title="Cramer's rule",
    )


# --------------------------------------------------------- financial maths


def _naira(v) -> str:
    v = Fraction(v)
    if v.denominator == 1:
        return "₦" + commas(int(v))
    kobo = dstr(v - int(v))[1:]
    return "₦" + commas(int(v)) + (kobo + "0")[:3]


METALS = [
    ("iron", 79),
    ("aluminium", 27),
    ("copper", 89),
    ("lead", 113),
    ("glass", 25),
    ("wood", 6),
]
WORK = [
    (6, 3),
    (12, 4),
    (10, 15),
    (20, 30),
    (6, 12),
    (12, 24),
    (5, 20),
    (9, 18),
    (8, 24),
    (10, 40),
    (4, 12),
    (15, 30),
    (12, 36),
    (4, 6),
    (8, 12),
    (5, 10),
    (3, 6),
    (14, 35),
    (18, 36),
    (20, 60),
]


def rates_exchange(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        if rng.random() < 0.5:
            name, d10 = rng.choice(METALS)
            density = Fraction(d10, 10)
            volume = r(2, 40) * 10
            mass = density * volume
            return Problem(
                f"A block of {name} has mass {dstr(mass)} g and volume {volume} cm³. What is its density, in g/cm³?",
                density,
                [
                    simple("Density is the mass in each unit of volume."),
                    "Density = mass ÷ volume.",
                    f"{dstr(mass)} ÷ {volume} = {dstr(density)} g/cm³.",
                ],
                title="Density",
            )
        speed = r(3, 24) * 5
        hours = Fraction(r(1, 8), 2)
        return Problem(
            f"A car travels {dstr(speed * hours)} km in {dstr(hours)} hours at a steady speed. What is its speed, in km/h?",
            speed,
            [
                simple("A rate is how much of one thing for each one unit of another."),
                "Speed = distance ÷ time.",
                f"{dstr(speed * hours)} ÷ {dstr(hours)} = {speed} km/h.",
            ],
            title="Rates",
        )

    if kind == 1:
        cur, rate = rng.choice(
            [
                ("$1", r(12, 18) * 100),
                ("£1", r(17, 24) * 100),
                ("€1", r(14, 20) * 100),
                ("CFA 1,000", r(20, 30) * 100),
            ]
        )
        symbol = cur.split("1")[0].strip()
        if rng.random() < 0.5:
            amount = r(2, 60) * (5 if symbol != "CFA" else 1000)
            units = amount if symbol != "CFA" else amount // 1000
            value = units * rate
            shown = f"{symbol}{amount}" if symbol != "CFA" else f"CFA {commas(amount)}"
            return Problem(
                f"The exchange rate is {cur} = ₦{commas(rate)}. How many naira do you get for {shown}?",
                value,
                [
                    simple(
                        "The rate tells you what one lot of the foreign money costs in naira, so multiply."
                    ),
                    f"{shown} is {units} lot{'s' if units > 1 else ''} of {cur}.",
                    f"{units} × {commas(rate)} = ₦{commas(value)}.",
                ],
                title="Exchange rates",
            )
        units = r(2, 80)
        naira = units * rate
        if symbol == "CFA":
            return Problem(
                f"The exchange rate is CFA 1,000 = ₦{commas(rate)}. How many CFA francs do you get for ₦{commas(naira)}?",
                units * 1000,
                [
                    simple("To change naira to the foreign money, divide by the rate."),
                    f"₦{commas(naira)} ÷ {commas(rate)} = {units} lots of CFA 1,000.",
                    f"{units} × 1,000 = CFA {commas(units * 1000)}.",
                ],
                title="Exchange rates",
            )
        return Problem(
            f"The exchange rate is {cur} = ₦{commas(rate)}. How many {'dollars' if symbol == '$' else 'pounds' if symbol == '£' else 'euros'} do you get for ₦{commas(naira)}?",
            units,
            [
                simple(
                    "The rate is the naira price of one unit, so divide to find how many units you get."
                ),
                "Divide the naira by the rate.",
                f"{commas(naira)} ÷ {commas(rate)} = {units}.",
            ],
            title="Exchange rates",
        )

    if kind == 2:
        a, b = rng.choice(WORK)
        if rng.random() < 0.5:
            a, b = b, a
        t = Fraction(1) / (Fraction(1, a) + Fraction(1, b))
        n1, n2 = rng.sample(["Ade", "Bisi", "Chika", "Dayo", "Emeka", "Funmi"], 2)
        job = rng.choice(
            ["paint a hall", "weed a farm", "tile a floor", "type a report"]
        )
        answer, note, work = _val(t, 1)
        return Problem(
            f"{n1} can {job} in {a} days and {n2} in {b} days. How many days do they take working together?{note}",
            answer,
            [
                simple(
                    "Each worker does a fraction of the job each day. Add the fractions, then turn the total back into days."
                ),
                f"In one day they do 1/{a} + 1/{b} = {Fraction(1, a) + Fraction(1, b)} of the job.",
                f"Time = 1 ÷ {Fraction(1, a) + Fraction(1, b)} = {work} days.",
            ],
            title="Working together",
        )

    while True:
        m1, m2 = r(2, 9) * 50000, r(2, 9) * 50000
        t1, t2 = rng.choice([3, 4, 6, 8, 9, 12]), rng.choice([3, 4, 6, 8, 9, 12])
        profit = r(2, 20) * 10000
        w1, w2 = m1 * t1, m2 * t2
        share = Fraction(profit * w1, w1 + w2)
        if share.denominator == 1 and m1 != m2:
            break
    return Problem(
        f"Two partners invest {_naira(m1)} for {t1} months and {_naira(m2)} for {t2} months. They share a profit of {_naira(profit)} by amount × time. "
        f"How much does the first partner get, in naira?",
        int(share),
        [
            simple(
                "Profit is shared in the ratio of (amount × time) for each partner."
            ),
            f"Amount × time: {commas(m1)} × {t1} = {commas(w1)} and {commas(m2)} × {t2} = {commas(w2)}.",
            f"First share = {commas(w1)} ÷ {commas(w1 + w2)} × {commas(profit)} = {_naira(share)}.",
        ],
        title="Sharing profit",
    )


ITEMS = [
    "phone",
    "television",
    "fridge",
    "laptop",
    "motorcycle",
    "sewing machine",
    "generator",
    "cooker",
]


def hire_purchase_depreciation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    item = rng.choice(ITEMS)

    if kind in (0, 1):
        cash = r(6, 60) * 10000
        deposit = r(1, 4) * cash // 10
        n = rng.choice([6, 8, 10, 12, 18, 24])
        extra_pct = rng.choice([5, 10, 12, 15, 20, 25])
        hp = cash + cash * extra_pct // 100
        inst = Fraction(hp - deposit, n)
        if inst.denominator != 1:
            return hire_purchase_depreciation(rng, level)
        inst = int(inst)
        if kind == 0:
            return Problem(
                f"A {item} costs {_naira(cash)} cash. On hire purchase it is a {_naira(deposit)} deposit and {n} monthly payments of {_naira(inst)}. "
                f"What is the hire purchase price, in naira?",
                hp,
                [
                    simple(
                        "On hire purchase you pay a deposit first, then equal instalments."
                    ),
                    "HP price = deposit + all the instalments.",
                    f"{commas(deposit)} + {n} × {commas(inst)} = {commas(hp)}.",
                ],
                title="Hire purchase price",
            )
        if rng.random() < 0.5:
            return Problem(
                f"A {item} costs {_naira(cash)} cash. On hire purchase it is a {_naira(deposit)} deposit and {n} monthly payments of {_naira(inst)}. "
                f"How much more than the cash price is paid, in naira?",
                hp - cash,
                [
                    simple(
                        "The cost of HP is how much more you pay than the cash price."
                    ),
                    f"HP price = {commas(deposit)} + {n} × {commas(inst)} = {commas(hp)}.",
                    f"Extra = {commas(hp)} - {commas(cash)} = {commas(hp - cash)}.",
                ],
                title="Cost of hire purchase",
            )
        return Problem(
            f"A {item} costs {_naira(cash)} cash. Its hire purchase price is {_naira(hp)}. What percentage of the cash price is the extra cost? Give the number only.",
            extra_pct,
            [
                simple(
                    "Show the extra as a percentage of the cash price: extra ÷ cash price × 100."
                ),
                f"Extra = {commas(hp)} - {commas(cash)} = {commas(hp - cash)}.",
                f"{commas(hp - cash)} ÷ {commas(cash)} × 100 = {extra_pct}%.",
            ],
            title="Cost of hire purchase",
        )

    if kind == 2:
        cost = r(10, 90) * 10000
        years = rng.choice([4, 5, 8, 10])
        scrap = r(0, cost // 20000) * 10000
        yearly = Fraction(cost - scrap, years)
        if yearly.denominator != 1:
            return hire_purchase_depreciation(rng, level)
        if rng.random() < 0.5:
            return Problem(
                f"A {item} costs {_naira(cost)} and has a scrap value of {_naira(scrap)} after {years} years. Using the straight-line method, what is the yearly depreciation, in naira?",
                int(yearly),
                [
                    simple(
                        "Straight-line depreciation loses the same amount every year."
                    ),
                    "Yearly depreciation = (cost - scrap value) ÷ years.",
                    f"({commas(cost)} - {commas(scrap)}) ÷ {years} = {commas(int(yearly))}.",
                ],
                title="Straight-line depreciation",
            )
        t = r(1, years - 1)
        value = cost - t * yearly
        return Problem(
            f"A {item} costs {_naira(cost)} and has a scrap value of {_naira(scrap)} after {years} years. Using the straight-line method, what is its value after {t} year{'s' if t > 1 else ''}, in naira?",
            int(value),
            [
                simple(
                    "Straight-line depreciation loses the same amount every year. Work out that amount first."
                ),
                f"Yearly depreciation = ({commas(cost)} - {commas(scrap)}) ÷ {years} = {commas(int(yearly))}.",
                f"Value = {commas(cost)} - {t} × {commas(int(yearly))} = {commas(int(value))}.",
            ],
            title="Straight-line depreciation",
        )

    rate = rng.choice([10, 20, 25, 5, 15])
    years = rng.choice([2, 3])
    cost = r(2, 40) * 100000
    value = cost * Fraction(100 - rate, 100) ** years
    if value.denominator != 1:
        return hire_purchase_depreciation(rng, level)
    factor = Fraction(100 - rate, 100)
    return Problem(
        f"A {item} bought for {_naira(cost)} depreciates by {rate}% a year on the reducing balance. What is it worth after {years} years, in naira?",
        int(value),
        [
            simple(
                "Reducing balance loses the same percentage each year, so multiply by the same number each year."
            ),
            f"Each year it keeps {100 - rate}% of its value: multiply by {dstr(factor)}.",
            f"{commas(cost)} × {dstr(factor)}^{years} = {commas(int(value))}.",
        ],
        title="Reducing-balance depreciation",
    )


def annuities_amortisation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        loan = r(5, 60) * 10000
        n = rng.choice([2, 3, 4, 5, 6, 10, 12])
        pay = Fraction(loan * Fraction(100 + rng.choice([10, 15, 20, 25, 30]), 100), n)
        if pay.denominator != 1:
            return annuities_amortisation(rng, level)
        pay = int(pay)
        period = rng.choice(["yearly", "monthly"])
        return Problem(
            f"A loan of {_naira(loan)} is repaid in {n} {period} payments of {_naira(pay)}. How much interest was paid in total, in naira?",
            n * pay - loan,
            [
                simple("Interest is the extra paid: total repaid - amount borrowed."),
                f"Total repaid = {n} × {commas(pay)} = {commas(n * pay)}.",
                f"Interest = {commas(n * pay)} - {commas(loan)} = {commas(n * pay - loan)}.",
            ],
            title="Interest on a loan",
        )

    rate = rng.choice([10, 20, 5, 25])
    g = Fraction(100 + rate, 100)
    pmt = r(1, 20) * 1000
    years = {1: 2, 2: 3, 3: 4}[kind]
    total = sum(pmt * g**k for k in range(years))
    if (total * 100).denominator != 1:
        return annuities_amortisation(rng, level)
    parts = " + ".join(
        f"{commas(pmt)} × {dstr(g)}{'^' + str(k) if k > 1 else ''}"
        if k
        else commas(pmt)
        for k in reversed(range(years))
    )
    return Problem(
        f"{_naira(pmt)} is saved at the end of each year for {years} years at {rate}% compound interest a year. What is the total at the end of year {years}, in naira?",
        total,
        [
            simple(
                "An annuity is equal payments at equal times. Each one grows with compound interest until the end."
            ),
            "Each payment earns interest from when it is paid; the last earns none.",
            f"Total = {parts}.",
            f"= {_naira(total)}.",
        ],
        title="Annuities",
    )


def capital_market(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(2, 50) * 100
        price = Fraction(r(5, 200), 10)
        cost = n * price
        return Problem(
            f"How much do {commas(n)} shares cost at a market price of {_naira(price)} each, in naira?",
            cost,
            [
                simple("Multiply the number of shares by the price of one share."),
                "Cost = number of shares × price.",
                f"{commas(n)} × {_naira(price)[1:]} = {_naira(cost)}.",
            ],
            title="Buying shares",
        )

    if kind == 1:
        face = r(1, 50) * 10000
        rate = rng.choice([5, 6, 7, 8, 9, 10, 12, 14, 15])
        kind_ = rng.choice(["government bond", "debenture", "treasury bond"])
        return Problem(
            f"A {_naira(face)} {kind_} pays {rate}% interest a year. How much interest does it pay each year, in naira?",
            Fraction(face * rate, 100),
            [
                simple("A bond pays a fixed percentage of its face value every year."),
                "Interest = rate × face value.",
                f"{rate}% of {commas(face)} = {_naira(Fraction(face * rate, 100))}.",
            ],
            title="Bonds and debentures",
        )

    if kind == 2:
        div = Fraction(r(1, 40), 20)
        price = Fraction(r(int(div * 80), int(div * 300)), 10)
        yld = div / price * 100
        answer, note, work = _val(yld, 2)
        return Problem(
            f"A share costs {_naira(price)} and pays a yearly dividend of {_naira(div)}. What is the yield, in percent? Give the number only.{note}",
            answer,
            [
                simple(
                    "Yield compares the dividend with the price you paid for the share."
                ),
                "Yield = dividend ÷ price × 100.",
                f"{_naira(div)[1:]} ÷ {_naira(price)[1:]} × 100 = {work}%.",
            ],
            title="Dividend yield",
        )

    money = r(2, 50) * 10000
    price = Fraction(r(5, 40), 10)
    if (money / price).denominator != 1:
        return capital_market(rng, level)
    n = int(money / price)
    pct = rng.choice([5, 8, 10, 12, 15, 20])
    nominal = 1
    div = Fraction(n * nominal * pct, 100)
    return Problem(
        f"A trader spends {_naira(money)} on ₦1 shares at {_naira(price)} each. The company declares {article(pct)} {pct}% dividend. How much dividend does the trader receive, in naira?",
        div,
        [
            simple(
                "First find how many shares the money buys, then the dividend on all of them."
            ),
            f"Shares bought = {commas(money)} ÷ {_naira(price)[1:]} = {commas(n)}.",
            f"Dividend = {pct}% of the nominal value: {commas(n)} × ₦1 × {pct}/100 = {_naira(div)}.",
        ],
        title="Dividends",
    )


GENERATORS = {
    "sss3_matrix_operations": _wrap(matrix_operations, "Matrices"),
    "sss3_matrix_multiplication": _wrap(matrix_multiplication, "Matrix multiplication"),
    "sss3_determinants_inverse": _wrap(
        determinants_inverse, "Determinants and inverses"
    ),
    "sss3_matrix_simultaneous": _wrap(
        matrix_simultaneous, "Matrices and simultaneous equations"
    ),
    "sss3_rates_exchange": _wrap(_tidy(rates_exchange), "Rates and exchange"),
    "sss3_hire_purchase_depreciation": _wrap(
        _tidy(hire_purchase_depreciation), "Hire purchase and depreciation"
    ),
    "sss3_annuities_amortisation": _wrap(
        _tidy(annuities_amortisation), "Annuities and loans"
    ),
    "sss3_capital_market": _wrap(_tidy(capital_market), "The capital market"),
}
