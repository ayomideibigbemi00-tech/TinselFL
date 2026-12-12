"""Tinsel's own checks on model drafts. The model drafts; this code decides
what is kept.

Every draft gets a ``Verdict``: whether it is kept, why not, and a pass or
fail for each check. The per-check results are the quality labels saved in
the training-data log.

Maths rules, because a wrong answer must never reach a learner:

* a numeric answer needs a ``check`` expression, which is evaluated exactly
  in code and must equal the answer;
* a true/false question needs a ``check`` of the form ``A == B``;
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
MIN_OPTIONS, MAX_OPTIONS = 3, 5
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
    return value.strip() if isinstance(value, str) else ""


def _difficulty(value: object) -> float | None:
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
    r"(?![\d/,]|\.\d)"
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


def _answer_line(body: str) -> str:
    """The last line that starts with 'Answer', or '' if there is none."""

    lines = [line.strip() for line in body.splitlines()]
    answers = [line for line in lines if line.casefold().startswith("answer")]
    return answers[-1] if answers else ""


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

    if not title or not body or not answer or difficulty is None:
        verdict.fail(
            "schema",
            "a worked example needs a title, body, answer and a difficulty 0 to 1",
        )
        return verdict

    verdict.passed("schema")

    if parse_number(answer) is not None:
        value = _evaluate(check) if check else None

        if value is None:
            verdict.fail("answer", "numeric answer has no valid check expression")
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
        _check_true_false(verdict, answer, check)
        answer = answer.capitalize()
    elif kind == "multiple_choice":
        stored_check = _check_choice(verdict, answer, options, check)
    else:
        stored_check = _check_short(verdict, answer, check)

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


def _check_numeric(verdict: Verdict, answer: str, check: str) -> str | None:
    """Verify a numeric answer against its check. Returns the check to store."""

    if not check:
        verdict.fail("answer", f"numeric answer {answer} has no check expression")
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


def _check_short(verdict: Verdict, answer: str, check: str) -> str | None:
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

    return _check_numeric(verdict, answer, check)


def _check_choice(
    verdict: Verdict, answer: str, options: list[str], check: str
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

    verdict.passed("options")
    return _check_numeric(verdict, answer, check)


def _check_true_false(verdict: Verdict, answer: str, check: str) -> None:
    if answer.casefold() not in ("true", "false"):
        verdict.fail("answer", "a true/false answer must be True or False")
        return

    sides = check.split("==")

    if len(sides) != 2:
        verdict.fail("answer", "a true/false question needs a check 'A == B'")
        return

    left, right = (_evaluate(side.strip()) for side in sides)

    if left is None or right is None:
        verdict.fail("answer", f"check {check!r} cannot be evaluated")
        return

    if (left == right) != (answer.casefold() == "true"):
        verdict.fail("answer", f"answer {answer} but {check} is {left == right}")
        return

    verdict.passed("answer")
