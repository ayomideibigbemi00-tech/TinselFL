"""A small, safe expression language for question templates.

Templates are data, and some will be written by a model, so their formulas are
never run as Python. They are parsed with ``ast`` and only the parts listed
here are evaluated:

* numbers (read exactly: ``0.1`` is the fraction 1/10), text in quotes,
  ``True``/``False`` and tuples or lists of these;
* ``+ - * / // % **`` (``/`` between exact numbers gives an exact fraction),
  comparisons, ``and``/``or``/``not``, ``x if condition else y`` and indexing
  such as ``pair[0]``;
* the functions in ``FUNCTIONS`` (and, while values are being chosen, the
  random ones in ``RANDOM_FUNCTIONS``).

Exact numbers are Python ``int`` and ``Fraction``. Trigonometry, logarithms and
square roots of non-squares give ``float``, which must be rounded (``round_dp``,
``round_sf`` or a ``dp``/``sf`` format) before it is shown.
"""

from __future__ import annotations

import ast
import math
import operator
import random
from collections.abc import Callable, Mapping
from fractions import Fraction
from functools import lru_cache
from typing import Any

from ..notation import powers_as_superscripts

# Numbers larger than this (in size) are refused, so a template cannot make the
# server do enormous arithmetic.
MAX_MAGNITUDE = 10**30
MAX_EXPONENT = 64
MAX_EXPRESSION_LENGTH = 500
MAX_SEQUENCE = 200


class TemplateExpressionError(ValueError):
    """A template formula is malformed or uses something not allowed."""


class EvaluationFailed(ArithmeticError):
    """A formula could not be worked out for these values (for example a
    division by zero). The values are thrown away and chosen again."""


Number = int | Fraction | float


def is_number(value: Any) -> bool:
    return isinstance(value, int | Fraction | float) and not isinstance(value, bool)


def exact(value: Any) -> int | Fraction:
    """Return an exact number, turning whole fractions into ints."""

    if isinstance(value, bool) or not isinstance(value, int | Fraction):
        raise EvaluationFailed(f"{value!r} is not an exact number")

    if isinstance(value, Fraction) and value.denominator == 1:
        return int(value.numerator)

    return value


def _tidy(value: Any) -> Any:
    """Keep results small and tidy: whole fractions become ints, and huge or
    non-finite numbers are refused."""

    if isinstance(value, bool):
        return value

    if isinstance(value, Fraction):
        if abs(value.numerator) > MAX_MAGNITUDE or value.denominator > MAX_MAGNITUDE:
            raise EvaluationFailed("number too large")

        return int(value.numerator) if value.denominator == 1 else value

    if isinstance(value, int):
        if abs(value) > MAX_MAGNITUDE:
            raise EvaluationFailed("number too large")

        return value

    if isinstance(value, float) and (
        not math.isfinite(value) or abs(value) > MAX_MAGNITUDE
    ):
        raise EvaluationFailed("number too large or not finite")

    return value


def _number(value: Any, name: str) -> Number:
    if not is_number(value):
        raise EvaluationFailed(f"{name} needs a number, not {value!r}")

    return value


def _whole(value: Any, name: str) -> int:
    value = _number(value, name)

    if isinstance(value, float):
        if not value.is_integer():
            raise EvaluationFailed(f"{name} needs a whole number, not {value!r}")
        return int(value)

    value = exact(value)

    if not isinstance(value, int):
        raise EvaluationFailed(f"{name} needs a whole number, not {value}")

    return value


def _as_fraction(value: Number) -> Fraction:
    """An exact fraction for a number. A float is read through its shortest
    decimal form, so 2.675 is 2675/1000, not the binary value just below it."""

    if isinstance(value, float):
        return Fraction(repr(value))

    return Fraction(value)


def _round_half_up(value: Fraction, places: int) -> int | Fraction:
    """Round to ``places`` decimal places (negative: tens, hundreds...), half
    away from zero."""

    scaled = value * Fraction(10) ** places
    sign = -1 if scaled < 0 else 1
    whole = (abs(scaled) * 2 + 1) // 2
    return exact(sign * whole / Fraction(10) ** places)


