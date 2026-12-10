"""Generated examples and questions: SS1 sets, Venn diagrams and logic."""

from __future__ import annotations

import random

from ..qlib import Problem, build, simple

TF = ["True", "False"]


def _wrap(maker, title):
    def generate(rng, avoid=()):
        return build(rng, maker, title=title, avoid=avoid)

    return generate


def _set(items) -> str:
    return "{" + ", ".join(str(item) for item in sorted(items)) + "}"


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, int(n**0.5) + 1))


def _factors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def _tf(value: bool) -> str:
    return "True" if value else "False"


def _sum(parts) -> str:
    return " + ".join(str(part) for part in parts)


# ------------------------------------------------------------ set notation


RULES = [
    ("a multiple of {k}", lambda x, k: x % k == 0, (3, 9)),
    ("a factor of {k}", lambda x, k: k % x == 0, (12, 60)),
    ("a prime number", lambda x, k: _is_prime(x), (0, 0)),
    ("an odd number", lambda x, k: x % 2 == 1, (0, 0)),
    ("a perfect square", lambda x, k: int(x**0.5) ** 2 == x, (0, 0)),
]


def _rule_set(rng: random.Random) -> tuple[str, list[int]]:
    words, test, (low_k, high_k) = rng.choice(RULES)
    k = rng.randint(low_k, high_k) if low_k else 0

    if "factor" in words:
        low, high = 1, k
    else:
        low = rng.randint(1, 20)
        high = low + rng.randint(15, 40)

    members = [x for x in range(low, high + 1) if test(x, k)]
    rule = words.format(k=k)

    if "factor" in words:
        return f"{{x : x is {rule}}}", members

    return f"{{x : x is {rule}, {low} ≤ x ≤ {high}}}", members


