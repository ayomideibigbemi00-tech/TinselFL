"""Generated examples and questions: SS3 binary operations, functions and
calculus."""

from __future__ import annotations

import random
from fractions import Fraction

from ..qlib import Problem, frac, linear, simple, sup
from .sss2_geometry_trig import _tidy, _wrap


def _p(v) -> str:
    text = frac(v) if isinstance(v, Fraction) else str(v)
    return f"({text})" if text.startswith("-") else text


def _x(power: int) -> str:
    return "" if power == 0 else "x" if power == 1 else f"x{sup(power)}"


def _poly(terms: dict[int, int]) -> str:
    """{3: 2, 1: -5, 0: 4} -> '2x³ - 5x + 4'."""

    return linear([(terms[k], _x(k)) for k in sorted(terms, reverse=True)])


def _diff(terms: dict[int, int]) -> dict[int, int]:
    return {k - 1: c * k for k, c in terms.items() if k != 0}


def _value(terms: dict[int, int], x) -> Fraction:
    return sum(Fraction(c) * Fraction(x) ** k for k, c in terms.items())


def _distinct(answer: str, options) -> list[str]:
    out = []
    for o in options:
        if o != answer and o not in out:
            out.append(o)
    return out[:3]


# -------------------------------------------------------- binary operations

OPERATIONS = [
    ("*", "2a + b", lambda a, b: 2 * a + b),
    ("∘", "a² - b", lambda a, b: a * a - b),
    ("Δ", "ab - a", lambda a, b: a * b - a),
    ("*", "a + b - ab", lambda a, b: a + b - a * b),
    ("⊕", "3a - 2b", lambda a, b: 3 * a - 2 * b),
    ("*", "a² + b²", lambda a, b: a * a + b * b),
    ("∘", "ab + a + b", lambda a, b: a * b + a + b),
    ("Δ", "a - 2b", lambda a, b: a - 2 * b),
    ("⊗", "2ab", lambda a, b: 2 * a * b),
    ("*", "a + b + ab", lambda a, b: a + b + a * b),
    ("⊕", "a² - b²", lambda a, b: a * a - b * b),
    ("∘", "4a - b", lambda a, b: 4 * a - b),
]
# Forms that are linear in a, for "find x if x op k = v": (text, coefficient of a, constant term) as functions of k.
SOLVABLE = [
    ("*", "2a + b", lambda k: 2, lambda k: k),
    ("Δ", "ab - a", lambda k: k - 1, lambda k: 0),
    ("⊕", "3a - 2b", lambda k: 3, lambda k: -2 * k),
    ("∘", "ab + a + b", lambda k: k + 1, lambda k: k),
    ("Δ", "a - 2b", lambda k: 1, lambda k: -2 * k),
    ("∘", "4a - b", lambda k: 4, lambda k: -k),
    ("⊗", "2ab", lambda k: 2 * k, lambda k: 0),
]


def binary_operations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    sym, text, fn = rng.choice(OPERATIONS)

    if kind in (0, 1):
        lo = 1 if kind == 0 else -6
        a, b = r(lo, 9), r(lo, 9)
        if kind == 1 and a >= 0 and b >= 0:
            a = -r(1, 6)
        value = fn(a, b)
        return Problem(
            f"a {sym} b = {text}. What is {_p(a)} {sym} {_p(b)}?",
            value,
            [
                simple(
                    "Put the first number in place of a and the second in place of b, then work it out."
                ),
                f"Put a = {a} and b = {b} into {text}.",
                f"{_p(a)} {sym} {_p(b)} = {value}.",
            ],
            title="Using a binary operation",
        )

    if kind == 2:
        sym, text, coef, const = rng.choice(SOLVABLE)
        while True:
            k = r(-5, 9)
            x = r(-6, 9)
            if coef(k) != 0:
                break
        v = coef(k) * x + const(k)
        return Problem(
            f"a {sym} b = {text}. Find x if x {sym} {_p(k)} = {v}.",
            x,
            [
                simple(
                    "Use the rule with x as the first number, then solve the equation."
                ),
                f"x {sym} {_p(k)} = {linear([(coef(k), 'x'), (const(k), '')])}.",
                f"{linear([(coef(k), 'x'), (const(k), '')])} = {v}, so x = {x}.",
            ],
            title="Solving with a binary operation",
        )

    a, b, c = r(-3, 5), r(-3, 5), r(-3, 5)
    first = fn(a, b)
    value = fn(first, c)
    if abs(value) > 2000:
        return binary_operations(rng, level)
    return Problem(
        f"a {sym} b = {text}. What is ({_p(a)} {sym} {_p(b)}) {sym} {_p(c)}?",
        value,
        [
            simple(
                "Work out the brackets first, then use that answer in the next operation."
            ),
            f"Brackets first: {_p(a)} {sym} {_p(b)} = {first}.",
            f"Then {_p(first)} {sym} {_p(c)} = {value}.",
        ],
        title="Two operations in a row",
    )


