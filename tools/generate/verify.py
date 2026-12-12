"""Tinsel's own checks on model drafts. The model drafts; this code decides
what is kept.

Every draft gets a ``Verdict``: whether it is kept, why not, and a pass or
fail for each check. The per-check results are the quality labels saved in
the training-data log.

Maths rules, because a wrong answer must never reach a learner:

* a numeric answer needs a ``check`` expression, which is evaluated exactly
  in code and must equal the answer. The check must work the answer out from
  the question's own numbers (plus 1, 10, 100 or 1000): a check that just
  repeats the answer proves nothing, and models write those;
* a true/false question needs a ``check`` claim (``A == B``, ``A < B``, ...)
  whose truth matches the answer;
* a multiple-choice ``check`` is either the answer's value, or a claim that
  holds for the answer and fails for every other option;
* a short answer that is not a number is refused, since it cannot be checked
  (use multiple choice instead);
* fractions must be in lowest terms, since fractions are graded as text;
* a multiple-choice question must have exactly one option equal to the answer;
* every ``a op b = c`` sum written in a lesson or worked example must be true.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction

from tinsel_edu.curriculum_files import (
    CurriculumFileError,
    evaluate_expression,
    parse_number,
)
from tools.curriculum.qlib import prompt_key

QUESTION_TYPES = ("multiple_choice", "short_answer", "true_false")
MIN_OPTIONS, MAX_OPTIONS = 2, 5  # 2 for "Which is larger: a or b?"
# Longest sentence allowed, in words. Simplified text is for learners who
# struggle, so it is held to a tighter limit than Regular text.
SIMPLIFIED_SENTENCE_WORDS = 25
REGULAR_SENTENCE_WORDS = 35


@dataclass
class Verdict:
    kind: str
    draft: dict
    checks: dict[str, bool] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    stored: dict | None = None

    @property
    def kept(self) -> bool:
        return self.stored is not None

    def fail(self, check: str, reason: str) -> None:
        self.checks[check] = False
        self.reasons.append(reason)

    def passed(self, check: str) -> None:
        self.checks.setdefault(check, True)

    def as_log(self) -> dict:
        return {
            "kind": self.kind,
            "kept": self.kept,
            "checks": self.checks,
            "reasons": self.reasons,
            "draft": self.draft,
        }


def _text(value: object) -> str:
    """Text from a draft field. Models sometimes send numbers as JSON
    numbers, so those are accepted too."""

    if isinstance(value, bool):
        return ""

    if isinstance(value, int | float):
        return str(value)

    return value.strip() if isinstance(value, str) else ""


def _difficulty(value: object) -> float | None:
    if isinstance(value, str):
        try:
            value = float(value)
        except ValueError:
            return None

    if isinstance(value, bool) or not isinstance(value, int | float):
        return None

    return float(value) if 0.0 <= value <= 1.0 else None


def _numbers_equal(left: str, right: str) -> bool:
    a, b = parse_number(left), parse_number(right)
    return a is not None and b is not None and a == b


def _evaluate(expression: str) -> Fraction | None:
    try:
        return evaluate_expression(expression)
    except CurriculumFileError:
        return None


_NUMBERS = re.compile(r"\d+(?:\.\d+)?")
# Constants a check may use that the question need not mention, such as the
# 100 in "0.25 as a percentage".
_FREE_CONSTANTS = {"1", "10", "100", "1000"}


def _foreign_numbers(check: str, prompt: str) -> list[str]:
    """Numbers in ``check`` that the prompt does not contain. A decimal in
    the prompt also gives its digits, so 0.25 allows the 25 in 25/100."""

    given = set(_FREE_CONSTANTS)

    for number in _NUMBERS.findall(prompt.replace(",", "")):
        given.add(number)

        if "." in number:
            whole, decimals = number.split(".")
            given.add(decimals)
            given.add(str(int(whole + decimals)))
            given.add("1" + "0" * len(decimals))

    return [n for n in _NUMBERS.findall(check) if n not in given]


_COMPARISON = re.compile(r"(<=|>=|==|!=|<|>)")
_COMPARE = {
    "<": lambda a, b: a < b,
    ">": lambda a, b: a > b,
    "<=": lambda a, b: a <= b,
    ">=": lambda a, b: a >= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


def claim_parts(check: str) -> tuple[str, str, str] | None:
    """Split a claim such as ``3/4 > 2/3`` into its two sides and operator.
    Returns None when ``check`` holds no comparison or more than one."""

    parts = _COMPARISON.split(check)

    if len(parts) != 3:
        return None

    return parts[0].strip(), parts[1], parts[2].strip()


def claim_holds(left: str, operator_: str, right: str) -> bool | None:
    """Whether the claim is true, or None if a side cannot be evaluated."""

    a, b = _evaluate(left), _evaluate(right)

    if a is None or b is None:
        return None

    return _COMPARE[operator_](a, b)


def _lowest_terms_problem(answer: str) -> str | None:
    match = re.fullmatch(r"-?(\d+)/(\d+)", answer.strip())

    if match and math.gcd(int(match.group(1)), int(match.group(2))) != 1:
        return f"fraction answer {answer!r} is not in lowest terms"

    return None


# ---------------------------------------------------------------------------
# Sums written in text

_NUMBER = r"\d+(?:\.\d+)?"
_CLAIM = re.compile(
    rf"(?<![\d.,/])({_NUMBER})\s*([+\-−×*÷/])\s*({_NUMBER})\s*=\s*({_NUMBER})"
    r"(?![\d/,]|\.\d|\s*[*×÷/+\-−^(]|\s*(?:r\b|rem))"
)
_OPERATORS = "+-−×*÷/^)("


def false_sums(text: str) -> list[str]:
    """Return every simple ``a op b = c`` sum in ``text`` that is wrong.

    Sums that continue a longer expression (``2 + 3 × 4 = 14``) are skipped
    rather than misread, so a skipped sum is never reported as wrong.
    """

    wrong = []

    for match in _CLAIM.finditer(text):
        before = text[: match.start()].rstrip()

        if before and before[-1] in _OPERATORS:
            continue

        left, op, right, result = match.groups()
        a, b, c = Fraction(left), Fraction(right), Fraction(result)

        if op == "+":
            value = a + b
        elif op in "-−":
            value = a - b
        elif op in "×*":
            value = a * b
        elif b == 0:
            wrong.append(match.group(0))
            continue
        else:
            value = a / b

        if value != c:
            wrong.append(match.group(0))

    return wrong


def long_sentences(text: str, limit: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+|\n", text)
    return [s.strip() for s in sentences if len(s.split()) > limit]


def _check_prose(verdict: Verdict, body: str, regular: str) -> None:
    wrong = false_sums(body) + false_sums(regular)

    if wrong:
        verdict.fail("sums", f"wrong sums in the text: {wrong}")
    else:
        verdict.passed("sums")

    too_long = long_sentences(body, SIMPLIFIED_SENTENCE_WORDS) + long_sentences(
        regular, REGULAR_SENTENCE_WORDS
    )

    if too_long:
        verdict.fail("reading_level", f"sentences too long: {too_long[:2]}")
    else:
        verdict.passed("reading_level")


# ---------------------------------------------------------------------------
# Lessons and worked examples


def _example_question(body: str) -> str:
    """The question a worked example opens with: its first line, plus any
    option lines under it, up to a blank line, a 'Step' or a working line."""

    lines = body.strip().splitlines()
    question = lines[:1]

    for line in lines[1:]:
        text = line.strip()

        if not text or text.casefold().startswith("step") or "=" in text:
            break

        question.append(text)

    return "\n".join(question)


def _check_example_claim(
    verdict: Verdict,
    answer: str,
    claim: tuple[str, str, str],
    check: str,
    question: str,
) -> None:
    """A worked example whose check is a claim (``1/3 > 1/5``): the claim
    must use the question's numbers, and its truth must match a True/False
    answer, or it must hold and start with a numeric answer."""

    foreign = _foreign_numbers(check, question)
    holds = claim_holds(*claim)

    if foreign:
        verdict.fail("answer", f"check {check!r} uses {foreign}, not in the question")
    elif holds is None:
        verdict.fail("answer", f"check {check!r} cannot be evaluated")
    elif answer.casefold() in ("true", "false"):
        if holds != (answer.casefold() == "true"):
            verdict.fail("answer", f"answer {answer} but {check} is {holds}")
        else:
            verdict.passed("answer")
    elif not _numbers_equal(claim[0], answer):
        verdict.fail("answer", f"claim {check!r} must start with the answer")
    elif not holds:
        verdict.fail("answer", f"claim {check!r} is not true")
    else:
        verdict.passed("answer")


def _answer_line(body: str) -> str:
    """The text after the last 'Answer:' in the body, or '' if there is none."""

    position = body.casefold().rfind("answer:")
    return body[position + len("answer:") :].strip() if position != -1 else ""


def verify_lesson(draft: dict) -> Verdict:
    verdict = Verdict("lesson", draft)
    title, body, regular = (
        _text(draft.get("title")),
        _text(draft.get("body")),
        _text(draft.get("regular")),
    )

    if not title or not body:
        verdict.fail("schema", "a lesson needs a title and a body")
        return verdict

    verdict.passed("schema")
    _check_prose(verdict, body, regular)

    if not verdict.reasons:
        verdict.stored = {"title": title, "body": body + "\n"}

        if regular:
            verdict.stored["regular"] = regular + "\n"

    return verdict


def verify_example(draft: dict) -> Verdict:
    verdict = Verdict("example", draft)
    title, body, regular = (
        _text(draft.get("title")),
        _text(draft.get("body")),
        _text(draft.get("regular")),
    )
    answer, check = _text(draft.get("answer")), _text(draft.get("check"))
    difficulty = _difficulty(draft.get("difficulty"))
    # A missing answer field is read from the body's own "Answer:" line.
    answer = answer or _answer_line(body).rstrip(".")

    if not title or not body or not answer or difficulty is None:
        verdict.fail(
            "schema",
            "a worked example needs a title, body, answer and a difficulty 0 to 1",
        )
        return verdict

    if re.match(r"(?i)\s*(step\b|\d+[.)])", body):
        verdict.fail("schema", "a worked example must open with its question")
        return verdict

    verdict.passed("schema")
    claim = claim_parts(check)

    if claim is not None:
        _check_example_claim(verdict, answer, claim, check, _example_question(body))
    elif parse_number(answer) is not None:
        value = _evaluate(check) if check else None

        foreign = _foreign_numbers(check, _example_question(body))

        if value is None:
            verdict.fail("answer", "numeric answer has no valid check expression")
        elif foreign:
            verdict.fail(
                "answer",
                f"check {check!r} uses {foreign}, which are not in the "
                "example's question",
            )
        elif value != parse_number(answer):
            verdict.fail("answer", f"answer {answer} but {check} = {value}")
        else:
            verdict.passed("answer")
    else:
        verdict.fail("answer", f"answer {answer!r} is not a number, so it is unchecked")

    if answer.replace(" ", "") not in _answer_line(body).replace(" ", ""):
        verdict.fail("answer", "the body does not end with 'Answer: <answer>'")

    _check_prose(verdict, body, regular)

    if not verdict.reasons:
        verdict.stored = {"title": title, "body": body + "\n"}

        if regular:
            verdict.stored["regular"] = regular + "\n"

        verdict.stored["difficulty"] = round(difficulty, 2)
        verdict.stored["generated"] = True

    return verdict


# ---------------------------------------------------------------------------
# Questions


def question_key(prompt: str, options: list[str] | tuple[str, ...] = ()) -> str:
    """Same rule as tools.curriculum: same prompt (and same options) = same
    question."""

    return prompt_key(prompt) + "|" + ",".join(sorted(options))


def verify_question(draft: dict, seen: set[str]) -> Verdict:
    """Check one drafted question. ``seen`` holds the keys of questions the
    concept already has; a kept question's key is added to it."""

    verdict = Verdict("question", draft)
    prompt = _text(draft.get("prompt"))
    kind = draft.get("type")
    answer = draft.get("answer")
    answer = ("True" if answer else "False") if isinstance(answer, bool) else answer
    answer = _text(answer)
    check = _text(draft.get("check"))
    difficulty = _difficulty(draft.get("difficulty"))
    raw_options = draft.get("options") or []
    options = [_text(o) for o in raw_options] if isinstance(raw_options, list) else []

    if not prompt or kind not in QUESTION_TYPES or not answer or difficulty is None:
        verdict.fail(
            "schema",
            "a question needs a prompt, a type, an answer and a difficulty 0 to 1",
        )
        return verdict

    verdict.passed("schema")
    stored_check = None

    if kind == "true_false":
        _check_true_false(verdict, answer, check, prompt)
        answer = answer.capitalize()
    elif kind == "multiple_choice":
        stored_check = _check_choice(verdict, answer, options, check, prompt)
    else:
        stored_check = _check_short(verdict, answer, check, prompt)

    key = question_key(prompt, options if kind == "multiple_choice" else ())

    if key in seen:
        verdict.fail("duplicate", "the concept already has this question")
    else:
        verdict.passed("duplicate")

    if not verdict.reasons:
        seen.add(key)
        stored: dict = {"prompt": prompt, "type": kind}

        if kind == "multiple_choice":
            stored["options"] = options

        stored["answer"] = answer

        if stored_check:
            stored["check"] = stored_check

        stored["difficulty"] = round(difficulty, 2)
        stored["generated"] = True
        verdict.stored = stored

    return verdict