def set_notation(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        while True:
            text, members = _rule_set(rng)
            if 2 <= len(members) <= 12:
                break
        return Problem(
            f"A = {text}. What is n(A)?",
            len(members),
            [
                simple(
                    "Read the rule after the colon. It tells you which numbers belong. List them, then count them."
                ),
                f"List the members: A = {_set(members)}.",
                f"Count them: n(A) = {len(members)}.",
            ],
            title="Listing a set from a rule",
        )

    if kind == 1:
        size = r(2, 6)
        members = rng.sample(range(1, 40), size)
        proper = rng.random() < 0.5
        count = 2**size - (1 if proper else 0)
        word = "proper subsets" if proper else "subsets"
        steps = [
            simple(
                "For each member you choose 'in' or 'out' of the subset: 2 choices each time. So n members give 2 × 2 × ... = 2ⁿ subsets, including ∅ and the set itself. A proper subset is any subset except the set itself."
            ),
            f"The set has {size} elements, so it has 2{str(size).translate(_SUP)} = {2**size} subsets.",
        ]
        if proper:
            steps.append(
                f"Leave out the set itself: {2**size} - 1 = {count} proper subsets."
            )
        return Problem(
            f"How many {word} does {_set(members)} have?",
            count,
            steps,
            title="Counting subsets",
        )

    if kind == 2:
        n = rng.choice([12, 18, 20, 24, 28, 30, 36, 40, 42, 45, 48, 54, 56, 60, 72])
        factors = _factors(n)
        size = r(2, 3)
        if rng.random() < 0.5:
            chosen = rng.sample(factors[1:], size)
            truth = True
        else:
            chosen = rng.sample(factors[1:], size - 1)
            chosen.append(rng.choice([x for x in range(2, n) if n % x]))
            truth = False
        missing = [x for x in chosen if n % x]
        return Problem(
            f"F = {{x : x is a factor of {n}}}. {_set(chosen)} ⊆ F.",
            None,
            [
                simple(
                    "A ⊆ F means every member of A is also in F. List F, then check each member."
                ),
                f"F = {_set(factors)}.",
                (
                    f"Every member of {_set(chosen)} is in F, so it is a subset."
                    if truth
                    else f"{missing[0]} is not a factor of {n}, so {_set(chosen)} is not a subset of F."
                ),
            ],
            truth=truth,
            title="Subsets",
        )

    size = r(3, 5)
    first = rng.sample(range(1, 30), size)
    shape = rng.choice(["equal", "equivalent", "neither"])
    if shape == "equal":
        second = rng.sample(first, size)
        if second == first:
            second = second[::-1]
    elif shape == "equivalent":
        second = rng.sample(range(1, 30), size)
        while sorted(second) == sorted(first):
            second = rng.sample(range(1, 30), size)
    else:
        second = rng.sample(range(1, 30), size + rng.choice([-1, 1]))
    answer = (
        "Equal"
        if sorted(first) == sorted(second)
        else "Equivalent but not equal"
        if len(first) == len(second)
        else "Neither equal nor equivalent"
    )
    reason = {
        "Equal": "They have exactly the same members (order does not matter), so they are equal.",
        "Equivalent but not equal": f"Both have {size} members, but the members differ, so they are only equivalent.",
        "Neither equal nor equivalent": f"n(P) = {len(first)} and n(Q) = {len(second)}, so they are neither.",
    }[answer]
    p_text = "{" + ", ".join(map(str, first)) + "}"
    q_text = "{" + ", ".join(map(str, second)) + "}"
    return Problem(
        f"P = {p_text} and Q = {q_text}. How are P and Q related?",
        answer,
        [
            simple(
                "Equal sets have exactly the same members. Equivalent sets have the same number of members. Count first, then compare the members."
            ),
            f"n(P) = {len(first)}, n(Q) = {len(second)}.",
            reason,
        ],
        distractors=[
            "Equal",
            "Equivalent but not equal",
            "Neither equal nor equivalent",
            "Disjoint and equal",
        ],
        title="Equal and equivalent sets",
    )


_SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


# ------------------------------------------------------------ set operations


def set_operations(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))

    if kind == 0:
        a, b = r(8, 40), r(8, 40)
        both = r(2, min(a, b) - 1)
        if rng.random() < 0.5:
            return Problem(
                f"n(A) = {a}, n(B) = {b} and n(A ∩ B) = {both}. What is n(A ∪ B)?",
                a + b - both,
                [
                    simple(
                        "Adding n(A) and n(B) counts the members in both sets twice. Take the overlap away once."
                    ),
                    "n(A ∪ B) = n(A) + n(B) - n(A ∩ B).",
                    f"= {a} + {b} - {both} = {a + b - both}.",
                ],
                title="The counting rule",
            )
        return Problem(
            f"n(A) = {a}, n(B) = {b} and n(A ∪ B) = {a + b - both}. What is n(A ∩ B)?",
            both,
            [
                simple(
                    "Use n(A ∪ B) = n(A) + n(B) - n(A ∩ B), and rearrange it to find the overlap."
                ),
                "n(A ∩ B) = n(A) + n(B) - n(A ∪ B).",
                f"= {a} + {b} - {a + b - both} = {both}.",
            ],
            title="The counting rule",
        )

    top = r(10, 15)
    universe = list(range(1, top + 1))
    first = sorted(rng.sample(universe, r(4, 6)))
    second = sorted(rng.sample(universe, r(4, 6)))
    while not (set(first) & set(second)) or set(first) <= set(second):
        second = sorted(rng.sample(universe, r(4, 6)))
    a, b = set(first), set(second)
    head = f"U = {{1, 2, 3, ..., {top}}}, A = {_set(a)} and B = {_set(b)}."

    if kind == 1:
        union, inter = a | b, a & b
        if rng.random() < 0.5:
            return Problem(
                f"{head} What is A ∩ B?",
                _set(inter),
                [
                    (
                        f"The members in both A and B are {', '.join(map(str, sorted(inter)))}."
                        if len(inter) > 1
                        else f"The only member in both A and B is {min(inter)}."
                    ),
                    f"A ∩ B = {_set(inter)}.",
                ],
                distractors=[
                    _set(union),
                    _set(a - b),
                    _set(b - a) if b - a else _set(a),
                ],
                title="Intersection",
            )
        return Problem(
            f"{head} What is n(A ∪ B)?",
            len(union),
            [
                simple(
                    "∪ (union) means everything in A or B or both. Write each member only once."
                ),
                f"A ∪ B = {_set(union)} (each member listed once).",
                f"n(A ∪ B) = {len(union)}.",
            ],
            title="Union",
        )

    if kind == 2:
        comp = set(universe) - a
        if rng.random() < 0.5:
            return Problem(
                f"{head} What is A'?",
                _set(comp),
                [
                    simple(
                        "U is everything we are talking about. Go through U and cross out every member of A."
                    ),
                    "A' holds the members of U that are not in A.",
                    f"A' = {_set(comp)}.",
                ],
                distractors=[
                    _set(set(universe) - b),
                    _set(comp - {max(comp)}),
                    _set(b - a) if b - a != comp else _set(a),
                ],
                title="Complement",
            )
        outside = set(universe) - (a | b)
        return Problem(
            f"{head} What is n((A ∪ B)')?",
            len(outside),
            [
                simple(
                    "Work out the bracket first. The ' means 'not in': everything in U outside the bracket."
                ),
                f"A ∪ B = {_set(a | b)}, which has {len(a | b)} members.",
                f"n((A ∪ B)') = {top} - {len(a | b)} = {len(outside)}.",
            ],
            title="Complement of a union",
        )

    if rng.random() < 0.5:
        only = a - b
        return Problem(
            f"{head} What is n(A ∩ B')?",
            len(only),
            [
                simple("B' means not in B. A ∩ B' means in A and also not in B."),
                f"B' = {_set(set(universe) - b)}.",
                f"A ∩ B' = members of A that are not in B = {_set(only) if only else '∅'}.",
                f"n(A ∩ B') = {len(only)}.",
            ],
            title="Intersection with a complement",
        )
    both_out = set(universe) - (a & b)
    return Problem(
        f"{head} What is n((A ∩ B)')?",
        len(both_out),
        [
            simple(
                "Work out the bracket first. The ' means 'not in': everything in U outside the bracket."
            ),
            f"A ∩ B = {_set(a & b)}, which has {len(a & b)} members.",
            f"n((A ∩ B)') = {top} - {len(a & b)} = {len(both_out)}.",
        ],
        title="Complement of an intersection",
    )