COMMUTATIVE = [
    ("a + b + ab", True),
    ("2a + b", False),
    ("a - b", False),
    ("ab + a + b", True),
    ("a² + b²", True),
    ("a + 2b", False),
    ("ab - a - b", True),
    ("a² - b", False),
    ("3ab", True),
    ("a²b", False),
    ("a + b - 5", True),
    ("2a - 2b", False),
]
CLOSURE = [
    (
        "Subtraction is closed on the set of whole numbers {0, 1, 2, 3, ...}.",
        False,
        "5 - 8 = -3 is not a whole number.",
    ),
    ("Addition is closed on the set of odd numbers.", False, "3 + 5 = 8 is not odd."),
    (
        "Multiplication is closed on the set of odd numbers.",
        True,
        "odd × odd is always odd.",
    ),
    (
        "Addition is closed on the set of even numbers.",
        True,
        "even + even is always even.",
    ),
    ("Division is closed on the set of integers.", False, "1 ÷ 2 is not an integer."),
    (
        "Multiplication is closed on the set {1, -1}.",
        True,
        "1 × 1, 1 × (-1) and (-1) × (-1) are all 1 or -1.",
    ),
    ("Addition is closed on the set {0, 1}.", False, "1 + 1 = 2 is not in the set."),
    ("Multiplication is closed on the set {0, 1}.", True, "every product is 0 or 1."),
    (
        "Subtraction is closed on the set of integers.",
        True,
        "the difference of two integers is an integer.",
    ),
    (
        "Multiplication is closed on the set of natural numbers {1, 2, 3, ...}.",
        True,
        "the product of two natural numbers is a natural number.",
    ),
    (
        "Division is closed on the set of non-zero rational numbers.",
        True,
        "a non-zero fraction divided by a non-zero fraction is a non-zero fraction.",
    ),
    (
        "Addition is closed on the set {-1, 0, 1}.",
        False,
        "1 + 1 = 2 is not in the set.",
    ),
]