def _check_numeric(
    verdict: Verdict, answer: str, check: str, prompt: str
) -> str | None:
    """Verify a numeric answer against its check. Returns the check to store."""

    if not check:
        verdict.fail("answer", f"numeric answer {answer} has no check expression")
        return None

    foreign = _foreign_numbers(check, prompt)

    if foreign:
        verdict.fail(
            "answer",
            f"check {check!r} uses {foreign}, which are not in the question; "
            "work the answer out from the question's numbers",
        )
        return None

    value = _evaluate(check)

    if value is None:
        verdict.fail("answer", f"check {check!r} cannot be evaluated")
        return None

    if value != parse_number(answer):
        verdict.fail("answer", f"answer {answer} but {check} = {value}")
        return None

    verdict.passed("answer")
    return check


def _check_short(verdict: Verdict, answer: str, check: str, prompt: str) -> str | None:
    if parse_number(answer) is None:
        verdict.fail(
            "answer",
            f"short answer {answer!r} is not a number and cannot be checked; "
            "use multiple choice",
        )
        return None

    # Typed fractions are graded as text, so only lowest terms is accepted.
    problem = _lowest_terms_problem(answer)

    if problem:
        verdict.fail("answer", problem)
        return None

    return _check_numeric(verdict, answer, check, prompt)