# ---------------------------------------------------------------- Venn diagrams

PAIRS = [
    ("pupils", "study Biology", "study Chemistry"),
    ("traders", "sell rice", "sell beans"),
    ("students", "play football", "play basketball"),
    ("families", "own a car", "own a motorcycle"),
    ("teachers", "speak Yoruba", "speak Hausa"),
    ("customers", "bought bread", "bought milk"),
    ("pupils", "like mathematics", "like English"),
    ("people", "read the morning paper", "read the evening paper"),
    ("farmers", "grow maize", "grow cassava"),
    ("students", "joined the debate club", "joined the drama club"),
]


def venn_two_sets(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(3, int(level * 4))
    group, first, second = rng.choice(PAIRS)
    only_a, only_b, both = r(4, 30), r(4, 30), r(2, 15)
    neither = r(1, 12) if kind != 2 else 0
    a, b = only_a + both, only_b + both
    total = only_a + only_b + both + neither
    head = f"Of {total} {group}, {a} {first}, {b} {second}"

    if kind == 0:
        return Problem(
            f"{head}, and {both} do both. How many do neither?",
            neither,
            [
                simple(
                    "Fill the overlap first. Each total includes the people in both, so take the overlap away to get 'only'."
                ),
                f"Only the first: {a} - {both} = {only_a}. Only the second: {b} - {both} = {only_b}.",
                f"At least one: {only_a} + {both} + {only_b} = {total - neither}.",
                f"Neither: {total} - {total - neither} = {neither}.",
            ],
            title="Finding 'neither'",
        )

    if kind == 1:
        return Problem(
            f"{head}, and {both} do both. How many {first} only?",
            only_a,
            [
                simple(
                    "The first total includes the people who do both. Take those away."
                ),
                f"Take the overlap out of the first circle: {a} - {both} = {only_a}.",
            ],
            title="Only one set",
        )

    if kind == 2:
        return Problem(
            f"Of {total} {group}, {a} {first} and {b} {second}. Every one of them does at least "
            "one. How many do both?",
            both,
            [
                simple(
                    "We do not know the overlap, so call it x. Every region must add up to the total. Nobody is outside both circles."
                ),
                f"Let x do both. Then ({a} - x) + x + ({b} - x) = {total}.",
                f"{a + b} - x = {total}, so x = {both}.",
            ],
            title="Unknown overlap",
        )

    if rng.random() < 0.5:
        return Problem(
            f"{head}, and {neither} do neither. How many do both?",
            both,
            [
                simple(
                    "Take away the people in neither. The rest are in at least one circle. Then call the overlap x."
                ),
                f"In at least one: {total} - {neither} = {total - neither}.",
                f"Let x do both: {a} + {b} - x = {total - neither}.",
                f"x = {a + b} - {total - neither} = {both}.",
            ],
            title="Unknown overlap",
        )
    return Problem(
        f"{head}, and {neither} do neither. How many do exactly one of the two?",
        only_a + only_b,
        [
            simple(
                "First find the overlap with the counting rule, then take it out of each circle."
            ),
            f"Both: {a} + {b} - ({total} - {neither}) = {both}.",
            f"Exactly one: ({a} - {both}) + ({b} - {both}) = {only_a} + {only_b} = {only_a + only_b}.",
        ],
        title="Exactly one",
    )


TRIPLES = [
    ("pupils", "football (F)", "volleyball (V)", "tennis (T)", "play", "F", "V", "T"),
    ("people", "paper P", "paper Q", "paper R", "read", "P", "Q", "R"),
    ("students", "Physics (P)", "Chemistry (C)", "Biology (B)", "offer", "P", "C", "B"),
    ("traders", "yams (Y)", "garri (G)", "rice (R)", "sell", "Y", "G", "R"),
    (
        "households",
        "radio (R)",
        "television (T)",
        "computer (C)",
        "own a",
        "R",
        "T",
        "C",
    ),
]


def venn_three_sets(rng: random.Random, level: float) -> Problem:
    r = rng.randint
    kind = min(4, int(level * 5))
    group, n1, n2, n3, verb, l1, l2, l3 = rng.choice(TRIPLES)
    centre = r(1, 8)
    ab, bc, ac = r(1, 9), r(1, 9), r(1, 9)
    oa, ob, oc = r(3, 25), r(3, 25), r(3, 25)
    none = r(0, 12)
    total = centre + ab + bc + ac + oa + ob + oc + none
    na, nb, nc = oa + ab + ac + centre, ob + ab + bc + centre, oc + bc + ac + centre
    pab, pbc, pac = ab + centre, bc + centre, ac + centre
    prefix = "own" if verb == "own a" else verb
    data = (
        f"Of {total} {group}, {na} {verb} {n1}, {nb} {verb} {n2} and {nc} {verb} {n3}; "
        f"{pab} {prefix} {l1} and {l2}, {pbc} {prefix} {l2} and {l3}, "
        f"{pac} {prefix} {l1} and {l3}, and {centre} {prefix} all three."
    )
    exactly_two = [
        (
            f"{l1} and {l2} only: {pab} - {centre} = {ab}. {l2} and {l3} only: {pbc} - {centre} = {bc}. "
            f"{l1} and {l3} only: {pac} - {centre} = {ac}."
        )
    ]
    only_steps = [
        (
            f"{l1} only: {na} - {ab} - {ac} - {centre} = {oa}. "
            f"{l2} only: {nb} - {ab} - {bc} - {centre} = {ob}. "
            f"{l3} only: {nc} - {bc} - {ac} - {centre} = {oc}."
        )
    ]

    if kind == 0:
        if rng.random() < 0.5:
            return Problem(
                f"n({l1} ∩ {l2}) = {pab} and n({l1} ∩ {l2} ∩ {l3}) = {centre}. "
                f"How many are in {l1} and {l2} but not {l3}?",
                ab,
                [
                    simple(
                        "The pair total includes the people in all three (the centre). Take the centre away to get exactly those two."
                    ),
                    f"Subtract the centre from the pair total: {pab} - {centre} = {ab}.",
                ],
                title="Exactly two sets",
            )
        return Problem(
            f"n({l1}) = {na}. Inside circle {l1}, the regions '{l1} and {l2} only', "
            f"'{l1} and {l3} only' and 'all three' hold {ab}, {ac} and {centre}. "
            f"How many are in {l1} only?",
            oa,
            [
                simple(
                    "The circle's total includes the three inner regions. Take them all away to get the 'only' region."
                ),
                f"{l1} only = {na} - {ab} - {ac} - {centre} = {oa}.",
            ],
            title="Only one set",
        )

    if kind == 1:
        return Problem(
            f"{data} How many {verb} {n1} only?",
            oa,
            [
                simple(
                    "Work from the centre outwards. Each pair total includes the centre, "
                    "so take the centre away to get 'exactly two'. Each set total includes "
                    "three inner regions, so take those away to get 'only that set'."
                ),
                f"Centre: {centre}.",
                f"{l1} and {l2} only: {pab} - {centre} = {ab}. {l1} and {l3} only: {pac} - {centre} = {ac}.",
                f"{l1} only: {na} - {ab} - {ac} - {centre} = {oa}.",
            ],
            title="Only one set",
        )

    if kind == 2:
        return Problem(
            f"{data} How many {prefix} exactly one of the three?",
            oa + ob + oc,
            [
                simple(
                    "Work from the centre outwards. Each pair total includes the centre, "
                    "so take the centre away to get 'exactly two'. Each set total includes "
                    "three inner regions, so take those away to get 'only that set'."
                ),
                f"Centre: {centre}.",
                *exactly_two,
                *only_steps,
                f"Exactly one: {oa} + {ob} + {oc} = {oa + ob + oc}.",
            ],
            title="Exactly one",
        )

    if kind == 3:
        inside = total - none
        return Problem(
            f"{data} How many {prefix} none of the three?",
            none,
            [
                simple(
                    "Work from the centre outwards. Each pair total includes the centre, "
                    "so take the centre away to get 'exactly two'. Each set total includes "
                    "three inner regions, so take those away to get 'only that set'."
                ),
                f"Centre: {centre}.",
                *exactly_two,
                *only_steps,
                f"At least one: {_sum([oa, ob, oc, ab, bc, ac, centre])} = {inside}.",
                f"None: {total} - {inside} = {none}.",
            ],
            title="None of the three",
        )

    known = (
        f"Of {total} {group}, {na} {verb} {n1}, {nb} {verb} {n2} and {nc} {verb} {n3}; "
        f"{pab} {prefix} {l1} and {l2}, {pbc} {prefix} {l2} and {l3}, "
        f"{pac} {prefix} {l1} and {l3}, and {none} {prefix} none of them."
    )
    singles, doubles = na + nb + nc, pab + pbc + pac
    return Problem(
        f"{known} How many {prefix} all three?",
        centre,
        [
            simple(
                "Call the centre x. Adding the three set totals counts the pair regions twice and the centre three times. Taking away the pair totals fixes the pairs but removes the centre completely, so add x back."
            ),
            "n(U) - none = n(A) + n(B) + n(C) - (sum of the pair totals) + x, where x is the centre.",
            f"{total} - {none} = {na} + {nb} + {nc} - ({pab} + {pbc} + {pac}) + x.",
            f"{total - none} = {singles} - {doubles} + x = {singles - doubles} + x, so x = {centre}.",
        ],
        title="Unknown centre",
    )


# ------------------------------------------------------------------ logic


def _fact(rng: random.Random) -> tuple[str, bool, str, str, list[str]]:
    """A simple statement about numbers: (text, truth, reason, negation, wrong
    negations)."""

    kind = rng.randrange(6)

    if kind == 0:
        n = rng.randint(11, 99)
        truth = _is_prime(n)
        small = next((d for d in range(2, n) if n % d == 0), None)
        reason = (
            f"{n} has only the factors 1 and {n}."
            if truth
            else f"{n} = {small} × {n // small}."
        )
        wrong = [f"{n} is an even number", f"{n + 1} is not a prime number"]
        return (
            f"{n} is a prime number",
            truth,
            reason,
            f"{n} is not a prime number",
            wrong,
        )
    if kind == 1:
        n, k = rng.randint(20, 150), rng.randint(3, 9)
        truth = n % k == 0
        reason = (
            f"{n} = {k} × {n // k}."
            if truth
            else f"{n} ÷ {k} leaves remainder {n % k}."
        )
        wrong = [f"{k} is not a multiple of {n}", f"{n} is a multiple of {k + 1}"]
        return (
            f"{n} is a multiple of {k}",
            truth,
            reason,
            f"{n} is not a multiple of {k}",
            wrong,
        )
    if kind == 2:
        n = rng.choice([rng.randint(4, 15) ** 2, rng.randint(17, 220)])
        root = int(n**0.5)
        truth = root * root == n
        reason = (
            f"{root}² = {n}."
            if truth
            else f"{root}² = {root * root} and {root + 1}² = {(root + 1) ** 2}."
        )
        wrong = [f"{n} is a perfect cube", f"{n + 1} is not a perfect square"]
        return (
            f"{n} is a perfect square",
            truth,
            reason,
            f"{n} is not a perfect square",
            wrong,
        )
    if kind == 3:
        a, b = rng.randint(2, 12), rng.randint(2, 12)
        shown = a * b + rng.choice([0, 0, -1, 1, a])
        truth = shown == a * b
        return (
            f"{a} × {b} = {shown}",
            truth,
            f"{a} × {b} = {a * b}.",
            f"{a} × {b} ≠ {shown}",
            [f"{a} + {b} ≠ {shown}", f"{a} × {b} = {shown + 1}"],
        )
    if kind == 4:
        p, q = rng.randint(2, 9), rng.randint(10, 60)
        n = rng.randint(1, 3)
        truth = p**n > q if n > 1 else p > q
        value = p**n
        text = f"{p}{str(n).translate(_SUP) if n > 1 else ''}"
        return (
            f"{text} is greater than {q}",
            truth,
            (f"{text} = {value}, which is " if n > 1 else f"{text} is ")
            + f"{'greater' if truth else 'not greater'} than {q}.",
            f"{text} is not greater than {q}",
            [f"{text} is less than {q}", f"{text} is equal to {q}"],
        )
    n = rng.randint(10, 99)
    truth = n % 2 == 0
    return (
        f"{n} is an even number",
        truth,
        f"{n} ends in {n % 10}, so it is {'even' if truth else 'odd'}.",
        f"{n} is not an even number",
        [f"{n + 1} is not an even number", f"{n} is an even number greater than 10"],
    )


QUANTIFIED = [
    (
        "All the {n} pupils in the class passed the test.",
        "At least one of the {n} pupils did not pass the test.",
        [
            "All the {n} pupils failed the test.",
            "None of the {n} pupils passed the test.",
            "Some of the {n} pupils passed the test.",
        ],
    ),
    (
        "Every one of the {n} buses arrived on time.",
        "At least one of the {n} buses did not arrive on time.",
        [
            "None of the {n} buses arrived on time.",
            "Every one of the {n} buses arrived late.",
            "Some of the {n} buses arrived on time.",
        ],
    ),
    (
        "Some of the {n} mangoes are ripe.",
        "None of the {n} mangoes is ripe.",
        [
            "Some of the {n} mangoes are not ripe.",
            "All the {n} mangoes are ripe.",
            "At least one of the {n} mangoes is ripe.",
        ],
    ),
    (
        "None of the {n} players scored a goal.",
        "At least one of the {n} players scored a goal.",
        [
            "All the {n} players scored a goal.",
            "None of the {n} players missed a goal.",
            "Some of the {n} players did not score a goal.",
        ],
    ),
    (
        "All {n} lamps in the hall are working.",
        "At least one of the {n} lamps in the hall is not working.",
        [
            "None of the {n} lamps in the hall is working.",
            "All {n} lamps in the hall are broken.",
            "Some of the {n} lamps in the hall are working.",
        ],
    ),
    (
        "At least one of the {n} answers is wrong.",
        "None of the {n} answers is wrong.",
        [
            "All {n} answers are wrong.",
            "At least one of the {n} answers is right.",
            "Some of the {n} answers are wrong.",
        ],
    ),
]


def simple_statements(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))

    if kind == 0:
        text, truth, reason, _, _ = _fact(rng)
        if rng.random() < 0.3:
            if " is " in text:
                subject, rest = text.split(" is ", 1)
                question = f"Is {subject} {rest}?"
            else:
                question = f"Is it true that {text}?"
            return Problem(
                f"Is the sentence '{question}' a statement?",
                "No, it is a question",
                [
                    "A statement must be either true or false.",
                    "A question cannot be true or false, so it is not a statement.",
                ],
                distractors=[
                    "Yes, a true statement",
                    "Yes, a false statement",
                    "No, it is a question",
                ],
                title="Statement or not?",
            )
        answer = "Yes, a true statement" if truth else "Yes, a false statement"
        return Problem(
            f"Is the sentence '{text}.' a statement? If so, what is its truth value?",
            answer,
            [
                simple(
                    "A statement is a sentence that is either true or false. First "
                    "decide whether it is true or false."
                ),
                reason,
                f"It is either true or false, so it is a statement: {answer[5:]}.",
            ],
            distractors=[
                "Yes, a true statement",
                "Yes, a false statement",
                "No, it is a question",
            ],
            title="Statement or not?",
        )

    if kind == 1:
        text, truth, reason, negation, wrong = _fact(rng)
        return Problem(
            f"p: {text}. Which is ~p?",
            f"{negation}",
            [
                simple("~p is read 'not p'. It must be true exactly when p is false."),
                "~p says the opposite of p.",
                f"~p: {negation}.",
            ],
            distractors=[text, *wrong],
            title="Negation",
        )

    if kind == 2:
        text, truth, reason, _, _ = _fact(rng)
        return Problem(
            f"p: {text}. What is the truth value of ~p?",
            _tf(not truth),
            [
                simple(
                    "~p (not p) always has the opposite truth value to p. So first "
                    "decide whether p is true."
                ),
                reason,
                f"So p is {_tf(truth).lower()}, and ~p is {_tf(not truth).lower()}.",
            ],
            distractors=TF,
            title="Truth value of a negation",
        )

    statement, negation, wrong = rng.choice(QUANTIFIED)
    n = rng.randint(12, 60)
    return Problem(
        f"What is the negation of '{statement.format(n=n)}'?",
        negation.format(n=n),
        [
            simple(
                "The negation must be true exactly when the original is false. 'All are' is false as soon as one is not, so its negation is 'at least one is not'. It is not 'none are'."
            ),
            "'All' is denied by 'at least one ... not'; 'some' is denied by 'none'.",
            f"Negation: {negation.format(n=n)}",
        ],
        distractors=[item.format(n=n) for item in wrong],
        title="Negating 'all', 'some' and 'none'",
    )