def round_dp(value: Any, places: Any = 0) -> int | Fraction:
    """Round half up (away from zero) to ``places`` decimal places, exactly."""

    number = _number(value, "round_dp")
    places = _whole(places, "round_dp places")

    if not 0 <= places <= 12:
        raise EvaluationFailed("round_dp places must be 0 to 12")

    return _round_half_up(_as_fraction(number), places)


def round_sf(value: Any, figures: Any) -> int | Fraction:
    """Round half up to ``figures`` significant figures, exactly."""

    number = _number(value, "round_sf")
    figures = _whole(figures, "round_sf figures")

    if not 1 <= figures <= 12:
        raise EvaluationFailed("round_sf figures must be 1 to 12")

    if number == 0:
        return 0

    fraction = _as_fraction(number)
    places = figures - 1 - decimal_exponent(fraction)

    if places > 40:
        raise EvaluationFailed("round_sf value too small")

    return _round_half_up(fraction, places)


def decimal_exponent(value: Fraction) -> int:
    """The power of ten of the first significant digit (123 -> 2, 0.05 -> -2).
    ``value`` must not be zero."""

    value = abs(Fraction(value))
    exponent = len(str(value.numerator)) - len(str(value.denominator))

    while value >= Fraction(10) ** (exponent + 1):
        exponent += 1
    while value < Fraction(10) ** exponent:
        exponent -= 1

    return exponent


def _frac(numerator: Any, denominator: Any = 1) -> int | Fraction:
    top = exact(_number(numerator, "frac"))
    bottom = exact(_number(denominator, "frac"))

    if bottom == 0:
        raise EvaluationFailed("frac with a zero bottom number")

    return exact(Fraction(top) / Fraction(bottom))


def _gcd(*values: Any) -> int:
    if not values:
        raise EvaluationFailed("gcd needs numbers")
    return math.gcd(*(_whole(value, "gcd") for value in values))


def _lcm(*values: Any) -> int:
    if not values:
        raise EvaluationFailed("lcm needs numbers")
    return math.lcm(*(_whole(value, "lcm") for value in values))


def _sqrt(value: Any) -> Number:
    """Exact when the value is a perfect square (of a whole number or a
    fraction), otherwise a float."""

    number = _number(value, "sqrt")

    if number < 0:
        raise EvaluationFailed("sqrt of a negative number")

    if isinstance(number, int | Fraction):
        fraction = Fraction(number)
        top = math.isqrt(fraction.numerator)
        bottom = math.isqrt(fraction.denominator)

        if top * top == fraction.numerator and bottom * bottom == fraction.denominator:
            return exact(Fraction(top, bottom))

    return math.sqrt(float(number))


def _is_square(value: Any) -> bool:
    number = _number(value, "is_square")
    return isinstance(number, int | Fraction) and not isinstance(_sqrt(number), float)


def _is_prime(value: Any) -> bool:
    number = _whole(value, "is_prime")

    if number < 2:
        return False

    if number > 10**12:
        raise EvaluationFailed("is_prime number too large")

    return all(number % divisor for divisor in range(2, math.isqrt(number) + 1))


def _factorial(value: Any) -> int:
    number = _whole(value, "factorial")

    if not 0 <= number <= 30:
        raise EvaluationFailed("factorial needs 0 to 30")

    return math.factorial(number)


def _comb(n: Any, k: Any) -> int:
    n, k = _whole(n, "comb"), _whole(k, "comb")

    if not 0 <= k <= n <= 200:
        raise EvaluationFailed("comb needs 0 <= k <= n <= 200")

    return math.comb(n, k)


def _perm(n: Any, k: Any) -> int:
    n, k = _whole(n, "perm"), _whole(k, "perm")

    if not 0 <= k <= n <= 200:
        raise EvaluationFailed("perm needs 0 <= k <= n <= 200")

    return math.perm(n, k)