def binary_operation_properties(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        c = rng.choice([v for v in range(-9, 10) if v])
        sym = rng.choice(["*", "∘", "Δ", "⊕"])
        op = linear([(1, "a"), (1, "b"), (c, "")])
        return Problem(
            f"a {sym} b = {op} on the real numbers. What is the identity element?",
            -c,
            [
                simple(
                    "The identity e changes nothing: a combined with e gives a back. Solve for e."
                ),
                f"The identity e satisfies a {sym} e = a: a + e {'+' if c > 0 else '-'} {abs(c)} = a.",
                f"So e = {-c}.",
            ],
            title="Identity element",
        )

    if kind == 1:
        c = rng.choice([v for v in range(-9, 10) if v])
        p = r(-9, 12)
        sym = rng.choice(["*", "∘", "Δ", "⊕"])
        op = linear([(1, "a"), (1, "b"), (c, "")])
        inv = -2 * c - p
        return Problem(
            f"a {sym} b = {op} on the real numbers, with identity {-c}. What is the inverse of {p}?",
            inv,
            [
                simple(
                    "The inverse of a number combines with it to give the identity."
                ),
                f"The inverse q satisfies {_p(p)} {sym} q = {-c}: {p} + q {'+' if c > 0 else '-'} {abs(c)} = {-c}.",
                f"So q = {inv}.",
            ],
            title="Inverse element",
        )

    if kind == 2:
        text, comm = rng.choice(COMMUTATIVE)
        sym = rng.choice(["*", "∘", "Δ", "⊕"])
        return Problem(
            f"The operation a {sym} b = {text} on the real numbers is commutative.",
            None,
            [
                simple(
                    "Commutative means the order does not matter. Swap a and b in the rule and see if it is the same."
                ),
                f"Commutative means a {sym} b = b {sym} a for all a and b: swap a and b and compare.",
                "Swapping gives the same expression, so it is commutative."
                if comm
                else "Swapping changes the expression (try a = 1, b = 2), so it is not commutative.",
            ],
            truth=comm,
            title="Commutativity",
        )

    text, closed, why = rng.choice(CLOSURE)
    return Problem(
        text,
        None,
        [
            simple(
                "Closed means every answer is still inside the set. One example outside the set is enough to say no."
            ),
            "Closed means the result is always in the set.",
            f"{why[0].upper()}{why[1:]}",
        ],
        truth=closed,
        title="Closure",
    )


# --------------------------------------------------------------- functions


def functions_mappings(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    name = rng.choice(["f", "g", "h"])

    if kind == 0:
        a, b, k = rng.choice([v for v in range(-6, 8) if v]), r(-9, 9), r(-5, 9)
        rule = linear([(a, "x"), (b, "")])
        return Problem(
            f"{name}(x) = {rule}. What is {name}({k})?",
            a * k + b,
            [
                simple("f(k) means: put k in place of x in the rule."),
                f"Replace x with {k}.",
                f"{name}({k}) = {a} × {_p(k)}{' + ' + str(b) if b > 0 else ' - ' + str(-b) if b else ''} = {a * k + b}.",
            ],
            title="Evaluating a function",
        )

    if kind == 1:
        b, c = r(-4, 4), r(-6, 6)
        domain = sorted(rng.sample(range(-3, 4), 4))
        images = sorted({x * x + b * x + c for x in domain})
        rule = linear([(1, "x²"), (b, "x"), (c, "")])
        answer = "{" + ", ".join(map(str, images)) + "}"
        return Problem(
            f"{name}(x) = {rule} with domain {{{', '.join(map(str, domain))}}}. What is the range?",
            answer,
            [
                simple(
                    "The range is the set of outputs. Put each input into the rule."
                ),
                "Work out the image of each value in the domain.",
                ", ".join(f"{name}({x}) = {x * x + b * x + c}" for x in domain) + ".",
                f"The range is {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    "{" + ", ".join(map(str, domain)) + "}",
                    "{"
                    + ", ".join(map(str, sorted({x * x + c for x in domain})))
                    + "}",
                    "{" + ", ".join(map(str, images[1:] or [images[0] - 1])) + "}",
                    "{" + ", ".join(str(v + 1) for v in images) + "}",
                ],
            ),
            title="Domain and range",
        )

    if kind == 2:
        a, b = rng.choice([v for v in range(-5, 6) if v not in (0, 1)]), r(-9, 9)
        x = r(-6, 8)
        v = a * x + b
        rule = linear([(b, ""), (a, "x")]) if b else linear([(a, "x")])
        return Problem(
            f"{name}(x) = {rule}. For what value of x is {name}(x) = {v}?",
            x,
            [
                simple(
                    "f(x) = k means the output is k. Set the rule equal to k and solve for x."
                )
            ]
            + (
                [f"{rule} = {v}.", f"{linear([(a, 'x')])} = {v - b}, so x = {x}."]
                if b
                else [f"{rule} = {v}, so x = {v} ÷ {_p(a)} = {x}."]
            ),
            title="Solving f(x) = k",
        )

    a, b, c = r(1, 3), r(-5, 5), r(-6, 6)
    p, q = rng.sample(range(-4, 5), 2)
    rule = linear([(a, "x²"), (b, "x"), (c, "")])
    fp, fq = a * p * p + b * p + c, a * q * q + b * q + c
    op = rng.choice(["+", "-"])
    value = fp + fq if op == "+" else fp - fq
    return Problem(
        f"{name}(x) = {rule}. What is {name}({p}) {op} {name}({q})?",
        value,
        [
            simple("Work out each value of the function first, then combine them."),
            f"{name}({p}) = {fp} and {name}({q}) = {fq}.",
            f"{fp} {op} {_p(fq)} = {value}.",
        ],
        title="Combining values",
    )


def _inverse_text(a: int, b: int) -> str:
    """Inverse of x -> ax + b."""

    top = linear([(1, "x"), (-b, "")])
    if a == 1:
        return top
    if a == -1:
        return linear([(-1, "x"), (b, "")])
    if b == 0:
        return f"x/{a}" if a > 0 else f"-x/{-a}"
    return f"({top})/{a}" if a > 0 else f"({linear([(-1, 'x'), (b, '')])})/{-a}"


def composite_inverse_functions(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    a, b = rng.choice([2, 3, 4, 5, -2, -3]), r(-7, 7) or 5
    f = linear([(a, "x"), (b, "")])

    if kind in (0, 1):
        g_shift = r(-4, 4)
        g = linear([(1, "x²"), (g_shift, "")])
        k = r(-4, 5)
        if kind == 0:
            inner = k * k + g_shift
            value = a * inner + b
            return Problem(
                f"f(x) = {f} and g(x) = {g}. What is f(g({k}))?",
                value,
                [
                    simple("fg(x) means do g first, then f. Work from the inside out."),
                    f"g({k}) = {_p(k)}² {'+' if g_shift >= 0 else '-'} {abs(g_shift)} = {inner}.",
                    f"f({inner}) = {a} × {_p(inner)}{' + ' + str(b) if b > 0 else ' - ' + str(-b) if b else ''} = {value}.",
                ],
                title="Composite functions",
            )
        inner = a * k + b
        value = inner * inner + g_shift
        return Problem(
            f"f(x) = {f} and g(x) = {g}. What is g(f({k}))?",
            value,
            [
                simple("fg(x) means do g first, then f. Work from the inside out."),
                f"f({k}) = {inner}.",
                f"g({inner}) = {_p(inner)}² {'+' if g_shift >= 0 else '-'} {abs(g_shift)} = {value}.",
            ],
            title="Composite functions",
        )

    if kind == 2:
        answer = _inverse_text(a, b)
        return Problem(
            f"f(x) = {f}. Which is f⁻¹(x)?",
            answer,
            [
                simple(
                    "The inverse undoes the function. Make x the subject, then swap the letters."
                ),
                f"Write y = {f} and make x the subject: x = {answer.replace('x', 'y')}.",
                f"So f⁻¹(x) = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _inverse_text(a, -b),
                    f"({linear([(1, 'x'), (b, '')])})/{abs(a)}"
                    if abs(a) != 1
                    else linear([(1, "x"), (b, "")]),
                    linear([(1, "x"), (-b, "")]) + (f"/{a}" if a > 0 else f"/({a})")
                    if abs(a) != 1
                    else linear([(1, "x"), (-b, "")]),
                    f"1/({f})",
                ],
            ),
            title="Inverse functions",
        )

    q = rng.choice([2, 3, 4, 5])
    pp = rng.choice([v for v in range(-6, 10) if v])
    k = r(-4, 9)
    inv = q * k - pp
    return Problem(
        f"f(x) = (x {'+' if pp >= 0 else '-'} {abs(pp)})/{q}. What is f⁻¹({k})?",
        inv,
        [
            simple(
                "f⁻¹(k) is the input that gives the output k. Set f(x) = k and solve."
            ),
            f"f⁻¹({k}) is the x with f(x) = {k}: (x {'+' if pp >= 0 else '-'} {abs(pp)})/{q} = {k}.",
            f"x {'+' if pp >= 0 else '-'} {abs(pp)} = {q * k}, so x = {inv}.",
        ],
        title="Using an inverse",
    )


# ----------------------------------------------------------------- calculus


def limits_first_principles(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        terms = {2: r(-3, 3), 1: r(-6, 6), 0: r(-9, 9)}
        if not terms[2] and not terms[1]:
            terms[1] = 2
        a = r(-4, 5)
        value = _value(terms, a)
        return Problem(
            f"What is lim(x → {a}) ({_poly(terms)})?",
            int(value),
            [
                simple(
                    "Try putting the value straight in. If you get a normal number, that is the limit."
                ),
                "A polynomial is continuous, so substitute directly.",
                f"{_poly(terms).replace('x', f'({a})')} = {int(value)}.",
            ],
            title="Limits by substitution",
        )

    if kind == 1:
        root = rng.choice([v for v in range(-6, 7) if v])
        other = r(-7, 7)
        b, c = -(root + other), root * other
        top = linear([(1, "x²"), (b, "x"), (c, "")])
        bottom = linear([(1, "x"), (-root, "")])
        value = root - other
        return Problem(
            f"What is lim(x → {root}) ({top})/({bottom})?",
            value,
            [
                simple(
                    "Putting the value in gives 0/0, so factorise, cancel the common bracket, then put the value in."
                ),
                f"Direct substitution gives 0/0, so factorise: ({bottom})({linear([(1, 'x'), (-other, '')])}).",
                f"Cancel ({bottom}) and substitute x = {root}: {root} {'-' if other >= 0 else '+'} {abs(other)} = {value}.",
            ],
            title="Limits by factorising",
        )

    if kind == 2:
        k = rng.choice([v for v in range(-6, 8) if v not in (0, 1)])
        m = r(-6, 6)
        f = linear([(k, "x²"), (m, "x")])
        answer = linear([(2 * k, "x"), (k, "h"), (m, "")])
        return Problem(
            f"For f(x) = {f}, [f(x + h) - f(x)]/h simplifies to which expression?",
            answer,
            [
                simple(
                    "Work out f(x + h) - f(x) by expanding the brackets. The terms without h cancel."
                ),
                f"f(x + h) - f(x) = {k}(2xh + h²){' + ' + str(m) + 'h' if m > 0 else ' - ' + str(-m) + 'h' if m else ''}.",
                f"Divide by h: {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    linear([(2 * k, "x"), (m, "")]),
                    linear([(k, "x"), (k, "h"), (m, "")]),
                    linear([(2 * k, "x"), (2 * k, "h"), (m, "")]),
                    linear([(2 * k, "x"), (k, "h")]),
                ],
            ),
            title="The difference quotient",
        )

    k = rng.choice([v for v in range(-5, 7) if v])
    m = r(-8, 8)
    c = r(-9, 9)
    terms = {2: k, 1: m, 0: c}
    answer = linear([(2 * k, "x"), (m, "")])
    return Problem(
        f"From first principles, what is the derivative of y = {_poly(terms)}?",
        answer,
        [
            simple(
                "Divide by h, then let h shrink to 0. Any term with h in it disappears."
            ),
            f"[f(x + h) - f(x)]/h = {linear([(2 * k, 'x'), (k, 'h'), (m, '')])}.",
            f"As h → 0 this becomes {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                linear([(2 * k, "x"), (m, ""), (c, "")]),
                linear([(k, "x"), (m, "")]),
                linear([(2 * k, "x²"), (m, "x")]),
                linear([(2 * k, "x"), (-m, "")]),
            ],
        ),
        title="Derivative from first principles",
    )