CONNECTIVES = {
    "∧": ("and", lambda p, q: p and q, "true only when both parts are true"),
    "∨": ("or", lambda p, q: p or q, "false only when both parts are false"),
    "⇒": (
        "if ... then",
        lambda p, q: (not p) or q,
        "false only when p is true and q is false",
    ),
    "⇔": (
        "if and only if",
        lambda p, q: p == q,
        "true when p and q have the same truth value",
    ),
}

CONDITIONALS = [
    ("x = {n}", "x² = {sq}", "x ≠ {n}", "x² ≠ {sq}"),
    (
        "n ends in {d}",
        "n is divisible by 5",
        "n does not end in {d}",
        "n is not divisible by 5",
    ),
    (
        "shape S has {k} equal sides and {k} equal angles",
        "S is a regular {name}",
        "S does not have {k} equal sides and {k} equal angles",
        "S is not a regular {name}",
    ),
    (
        "n is a multiple of {m}",
        "n is a multiple of {f}",
        "n is not a multiple of {m}",
        "n is not a multiple of {f}",
    ),
    (
        "triangle T has a {a}° angle",
        "T is an obtuse triangle",
        "T does not have a {a}° angle",
        "T is not an obtuse triangle",
    ),
]
POLYGONS = {
    3: "triangle",
    4: "quadrilateral",
    5: "pentagon",
    6: "hexagon",
    8: "octagon",
    10: "decagon",
}


