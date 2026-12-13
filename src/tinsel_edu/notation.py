"""Powers written one way: superscripts.

Tinsel's content writes powers as superscripts (2³ × 3², 10⁻⁴). Some older
items and the template helpers wrote them with a caret (2^3 × 3^2), so one
screen could show both. ``powers_as_superscripts`` turns a simple caret power
(a whole-number exponent, optionally negative, or n) into superscripts; a power
like 2^(n - 1) stays as it is, since it has no clean superscript form.

Learners type answers on phones, where a caret is easier than a superscript,
so grading treats the two as the same (``powers_as_carets``).
"""

import re

_PLAIN = "0123456789-n"
_SUPERSCRIPT = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻ⁿ"
_TO_SUPERSCRIPT = str.maketrans(_PLAIN, _SUPERSCRIPT)
_FROM_SUPERSCRIPT = dict(zip(_SUPERSCRIPT, _PLAIN, strict=True))

# A caret after something (not a space), then an optional minus and digits
# (or a lone n), not running on into decimals, letters or a bracket. A full
# stop after it ends the sentence ("= 10^8.").
_CARET_POWER = re.compile(r"(?<=\S)\^(-?\d+|n)(?![\w(]|\.\d)")
_SUPERSCRIPT_RUN = re.compile("⁻?[⁰¹²³⁴⁵⁶⁷⁸⁹]+|ⁿ")


def powers_as_superscripts(text: str) -> str:
    """Write simple caret powers as superscripts: "2^3 × 3^2" -> "2³ × 3²"."""

    return _CARET_POWER.sub(lambda match: match[1].translate(_TO_SUPERSCRIPT), text)


def powers_as_carets(text: str) -> str:
    """Write superscript powers with a caret: "2³ × 3²" -> "2^3 × 3^2"."""

    return _SUPERSCRIPT_RUN.sub(
        lambda match: "^" + "".join(_FROM_SUPERSCRIPT[char] for char in match[0]),
        text,
    )