def differentiation_rules(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a = rng.choice([v for v in range(-9, 10) if v not in (0, 1)])
        n = r(2, 7)
        answer = _poly({n - 1: a * n})
        return Problem(
            f"Differentiate y = {_poly({n: a})}.",
            answer,
            [
                simple("Bring the power down to multiply, then take 1 off the power."),
                "d/dx (axⁿ) = naxⁿ⁻¹.",
                f"dy/dx = {n} × {_p(a)}{_x(n - 1)} = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _poly({n - 1: a}),
                    _poly({n: a * n}),
                    _poly({n + 1: a * n}),
                    _poly({n - 1: a * (n - 1)}),
                ],
            ),
            title="Differentiating a power",
        )

    if kind == 1:
        terms = {3: r(-4, 5), 2: r(-6, 6), 1: r(-9, 9), 0: r(1, 9)}
        terms = {k: v for k, v in terms.items() if v} or {2: 3, 0: 1}
        if 3 not in terms and 2 not in terms:
            terms[2] = 2
        d = _diff(terms)
        answer = _poly(d)
        return Problem(
            f"Differentiate y = {_poly(terms)}.",
            answer,
            [
                simple(
                    "Do each term on its own: bring the power down, take 1 off the power."
                ),
                "Differentiate term by term; a constant gives 0.",
                f"dy/dx = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _poly(d) + f" + {terms[0]}"
                    if terms.get(0)
                    else _poly({k: v + 1 for k, v in d.items()}),
                    _poly({k - 1: v for k, v in terms.items() if k}),
                    _poly({k + 1: v for k, v in d.items()}),
                    _poly({k: -v for k, v in d.items()}),
                ],
            ),
            title="Differentiating a polynomial",
        )

    if kind == 2:
        a = rng.choice([1, 2, 3, 4, 5, 6, -2, -3])
        n = r(1, 4)
        x_n = "x" if n == 1 else f"x{sup(n)}"
        x_n1 = f"x{sup(n + 1)}"
        coef = -a * n
        answer = f"{coef}/{x_n1}"
        return Problem(
            f"Differentiate y = {a}/{x_n}.",
            answer,
            [
                simple(
                    "Write the fraction as a negative power first, then use the power rule."
                ),
                f"Write y = {'' if a == 1 else '-' if a == -1 else a}x⁻{sup(n)}.",
                f"dy/dx = {-n} × {'' if a == 1 else _p(a)}x⁻{sup(n + 1)} = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    f"{-coef}/{x_n1}",
                    f"{coef}/{x_n}" if n > 1 else f"{coef}/x",
                    (f"{a * n}/x{sup(n - 1)}" if n > 2 else f"{a * n}/x")
                    if n > 1
                    else f"{a}",
                    f"{-a}/{x_n1}" if n > 1 else f"{-a * 2}/x³",
                ],
            ),
            title="Negative powers",
        )

    p, q = rng.choice([v for v in range(-6, 7) if v]), r(-6, 6)
    m = rng.choice([1, 1, 2, 3])
    expanded = {2: m, 1: m * q + p, 0: p * q}
    answer = _poly(_diff(expanded))
    left = linear([(m, "x"), (p, "")])
    right = linear([(1, "x"), (q, "")])
    return Problem(
        f"Differentiate y = ({left})({right}).",
        answer,
        [
            simple(
                "The power rule needs single terms, so multiply out the brackets first."
            ),
            f"Expand first: y = {_poly(expanded)}.",
            f"dy/dx = {answer}.",
        ],
        distractors=_distinct(
            answer,
            [
                str(m),
                _poly({1: m, 0: m * q + p}),
                _poly({1: 2 * m, 0: p + q}),
                _poly({1: 2 * m, 0: -(m * q + p)}),
            ],
        ),
        title="Expanding before differentiating",
    )