def _trig(function: Callable[[float], float]) -> Callable[[Any], float]:
    def apply(degrees: Any) -> float:
        return function(math.radians(float(_number(degrees, "trig"))))

    return apply


def _inverse_trig(function: Callable[[float], float]) -> Callable[[Any], float]:
    def apply(value: Any) -> float:
        try:
            return math.degrees(function(float(_number(value, "inverse trig"))))
        except ValueError as exc:
            raise EvaluationFailed(str(exc)) from exc

    return apply


def _log(value: Any, base: Any = 10) -> Number:
    number = float(_number(value, "log"))
    base_value = float(_number(base, "log base"))

    if number <= 0 or base_value <= 0 or base_value == 1:
        raise EvaluationFailed("log of a non-positive number or base")

    result = math.log(number, base_value)
    nearest = round(result)

    # Whole-number logs (log(1000) = 3) come back exact.
    if abs(result - nearest) < 1e-12 and base_value**nearest == number:
        return int(nearest)

    return result


def _floor(value: Any) -> int:
    return math.floor(_number(value, "floor"))


def _ceil(value: Any) -> int:
    return math.ceil(_number(value, "ceil"))


def _whole_part(value: Any) -> int:
    """The whole-number part, towards zero (whole(7/2) = 3)."""

    return math.trunc(_number(value, "whole"))


def _numerator(value: Any) -> int:
    return Fraction(exact(_number(value, "num"))).numerator


def _denominator(value: Any) -> int:
    return Fraction(exact(_number(value, "den"))).denominator


def _sequence(values: tuple, name: str) -> tuple:
    if len(values) == 1 and isinstance(values[0], tuple):
        values = values[0]

    if not values:
        raise EvaluationFailed(f"{name} needs at least one value")

    return values


def _sum(*values: Any) -> Number:
    items = _sequence(values, "sum")
    total: Any = 0

    for item in items:
        total = total + _number(item, "sum")

    return total


def _min(*values: Any) -> Any:
    return min(_sequence(values, "min"))


def _max(*values: Any) -> Any:
    return max(_sequence(values, "max"))


def _sorted(*values: Any) -> tuple:
    return tuple(sorted(_sequence(values, "sorted")))


def _len(value: Any) -> int:
    if not isinstance(value, tuple | str):
        raise EvaluationFailed("len needs a list or text")
    return len(value)


def _abs(value: Any) -> Number:
    return abs(_number(value, "abs"))


def _digits(value: Any) -> tuple:
    """The digits of a whole number, left to right: digits(305) = (3, 0, 5)."""

    return tuple(int(digit) for digit in str(abs(_whole(value, "digits"))))


def _to_base(value: Any, base: Any) -> str:
    """Write a whole number in base 2 to 10, as text: to_base(6, 2) = "110"."""

    number = _whole(value, "to_base")
    base = _whole(base, "to_base base")

    if not 2 <= base <= 10:
        raise EvaluationFailed("to_base needs a base from 2 to 10")

    if number == 0:
        return "0"

    sign = "-" if number < 0 else ""
    number = abs(number)
    digits = []

    while number:
        number, digit = divmod(number, base)
        digits.append(str(digit))

    return sign + "".join(reversed(digits))


def _from_base(text: Any, base: Any) -> int:
    base = _whole(base, "from_base base")

    if not isinstance(text, str) or not 2 <= base <= 10:
        raise EvaluationFailed("from_base needs text and a base from 2 to 10")

    try:
        return int(text, base)
    except ValueError as exc:
        raise EvaluationFailed(str(exc)) from exc


def _text(value: Any, style: Any = "auto") -> str:
    """Write a value as text, in one of the formats (see ``formats``)."""

    from .formats import format_value

    if not isinstance(style, str):
        raise EvaluationFailed("text needs a format name")

    return format_value(value, style)