def _check_choice(
    verdict: Verdict, answer: str, options: list[str], check: str, prompt: str
) -> str | None:
    if not MIN_OPTIONS <= len(options) <= MAX_OPTIONS or not all(options):
        verdict.fail("options", f"needs {MIN_OPTIONS} to {MAX_OPTIONS} options")
        return None

    if len({o.casefold() for o in options}) != len(options):
        verdict.fail("options", "two options are the same")
        return None

    if options.count(answer) != 1:
        verdict.fail("options", "the answer is not exactly one of the options")
        return None

    if parse_number(answer) is None:
        # A worded answer cannot be computed, so maths refuses it.
        verdict.fail(
            "answer", f"answer {answer!r} is not a number and cannot be checked"
        )
        return None

    equal = [o for o in options if o != answer and _numbers_equal(o, answer)]

    if equal:
        verdict.fail("options", f"options {equal} have the same value as the answer")
        return None

    given = prompt + " " + " ".join(options)
    claim = claim_parts(check)

    if claim is None:
        verdict.passed("options")
        return _check_numeric(verdict, answer, check, given)

    # A claim about the answer, e.g. "Which is larger?" with check
    # "3/4 > 2/3": it must hold for the answer and fail for every other option.
    left, operator_, right = claim
    foreign = _foreign_numbers(check, given)

    if foreign:
        verdict.fail("answer", f"check {check!r} uses {foreign}, not in the question")
    elif not _numbers_equal(left, answer):
        verdict.fail("answer", f"claim {check!r} must start with the answer")
    elif claim_holds(answer, operator_, right) is not True:
        verdict.fail("answer", f"claim {check!r} is not true for the answer")
    elif any(
        claim_holds(option, operator_, right) is not False
        for option in options
        if option != answer
    ):
        verdict.fail("options", f"claim {check!r} also holds for another option")
    else:
        verdict.passed("options")
        verdict.passed("answer")

    return None


def _check_true_false(verdict: Verdict, answer: str, check: str, prompt: str) -> None:
    if answer.casefold() not in ("true", "false"):
        verdict.fail("answer", "a true/false answer must be True or False")
        return

    claim = claim_parts(check)

    if claim is None:
        verdict.fail("answer", "a true/false question needs a claim such as 'A < B'")
        return

    foreign = _foreign_numbers(check, prompt)

    if foreign:
        verdict.fail("answer", f"check {check!r} uses {foreign}, not in the question")
        return

    holds = claim_holds(*claim)

    if holds is None:
        verdict.fail("answer", f"check {check!r} cannot be evaluated")
        return

    if holds != (answer.casefold() == "true"):
        verdict.fail("answer", f"answer {answer} but {check} is {holds}")
        return

    verdict.passed("answer")