def differentiation_applications(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        terms = {3: rng.choice([1, 1, 2, -1]), 2: r(-3, 3), 1: r(-6, 6), 0: r(-5, 5)}
        k = r(-3, 3)
        d = _diff(terms)
        g = int(_value(d, k))
        return Problem(
            f"What is the gradient of y = {_poly(terms)} at x = {k}?",
            g,
            [
                simple(
                    "dy/dx is the gradient formula. Find it, then put in the x-value."
                ),
                f"dy/dx = {_poly(d)}.",
                f"At x = {k}: {g}.",
            ],
            title="Gradient at a point",
        )

    if kind == 1:
        a = rng.choice([1, 2, 3, -1, -2])
        t = r(-6, 6)
        b = -2 * a * t
        c = r(-9, 9)
        y_poly = {2: a, 1: b, 0: c}
        return Problem(
            f"At what value of x does y = {_poly(y_poly)} have a turning point?",
            t,
            [
                simple(
                    "At a turning point the gradient is 0. Find dy/dx and set it equal to 0."
                ),
                f"dy/dx = {_poly(_diff(y_poly))}.",
                f"Set dy/dx = 0: {_poly(_diff(y_poly))} = 0, so x = {t}.",
            ],
            title="Turning points",
        )

    if kind == 2:
        s = {3: r(1, 2), 2: r(-4, 4), 1: r(-6, 6)}
        t = r(1, 5)
        v = _diff(s)
        if rng.random() < 0.5:
            val = int(_value(v, t))
            return Problem(
                f"A particle moves so that s = {_poly(s).replace('x', 't')} metres after t seconds. What is its velocity at t = {t}, in m/s?",
                val,
                [
                    simple(
                        "Velocity is how fast the distance changes, so differentiate s."
                    ),
                    f"v = ds/dt = {_poly(v).replace('x', 't')}.",
                    f"At t = {t}: v = {val} m/s.",
                ],
                title="Velocity",
            )
        acc = _diff(v)
        val = int(_value(acc, t))
        return Problem(
            f"A particle moves so that s = {_poly(s).replace('x', 't')} metres after t seconds. What is its acceleration at t = {t}, in m/s²?",
            val,
            [
                simple(
                    "Acceleration is how fast the velocity changes, so differentiate twice."
                ),
                f"v = {_poly(v).replace('x', 't')}, a = dv/dt = {_poly(acc).replace('x', 't')}.",
                f"At t = {t}: a = {val} m/s².",
            ],
            title="Acceleration",
        )

    if rng.random() < 0.5:
        k = rng.choice([1, 2, 3, 4, 5])
        best = r(3, 25)
        p = 2 * k * best
        thing = rng.choice(["items", "bags", "crates", "chairs"])
        return Problem(
            f"A trader's profit is P = {p}x - {k if k > 1 else ''}x² thousand naira for x {thing}. For what x is the profit greatest?",
            best,
            [
                simple(
                    "The profit is biggest where its gradient is 0. Differentiate and set it equal to 0."
                ),
                f"dP/dx = {p} - {2 * k}x.",
                f"Set it to 0: {2 * k}x = {p}, so x = {best}. (d²P/dx² = {-2 * k} < 0, so this is a maximum.)",
            ],
            title="Maximum profit",
        )
    a, b = rng.sample(range(-4, 5), 2)
    # y' = 3(x - a)(x - b) -> y = x³ - (3/2)(a+b)x² + 3abx; keep it integer with even a+b
    if (a + b) % 2:
        return differentiation_applications(rng, level)
    terms = {3: 1, 2: -3 * (a + b) // 2, 1: 3 * a * b}
    pt = rng.choice([a, b])
    second = 6 * pt - 3 * (a + b)
    yv = int(_value(terms, pt))
    answer = "Maximum" if second < 0 else "Minimum"
    return Problem(
        f"The point ({pt}, {yv}) is a turning point of y = {_poly(terms)}. Is it a maximum or a minimum?",
        answer,
        [
            simple(
                "Differentiate twice. Positive means a minimum, negative means a maximum."
            ),
            f"d²y/dx² = {_poly({1: 6, 0: -3 * (a + b)})}.",
            f"At x = {pt}: d²y/dx² = {second}, which is {'negative' if second < 0 else 'positive'}, so it is a {answer.lower()}.",
        ],
        distractors=["Maximum", "Minimum", "Neither"],
        title="Nature of a turning point",
    )


def _integral(terms: dict[int, int]) -> dict[int, int]:
    return {k + 1: c // (k + 1) for k, c in terms.items()}


def integration(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(1, 5)
        a = (n + 1) * rng.choice([v for v in range(-4, 6) if v])
        answer = _poly({n + 1: a // (n + 1)}) + " + c"
        return Problem(
            f"Find ∫ {_poly({n: a})} dx.",
            answer,
            [
                simple("Add 1 to the power, then divide by the new power. Add c."),
                "∫ axⁿ dx = axⁿ⁺¹/(n + 1) + c.",
                f"∫ {_poly({n: a})} dx = {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _poly({n + 1: a}) + " + c",
                    _poly({n - 1: a * n}) if n > 1 else str(a),
                    _poly({n + 1: a // (n + 1)}),
                ],
            ),
            title="Integrating a power",
        )

    if kind == 1:
        terms = {2: 3 * r(-2, 3), 1: 2 * r(-4, 4), 0: r(-9, 9)}
        terms = {k: v for k, v in terms.items() if v}
        if len(terms) < 2:
            terms = {1: 4, 0: 3}
        integ = _integral(terms)
        answer = _poly(integ) + " + c"
        return Problem(
            f"Find ∫ ({_poly(terms)}) dx.",
            answer,
            [
                simple(
                    "Do each term on its own: add 1 to the power and divide by the new power."
                ),
                "Integrate term by term and add a constant c.",
                f"= {answer}.",
            ],
            distractors=_distinct(
                answer,
                [
                    _poly({k + 1: v for k, v in terms.items()}) + " + c",
                    _poly({k: v for k, v in integ.items() if k != 1}) + " + c"
                    if 1 in integ
                    else _poly(integ),
                    _poly(_diff(terms)) + " + c",
                    _poly(integ),
                ],
            ),
            title="Integrating a polynomial",
        )

    if kind == 2:
        m = rng.choice([2, 4, 6, -2, 3 * 2])
        b = r(-5, 5)
        x0, y0 = r(-3, 4), r(-10, 12)
        grad = {1: m, 0: b} if b else {1: m}
        integ = _integral(grad)
        c = y0 - int(_value(integ, x0))
        return Problem(
            f"dy/dx = {_poly(grad)} and the curve passes through ({x0}, {y0}). What is the constant c in y = {_poly(integ)} + c?",
            c,
            [
                simple(
                    "Integrate the gradient to get y, then use the known point to find c."
                ),
                f"y = {_poly(integ)} + c.",
                f"At ({x0}, {y0}): {y0} = {int(_value(integ, x0))} + c, so c = {c}.",
            ],
            title="Finding the constant",
        )

    grad = {2: 3 * r(1, 3), 1: 2 * r(-3, 3), 0: r(-5, 5)}
    grad = {k: v for k, v in grad.items() if v}
    integ = _integral(grad)
    x0, y0 = r(-2, 3), r(-10, 20)
    c = y0 - int(_value(integ, x0))
    x1 = r(-3, 3)
    while x1 == x0:
        x1 = r(-3, 3)
    y1 = int(_value(integ, x1)) + c
    return Problem(
        f"dy/dx = {_poly(grad)} and y = {y0} when x = {x0}. What is y when x = {x1}?",
        y1,
        [
            simple(
                "Integrate the gradient to get y, then put in the known point to find c."
            ),
            f"y = {_poly(integ)} + c.",
            f"{y0} = {int(_value(integ, x0))} + c, so c = {c}.",
            f"At x = {x1}: y = {int(_value(integ, x1))} + {_p(c)} = {y1}.",
        ],
        title="Using a known point",
    )


def definite_integrals(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        n = r(1, 3)
        a = (n + 1) * r(1, 4)
        lo, hi = 0, r(1, 4)
        terms = {n: a}
    elif kind == 1:
        terms = {1: 2 * r(-3, 4) or 2, 0: r(-5, 6)}
        lo, hi = sorted(rng.sample(range(-2, 5), 2))
    elif kind == 2:
        a = rng.choice([1, 3, 6])
        hi = 3 * r(1, 2) if a == 1 else r(1, 4)
        lo = 0
        terms = {2: a}
        area = Fraction(a, 3) * hi**3
        return Problem(
            f"Find the area under y = {_poly(terms)} from x = 0 to x = {hi}, in square units.",
            area,
            [
                simple(
                    "The area under the curve is the definite integral. Integrate, then top limit minus bottom limit."
                ),
                f"Area = ∫ from 0 to {hi} of {_poly(terms)} dx = [{ {1: 'x³/3', 3: 'x³', 6: '2x³'}[a] }] from 0 to {hi}.",
                f"= { {1: f'{hi}³/3', 3: f'{hi}³', 6: f'2 × {hi}³'}[a] } - 0 = {frac(area)}.",
            ],
            title="Area under a curve",
        )
    else:
        terms = {3: 4 * r(1, 2), 1: 2 * r(-3, 3), 0: r(-3, 3)}
        terms = {k: v for k, v in terms.items() if v}
        lo, hi = sorted(rng.sample(range(-1, 4), 2))
    integ = _integral(terms)
    upper, lower = _value(integ, hi), _value(integ, lo)
    value = upper - lower
    return Problem(
        f"Evaluate ∫ from {lo} to {hi} of {_poly(terms) if len(terms) == 1 else '(' + _poly(terms) + ')'} dx.",
        value,
        [
            simple(
                "Integrate, leave out c, then put in the top limit and take away the bottom limit."
            ),
            f"The integral is {_poly(integ)}.",
            f"[{_poly(integ)}] from {lo} to {hi} = {frac(upper)} - {_p(lower)} = {frac(value)}.",
        ],
        title="Definite integrals",
    )


GENERATORS = {
    "sss3_binary_operations": _wrap(binary_operations, "Binary operations"),
    "sss3_binary_operation_properties": _wrap(
        binary_operation_properties, "Properties of binary operations"
    ),
    "sss3_functions_mappings": _wrap(functions_mappings, "Functions and mappings"),
    "sss3_composite_inverse_functions": _wrap(
        composite_inverse_functions, "Composite and inverse functions"
    ),
    "sss3_limits_first_principles": _wrap(
        limits_first_principles, "Limits and first principles"
    ),
    "sss3_differentiation_rules": _wrap(differentiation_rules, "Differentiation"),
    "sss3_differentiation_applications": _wrap(
        differentiation_applications, "Using differentiation"
    ),
    "sss3_integration": _wrap(integration, "Integration"),
    "sss3_definite_integrals": _wrap(_tidy(definite_integrals), "Definite integrals"),
}