def _join(separator: Any, items: Any, style: Any = "auto") -> str:
    """Write a list as text: join(", ", (1, 2, 3)) = "1, 2, 3". ``style`` is a
    format name for the numbers (``"fraction"`` keeps 1/2 as 1/2)."""

    from .formats import format_value

    if not isinstance(separator, str) or not isinstance(style, str):
        raise EvaluationFailed("join needs text, a list and a format name")

    if not isinstance(items, tuple):
        raise EvaluationFailed("join needs a list, such as (1, 2, 3)")

    return separator.join(format_value(item, style) for item in items)


def _count(value: Any, items: Any) -> int:
    if not isinstance(items, tuple):
        raise EvaluationFailed("count needs a list")
    return sum(1 for item in items if item == value)


def _factors(value: Any) -> tuple:
    """Every factor of a whole number from 1 to 1,000,000, smallest first."""

    number = _whole(value, "factors")

    if not 1 <= number <= 10**6:
        raise EvaluationFailed("factors needs a number from 1 to 1,000,000")

    small = [d for d in range(1, math.isqrt(number) + 1) if number % d == 0]
    large = [number // d for d in reversed(small) if d * d != number]
    return tuple(small + large)


def _multiples(value: Any, count: Any) -> tuple:
    """The first ``count`` multiples: multiples(4, 3) = (4, 8, 12)."""

    number = _whole(value, "multiples")
    count = _whole(count, "multiples count")

    if not 1 <= count <= MAX_SEQUENCE:
        raise EvaluationFailed("multiples count must be 1 to 200")

    return tuple(number * k for k in range(1, count + 1))


def _prime_factors(value: Any) -> tuple:
    """Prime factors with repeats, smallest first: prime_factors(12) = (2, 2, 3)."""

    number = _whole(value, "prime_factors")

    if not 2 <= number <= 10**12:
        raise EvaluationFailed("prime_factors needs a number from 2 to 10^12")

    factors = []
    divisor = 2

    while divisor * divisor <= number:
        while number % divisor == 0:
            factors.append(divisor)
            number //= divisor
        divisor += 1

    if number > 1:
        factors.append(number)

    return tuple(factors)


def _power_form(value: Any) -> str:
    """Prime factors in index form: power_form(72) = "2³ × 3²"."""

    factors = _prime_factors(value)
    parts = []

    for prime in sorted(set(factors)):
        power = factors.count(prime)
        parts.append(
            str(prime) if power == 1 else powers_as_superscripts(f"{prime}^{power}")
        )

    return " × ".join(parts)


def _fraction_text(numerator: Any, denominator: Any) -> str:
    """A fraction written as given, not simplified: fr(6, 8) = "6/8"."""

    top = _whole(numerator, "fr")
    bottom = _whole(denominator, "fr")

    if bottom == 0:
        raise EvaluationFailed("fr with a zero bottom number")

    return f"{top}/{bottom}"


def _ordinal(value: Any) -> str:
    """1st, 2nd, 3rd, 4th, 11th, 21st..."""

    number = _whole(value, "ordinal")

    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")

    return f"{number}{suffix}"


def _bracket(value: Any) -> str:
    """A number ready to follow a sign: br(-3) = "(-3)", br(3) = "3"."""

    from .formats import format_value

    text = format_value(value, "auto")
    return f"({text})" if text.startswith("-") else text


def _division_chain(value: Any, base: Any) -> str:
    """The repeated division that changes a number to another base, on one
    line: "13 ÷ 2 = 6 remainder 1; 6 ÷ 2 = 3 remainder 0; ..." """

    number = _whole(value, "division_chain")
    base = _whole(base, "division_chain base")

    if number < 1 or not 2 <= base <= 10:
        raise EvaluationFailed("division_chain needs a positive number and base 2-10")

    steps = []

    while number:
        quotient, remainder = divmod(number, base)
        steps.append(f"{number} ÷ {base} = {quotient} remainder {remainder}")
        number = quotient

    return "; ".join(steps)


def _expand_base(text: Any, base: Any) -> str:
    """Each digit times its place value: expand_base("101", 2) =
    "1 × 4 + 0 × 2 + 1 × 1"."""

    base = _whole(base, "expand_base base")

    if not isinstance(text, str) or not text.isdigit() or not 2 <= base <= 10:
        raise EvaluationFailed("expand_base needs digits as text and a base 2-10")

    length = len(text)
    return " + ".join(
        f"{digit} × {base ** (length - 1 - index)}" for index, digit in enumerate(text)
    )


def _poly(*parts: Any) -> str:
    """An algebraic expression from (coefficient, letter) pairs, tidied:
    poly(3, "x", -1, "y", 5, "") = "3x - y + 5". Zero terms are left out;
    1 and -1 are not written in front of a letter."""

    if len(parts) % 2 or not parts:
        raise EvaluationFailed("poly needs coefficient, letter pairs")

    from .formats import format_value

    text = ""

    for index in range(0, len(parts), 2):
        coefficient, letter = parts[index], parts[index + 1]

        if not isinstance(letter, str):
            raise EvaluationFailed('poly letters must be text ("" for a number)')

        coefficient = _number(coefficient, "poly")

        if coefficient == 0:
            continue

        size = abs(coefficient)
        number = format_value(size, "auto")
        body = (letter if size == 1 else number + letter) if letter else number

        if not text:
            text = ("-" if coefficient < 0 else "") + body
        else:
            text += (" - " if coefficient < 0 else " + ") + body

    return text or "0"


def _mode(*values: Any) -> Any:
    """The value that appears most often. Fails (so other values are chosen)
    unless exactly one value is the most common."""

    items = _sequence(values, "mode")
    counts = {item: items.count(item) for item in items}
    top = max(counts.values())
    modes = [item for item, count in counts.items() if count == top]

    if len(modes) != 1 or top < 2:
        raise EvaluationFailed("no single mode")

    return modes[0]


def _median(*values: Any) -> Any:
    items = sorted(_number(item, "median") for item in _sequence(values, "median"))
    middle = len(items) // 2

    if len(items) % 2:
        return items[middle]

    return (Fraction(items[middle - 1]) + Fraction(items[middle])) / 2


def _mean(*values: Any) -> Any:
    items = _sequence(values, "mean")
    total: Any = 0

    for item in items:
        total = total + _number(item, "mean")

    if isinstance(total, float):
        return total / len(items)

    return Fraction(total) / len(items)


FUNCTIONS: dict[str, Callable[..., Any]] = {
    "frac": _frac,
    "gcd": _gcd,
    "lcm": _lcm,
    "abs": _abs,
    "min": _min,
    "max": _max,
    "sum": _sum,
    "len": _len,
    "sorted": _sorted,
    "floor": _floor,
    "ceil": _ceil,
    "whole": _whole_part,
    "num": _numerator,
    "den": _denominator,
    "round_dp": round_dp,
    "round_sf": round_sf,
    "sqrt": _sqrt,
    "is_square": _is_square,
    "is_prime": _is_prime,
    "factorial": _factorial,
    "comb": _comb,
    "perm": _perm,
    "sin": _trig(math.sin),
    "cos": _trig(math.cos),
    "tan": _trig(math.tan),
    "asin": _inverse_trig(math.asin),
    "acos": _inverse_trig(math.acos),
    "atan": _inverse_trig(math.atan),
    "log": _log,
    "digits": _digits,
    "to_base": _to_base,
    "from_base": _from_base,
    "text": _text,
    "join": _join,
    "count": _count,
    "factors": _factors,
    "multiples": _multiples,
    "prime_factors": _prime_factors,
    "power_form": _power_form,
    "fr": _fraction_text,
    "ordinal": _ordinal,
    "br": _bracket,
    "division_chain": _division_chain,
    "expand_base": _expand_base,
    "poly": _poly,
    "mode": _mode,
    "median": _median,
    "mean": _mean,
}

CONSTANTS: dict[str, Any] = {
    "pi": math.pi,
    # Exact, for questions that say "take pi as 22/7" or "3.14".
    "pi_22_7": Fraction(22, 7),
    "pi_3_14": Fraction(314, 100),
}


def _randint(rng: random.Random) -> Callable[..., int]:
    def randint(low: Any, high: Any, step: Any = 1) -> int:
        low, high = _whole(low, "randint"), _whole(high, "randint")
        step = _whole(step, "randint step")

        if step <= 0 or high < low:
            raise EvaluationFailed("randint needs low <= high and a positive step")

        if (high - low) // step > 10**15:
            raise EvaluationFailed("randint range too large")

        return low + step * rng.randint(0, (high - low) // step)

    return randint


def _choice(rng: random.Random) -> Callable[..., Any]:
    def choice(*values: Any) -> Any:
        return rng.choice(_sequence(values, "choice"))

    return choice


def _sample(rng: random.Random) -> Callable[..., tuple]:
    def sample(count: Any, *values: Any) -> tuple:
        items = _sequence(values, "sample")
        count = _whole(count, "sample count")

        if not 0 <= count <= len(items):
            raise EvaluationFailed("sample count is more than the values given")

        return tuple(rng.sample(items, count))

    return sample


def _randlist(rng: random.Random) -> Callable[..., tuple]:
    def randlist(count: Any, low: Any, high: Any) -> tuple:
        """``count`` whole numbers from low to high (repeats allowed)."""

        count = _whole(count, "randlist count")
        low, high = _whole(low, "randlist"), _whole(high, "randlist")

        if not 1 <= count <= MAX_SEQUENCE or high < low:
            raise EvaluationFailed("randlist needs 1-200 numbers and low <= high")

        return tuple(rng.randint(low, high) for _ in range(count))

    return randlist


def _shuffle(rng: random.Random) -> Callable[..., tuple]:
    def shuffle(*values: Any) -> tuple:
        items = list(_sequence(values, "shuffle"))
        rng.shuffle(items)
        return tuple(items)

    return shuffle


RANDOM_FUNCTIONS = ("randint", "choice", "sample", "randlist", "shuffle")


def random_functions(rng: random.Random) -> dict[str, Callable[..., Any]]:
    return {
        "randint": _randint(rng),
        "choice": _choice(rng),
        "sample": _sample(rng),
        "randlist": _randlist(rng),
        "shuffle": _shuffle(rng),
    }


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
}


class Expression:
    """A parsed template formula. Parse once, evaluate many times."""

    def __init__(self, source: str, *, allow_random: bool = False) -> None:
        if not isinstance(source, str) or not source.strip():
            raise TemplateExpressionError("A formula cannot be empty")

        if len(source) > MAX_EXPRESSION_LENGTH:
            raise TemplateExpressionError(
                f"Formula is longer than {MAX_EXPRESSION_LENGTH} characters"
            )

        self.source = source.strip()
        self.allow_random = allow_random

        try:
            tree = ast.parse(self.source, mode="eval")
        except SyntaxError as exc:
            raise TemplateExpressionError(
                f"Cannot read formula {self.source!r}: {exc.msg}"
            ) from exc

        self._tree = tree.body
        self.names: set[str] = set()
        self._check(self._tree)

    def _check(self, node: ast.AST) -> None:
        """Refuse anything outside the allowed language, before running it."""

        allowed_calls = set(FUNCTIONS)

        if self.allow_random:
            allowed_calls |= set(RANDOM_FUNCTIONS)

        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                if not isinstance(child.func, ast.Name):
                    raise TemplateExpressionError(
                        f"{self.source!r}: only named functions can be called"
                    )

                if child.func.id not in allowed_calls:
                    if child.func.id in RANDOM_FUNCTIONS:
                        raise TemplateExpressionError(
                            f"{self.source!r}: {child.func.id}() may only be "
                            "used in vars"
                        )
                    raise TemplateExpressionError(
                        f"{self.source!r}: unknown function {child.func.id}()"
                    )

                if child.keywords or any(
                    isinstance(argument, ast.Starred) for argument in child.args
                ):
                    raise TemplateExpressionError(
                        f"{self.source!r}: functions take plain values only"
                    )

            elif isinstance(child, ast.Name):
                if child.id.startswith("_"):
                    raise TemplateExpressionError(
                        f"{self.source!r}: names cannot start with _"
                    )

                if not isinstance(child.ctx, ast.Load):
                    raise TemplateExpressionError(
                        f"{self.source!r}: cannot assign in a formula"
                    )

            elif isinstance(child, ast.Constant):
                if not isinstance(child.value, int | float | str | bool):
                    raise TemplateExpressionError(
                        f"{self.source!r}: unsupported value {child.value!r}"
                    )

            elif not isinstance(
                child,
                (
                    ast.BinOp,
                    ast.UnaryOp,
                    ast.BoolOp,
                    ast.Compare,
                    ast.IfExp,
                    ast.Subscript,
                    ast.Tuple,
                    ast.List,
                    ast.Load,
                    ast.operator,
                    ast.unaryop,
                    ast.boolop,
                    ast.cmpop,
                ),
            ):
                raise TemplateExpressionError(
                    f"{self.source!r}: {type(child).__name__} is not allowed"
                )

            if isinstance(child, ast.BinOp) and not isinstance(
                child.op, (*_BINARY, ast.Div, ast.Pow)
            ):
                raise TemplateExpressionError(
                    f"{self.source!r}: operator {type(child.op).__name__} is "
                    "not allowed"
                )

            if isinstance(child, ast.cmpop) and type(child) not in _COMPARE:
                raise TemplateExpressionError(
                    f"{self.source!r}: use == and != to compare, not is"
                )

            if isinstance(child, ast.UnaryOp) and not isinstance(
                child.op, (ast.USub, ast.UAdd, ast.Not)
            ):
                raise TemplateExpressionError(
                    f"{self.source!r}: operator {type(child.op).__name__} is "
                    "not allowed"
                )

            if isinstance(child, ast.Subscript) and isinstance(child.slice, ast.Slice):
                raise TemplateExpressionError(
                    f"{self.source!r}: slices are not allowed"
                )

        called = {
            child.func.id
            for child in ast.walk(node)
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
        }
        self.names = {
            child.id
            for child in ast.walk(node)
            if isinstance(child, ast.Name) and child.id not in called
        } - set(CONSTANTS)

    def evaluate(
        self,
        values: Mapping[str, Any],
        rng: random.Random | None = None,
    ) -> Any:
        """Work the formula out with these named values.

        Raises ``EvaluationFailed`` when it cannot be worked out (division by
        zero, a number too large, a function used wrongly) and
        ``TemplateExpressionError`` for an unknown name.
        """

        functions = dict(FUNCTIONS)

        if self.allow_random:
            if rng is None:
                raise TemplateExpressionError("A random formula needs a generator")
            functions.update(random_functions(rng))

        try:
            return self._walk(self._tree, values, functions)
        except (ZeroDivisionError, OverflowError, ValueError, TypeError) as exc:
            if isinstance(exc, TemplateExpressionError):
                raise
            raise EvaluationFailed(f"{self.source!r}: {exc}") from exc
        except RecursionError as exc:
            raise TemplateExpressionError(
                f"{self.source!r} is too deeply nested"
            ) from exc

    def _walk(
        self,
        node: ast.AST,
        values: Mapping[str, Any],
        functions: Mapping[str, Callable[..., Any]],
    ) -> Any:
        walk = self._walk

        if isinstance(node, ast.Constant):
            value = node.value

            if isinstance(value, float):
                return _tidy(Fraction(_constant_text(self.source, node, value)))

            return value

        if isinstance(node, ast.Name):
            if node.id in values:
                return values[node.id]

            if node.id in CONSTANTS:
                return CONSTANTS[node.id]

            raise TemplateExpressionError(f"{self.source!r}: unknown name {node.id}")

        if isinstance(node, ast.Tuple | ast.List):
            if len(node.elts) > MAX_SEQUENCE:
                raise EvaluationFailed("list too long")
            return tuple(walk(item, values, functions) for item in node.elts)

        if isinstance(node, ast.UnaryOp):
            operand = walk(node.operand, values, functions)

            if isinstance(node.op, ast.Not):
                return not operand

            operand = _number(operand, "sign")
            return _tidy(-operand if isinstance(node.op, ast.USub) else +operand)

        if isinstance(node, ast.BinOp):
            left = walk(node.left, values, functions)
            right = walk(node.right, values, functions)
            return _tidy(_binary(node.op, left, right))

        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                result: Any = True
                for item in node.values:
                    result = walk(item, values, functions)
                    if not result:
                        return result
                return result

            result = False
            for item in node.values:
                result = walk(item, values, functions)
                if result:
                    return result
            return result

        if isinstance(node, ast.Compare):
            left = walk(node.left, values, functions)

            for comparison, item in zip(node.ops, node.comparators, strict=True):
                right = walk(item, values, functions)

                if not _COMPARE[type(comparison)](left, right):
                    return False

                left = right

            return True

        if isinstance(node, ast.IfExp):
            if walk(node.test, values, functions):
                return walk(node.body, values, functions)
            return walk(node.orelse, values, functions)

        if isinstance(node, ast.Subscript):
            container = walk(node.value, values, functions)
            index = _whole(walk(node.slice, values, functions), "index")

            if not isinstance(container, tuple | str):
                raise EvaluationFailed("only lists and text can be indexed")

            try:
                return container[index]
            except IndexError as exc:
                raise EvaluationFailed("index out of range") from exc

        if isinstance(node, ast.Call):
            function = functions[node.func.id]
            arguments = [walk(argument, values, functions) for argument in node.args]
            return _tidy(function(*arguments))

        raise TemplateExpressionError(
            f"{self.source!r}: {type(node).__name__} is not allowed"
        )


def _constant_text(source: str, node: ast.AST, value: float) -> str:
    """The number as written (so 0.1 is exactly 1/10)."""

    text = ast.get_source_segment(source, node)

    if text is None:
        return repr(value)

    return text.replace("_", "")


def _binary(op: ast.operator, left: Any, right: Any) -> Any:
    if isinstance(op, ast.Add) and isinstance(left, str) and isinstance(right, str):
        return left + right

    if isinstance(op, ast.Add) and isinstance(left, tuple) and isinstance(right, tuple):
        if len(left) + len(right) > MAX_SEQUENCE:
            raise EvaluationFailed("list too long")
        return left + right

    left = _number(left, "arithmetic")
    right = _number(right, "arithmetic")

    if isinstance(op, ast.Div):
        if right == 0:
            raise EvaluationFailed("division by zero")

        if isinstance(left, float) or isinstance(right, float):
            return left / right

        return Fraction(left) / Fraction(right)

    if isinstance(op, ast.Pow):
        if isinstance(right, Fraction) and right.denominator != 1:
            raise EvaluationFailed("powers must be whole numbers; use sqrt()")

        if isinstance(right, float):
            if not right.is_integer():
                raise EvaluationFailed("powers must be whole numbers; use sqrt()")
            right = int(right)

        exponent = int(right)

        if abs(exponent) > MAX_EXPONENT:
            raise EvaluationFailed("power too large")

        if isinstance(left, float):
            return left**exponent

        if left == 0 and exponent < 0:
            raise EvaluationFailed("division by zero")

        return Fraction(left) ** exponent

    if isinstance(op, ast.FloorDiv | ast.Mod) and right == 0:
        raise EvaluationFailed("division by zero")

    return _BINARY[type(op)](left, right)


@lru_cache(maxsize=4096)
def parse(source: str, allow_random: bool = False) -> Expression:
    """Parse a formula, caching the result (formulas are immutable)."""

    return Expression(source, allow_random=allow_random)