def _conditional(rng: random.Random) -> tuple[str, str, str, str]:
    template = rng.choice(CONDITIONALS)
    k = rng.choice(list(POLYGONS))
    f = rng.choice([2, 3, 4, 5])
    values = {
        "n": rng.randint(2, 15),
        "d": rng.choice([0, 5]),
        "k": k,
        "name": POLYGONS[k],
        "f": f,
        "m": f * rng.randint(2, 6),
        "a": rng.randint(95, 175),
    }
    values["sq"] = values["n"] ** 2
    return tuple(part.format(**values) for part in template)


def compound_statements(rng: random.Random, level: float) -> Problem:
    kind = min(3, int(level * 4))

    if kind in (0, 1):
        p_text, p, p_reason, _, _ = _fact(rng)
        q_text, q, q_reason, _, _ = _fact(rng)
        while q_text == p_text:
            q_text, q, q_reason, _, _ = _fact(rng)
        pool = ["∧", "∨"] if kind == 0 else ["⇒", "⇔"]
        symbol = rng.choice(pool)
        word, rule, note = CONNECTIVES[symbol]
        value = rule(p, q)
        return Problem(
            f"p: {p_text}. q: {q_text}. What is the truth value of p {symbol} q?",
            _tf(value),
            [
                f"p is {_tf(p).lower()}: {p_reason}",
                f"q is {_tf(q).lower()}: {q_reason}",
                simple(f"Now use the rule for '{word}'."),
                f"p {symbol} q ({word}) is {note}, so it is {_tf(value).lower()}.",
            ],
            distractors=TF,
            title="Truth value of a compound statement",
        )

    if kind == 2:
        p_text, p, p_reason, _, _ = _fact(rng)
        q_text, q, q_reason, _, _ = _fact(rng)
        while q_text == p_text:
            q_text, q, q_reason, _, _ = _fact(rng)
        forms = [
            (
                "~p ∧ q",
                (not p) and q,
                f"~p is {_tf(not p).lower()} and q is {_tf(q).lower()}",
            ),
            (
                "p ∨ ~q",
                p or (not q),
                f"p is {_tf(p).lower()} and ~q is {_tf(not q).lower()}",
            ),
            ("~p ⇒ q", p or q, f"~p is {_tf(not p).lower()} and q is {_tf(q).lower()}"),
            ("~(p ∧ q)", not (p and q), f"p ∧ q is {_tf(p and q).lower()}"),
            ("~(p ∨ q)", not (p or q), f"p ∨ q is {_tf(p or q).lower()}"),
        ]
        form, value, how = rng.choice(forms)
        return Problem(
            f"p: {p_text}. q: {q_text}. What is the truth value of {form}?",
            _tf(value),
            [
                f"p is {_tf(p).lower()}: {p_reason}",
                f"q is {_tf(q).lower()}: {q_reason}",
                simple(
                    "~ flips true to false and false to true. Work out the part with ~ or the bracket first, then combine."
                ),
                f"{how}, so {form} is {_tf(value).lower()}.",
            ],
            distractors=TF,
            title="Negation inside a compound statement",
        )

    p, q, not_p, not_q = _conditional(rng)
    original = f"If {p}, then {q}."
    options = {
        "converse": f"If {q}, then {p}.",
        "contrapositive": f"If {not_q}, then {not_p}.",
        "inverse": f"If {not_p}, then {not_q}.",
    }
    ask = rng.choice(["converse", "contrapositive"])
    return Problem(
        f"What is the {ask} of '{original}'?",
        options[ask],
        [
            simple(
                f"Here p is '{p}' and q is '{q}'. The converse swaps p and q. The contrapositive swaps them and puts 'not' on both."
            ),
            "Converse of p ⇒ q: q ⇒ p. Contrapositive: ~q ⇒ ~p.",
            f"The {ask} is '{options[ask]}'",
        ],
        distractors=[*[text for key, text in options.items() if key != ask], original],
        title="Converse and contrapositive",
    )


GENERATORS = {
    "sss1_set_notation": _wrap(set_notation, "Sets"),
    "sss1_set_operations": _wrap(set_operations, "Set operations"),
    "sss1_venn_two_sets": _wrap(venn_two_sets, "Two-set Venn diagrams"),
    "sss1_venn_three_sets": _wrap(venn_three_sets, "Three-set Venn diagrams"),
    "sss1_simple_statements": _wrap(simple_statements, "Statements"),
    "sss1_compound_statements": _wrap(compound_statements, "Compound statements"),
}
