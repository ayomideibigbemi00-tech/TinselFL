"""Question templates: one question pattern, endless fresh numbers.

A template is data (see ``docs/question-templates.md``). Its ``vars`` choose
numbers with a seeded random generator, ``where`` throws away unsuitable
choices, and the prompt, answer, options and working are written from the
chosen values. The answer is always worked out by code, never stored, so every
version is correct. The same template and seed always give the same question,
which is how the server knows the answer to a question it showed earlier
without storing it first.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from ..grader import answers_match, normalize_answer
from ..questions import Question
from .expressions import (
    CONSTANTS,
    FUNCTIONS,
    RANDOM_FUNCTIONS,
    EvaluationFailed,
    Expression,
    TemplateExpressionError,
    is_number,
    parse,
)
from .formats import FORMATS, format_value

TEMPLATE_FORMAT_VERSION = 1
QUESTION_TYPES = ("short_answer", "multiple_choice", "true_false")

# How many times values are chosen again before a seed is given up on. The
# check (``check_template``) refuses templates that need many tries.
MAX_ATTEMPTS = 200
MAX_SEED = 2**32 - 1
# Instance IDs are ``<template id>@<fingerprint>.<seed>`` and must fit the
# 128-character question ID limit.
MAX_TEMPLATE_ID_LENGTH = 96
INSTANCE_SEPARATOR = "@"

_ID = re.compile(r"^[a-z0-9][a-z0-9_]*$")
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_INSTANCE = re.compile(
    r"^(?P<template>[a-z0-9_]+)@(?P<fingerprint>[0-9a-f]{8})\.(?P<seed>\d{1,10})$"
)

_KEYS = {
    "id",
    "concept",
    "difficulty",
    "type",
    "prompt",
    "answer",
    "format",
    "options",
    "vars",
    "where",
    "working",
    "working_regular",
    "checks",
    "min_variety",
    "source",
    "notes",
    "format_version",
}


class TemplateError(ValueError):
    """A template is malformed, or gives a wrong or broken question."""


@dataclass(frozen=True)
class _Placeholder:
    expression: Expression
    style: str


@dataclass(frozen=True)
class _Text:
    """Text with ``{formula}`` / ``{formula:format}`` placeholders.
    ``{{`` and ``}}`` stand for literal braces."""

    source: str
    parts: tuple[str | _Placeholder, ...]

    def render(self, values: Mapping[str, Any]) -> str:
        pieces = []

        for part in self.parts:
            if isinstance(part, str):
                pieces.append(part)
            else:
                pieces.append(
                    format_value(part.expression.evaluate(values), part.style)
                )

        return "".join(pieces)

    @property
    def names(self) -> set[str]:
        return {
            name
            for part in self.parts
            if isinstance(part, _Placeholder)
            for name in part.expression.names
        }


def _parse_text(source: Any, where: str) -> _Text:
    if not isinstance(source, str) or not source.strip():
        raise TemplateError(f"{where} must be non-empty text")

    parts: list[str | _Placeholder] = []
    literal: list[str] = []
    index = 0

    while index < len(source):
        character = source[index]

        if source.startswith("{{", index) or source.startswith("}}", index):
            literal.append(character)
            index += 2
            continue

        if character == "}":
            raise TemplateError(f"{where}: a lone }} (write }}}} for a brace)")

        if character != "{":
            literal.append(character)
            index += 1
            continue

        end = _closing_brace(source, index + 1)

        if end is None:
            raise TemplateError(f"{where}: a {{ is never closed")

        body = source[index + 1 : end]
        formula, style = body, "auto"
        head, colon, tail = body.rpartition(":")

        if colon and tail.strip() in FORMATS:
            formula, style = head, tail.strip()
        elif colon and _NAME.match(tail.strip()):
            raise TemplateError(f"{where}: unknown format {tail.strip()!r}")

        try:
            expression = parse(formula.strip())
        except TemplateExpressionError as exc:
            raise TemplateError(f"{where}: {exc}") from exc

        if literal:
            parts.append("".join(literal))
            literal = []

        parts.append(_Placeholder(expression, style))
        index = end + 1

    if literal:
        parts.append("".join(literal))

    return _Text(source, tuple(parts))


def _closing_brace(source: str, start: int) -> int | None:
    quote = ""

    for index in range(start, len(source)):
        character = source[index]

        if quote:
            if character == quote:
                quote = ""
        elif character in "\"'":
            quote = character
        elif character == "{":
            return None
        elif character == "}":
            return index

    return None


@dataclass(frozen=True)
class _Step:
    text: _Text
    when: Expression | None = None


def _parse_steps(value: Any, where: str) -> tuple[_Step, ...]:
    if value is None:
        return ()

    if not isinstance(value, list) or not value:
        raise TemplateError(f"{where} must be a list of steps")

    steps = []

    for number, item in enumerate(value, start=1):
        step_where = f"{where} step {number}"

        if isinstance(item, str):
            steps.append(_Step(_parse_text(item, step_where)))
        elif (
            isinstance(item, dict) and set(item) <= {"text", "when"} and "text" in item
        ):
            when = item.get("when")
            steps.append(
                _Step(
                    _parse_text(item["text"], step_where),
                    None if when is None else _formula(when, f"{step_where} when"),
                )
            )
        else:
            raise TemplateError(
                f"{step_where} must be text or a table with text (and when)"
            )

    return tuple(steps)


def _formula(value: Any, where: str, *, allow_random: bool = False) -> Expression:
    if isinstance(value, bool | int | float):
        # A bare TOML number or boolean, such as answer = 12.
        value = str(value) if isinstance(value, bool) else repr(value)

    if not isinstance(value, str):
        raise TemplateError(f"{where} must be a formula written as text")

    try:
        return parse(value, allow_random)
    except TemplateExpressionError as exc:
        raise TemplateError(f"{where}: {exc}") from exc


@dataclass(frozen=True)
class QuestionTemplate:
    """A parsed, ready-to-use question template."""

    template_id: str
    concept_id: str
    difficulty: float
    question_type: str
    spec: dict[str, Any] = field(repr=False, compare=False)
    fingerprint: str = field(repr=False)
    _vars: tuple[tuple[str, Expression], ...] = field(repr=False, compare=False)
    _where: tuple[Expression, ...] = field(repr=False, compare=False)
    _prompt: _Text = field(repr=False, compare=False)
    _answer: Expression = field(repr=False, compare=False)
    _format: str = field(repr=False, compare=False)
    _options: tuple[Expression, ...] = field(repr=False, compare=False)
    _working: tuple[_Step, ...] = field(repr=False, compare=False)
    _working_regular: tuple[_Step, ...] = field(repr=False, compare=False)
    _checks: tuple[Expression, ...] = field(repr=False, compare=False)
    min_variety: int = 10

    @classmethod
    def from_spec(cls, spec: Mapping[str, Any]) -> QuestionTemplate:
        """Read and check a template table (from TOML or JSON)."""

        if not isinstance(spec, Mapping):
            raise TemplateError("A template must be a table")

        template_id = spec.get("id")

        if not isinstance(template_id, str) or not _ID.match(template_id):
            raise TemplateError(
                f"Template id {template_id!r} must be lower-case letters, digits "
                "and underscores"
            )

        if len(template_id) > MAX_TEMPLATE_ID_LENGTH:
            raise TemplateError(
                f"Template id {template_id} is longer than "
                f"{MAX_TEMPLATE_ID_LENGTH} characters"
            )

        where = f"Template {template_id}"
        unknown = set(spec) - _KEYS

        if unknown:
            raise TemplateError(f"{where} has unknown keys: {sorted(unknown)}")

        version = spec.get("format_version", TEMPLATE_FORMAT_VERSION)

        if version != TEMPLATE_FORMAT_VERSION:
            raise TemplateError(
                f"{where}: format_version {version!r} is not supported "
                f"(this version reads {TEMPLATE_FORMAT_VERSION})"
            )

        concept_id = spec.get("concept")

        if not isinstance(concept_id, str) or not concept_id.strip():
            raise TemplateError(f"{where} needs a concept")

        difficulty = spec.get("difficulty")

        if (
            isinstance(difficulty, bool)
            or not isinstance(difficulty, int | float)
            or not 0.0 <= difficulty <= 1.0
        ):
            raise TemplateError(f"{where} needs a difficulty between 0 and 1")

        question_type = spec.get("type")

        if question_type not in QUESTION_TYPES:
            raise TemplateError(
                f"{where}: type must be one of {', '.join(QUESTION_TYPES)}"
            )

        variables = spec.get("vars", {})

        if not isinstance(variables, Mapping) or not variables:
            raise TemplateError(f"{where} needs a vars table")

        parsed_vars = []
        known = set(CONSTANTS)

        for name, formula in variables.items():
            if (
                not _NAME.match(name)
                or name in FUNCTIONS
                or name in RANDOM_FUNCTIONS
                or name in CONSTANTS
                or name == "answer"
            ):
                raise TemplateError(f"{where}: {name!r} cannot be a value name")

            expression = _formula(formula, f"{where} vars.{name}", allow_random=True)
            missing = expression.names - known

            if missing:
                raise TemplateError(
                    f"{where} vars.{name} uses {sorted(missing)} before they are "
                    "set (values are worked out in order)"
                )

            parsed_vars.append((name, expression))
            known.add(name)

        format_name = spec.get("format", "auto")

        if format_name not in FORMATS:
            raise TemplateError(f"{where}: unknown format {format_name!r}")

        answer = _formula(spec.get("answer"), f"{where} answer")
        with_answer = known | {"answer"}

        def text_field(key: str) -> _Text:
            text = _parse_text(spec.get(key), f"{where} {key}")
            _check_names(text.names, with_answer, f"{where} {key}")
            return text

        prompt = text_field("prompt")
        _check_names(answer.names, known, f"{where} answer")

        options_spec = spec.get("options")
        options: tuple[Expression, ...] = ()

        if question_type == "multiple_choice":
            if not isinstance(options_spec, list) or not 1 <= len(options_spec) <= 7:
                raise TemplateError(
                    f"{where}: a multiple-choice template needs options, a list "
                    "of 1 to 7 wrong-answer formulas"
                )

            options = tuple(
                _formula(item, f"{where} options[{index}]")
                for index, item in enumerate(options_spec)
            )

            for index, option in enumerate(options):
                _check_names(option.names, known, f"{where} options[{index}]")

        elif options_spec is not None:
            raise TemplateError(f"{where}: only multiple choice has options")

        working = _parse_steps(spec.get("working"), f"{where} working")

        if not working:
            raise TemplateError(f"{where} needs working steps")

        working_regular = _parse_steps(
            spec.get("working_regular"), f"{where} working_regular"
        )

        for step in (*working, *working_regular):
            _check_names(step.text.names, with_answer, f"{where} working")

            if step.when is not None:
                _check_names(step.when.names, with_answer, f"{where} working")

        where_rules = spec.get("where", [])

        if not isinstance(where_rules, list):
            raise TemplateError(f"{where}: where must be a list of conditions")

        conditions = tuple(
            _formula(item, f"{where} where[{index}]")
            for index, item in enumerate(where_rules)
        )

        for condition in conditions:
            _check_names(condition.names, known, f"{where} where")

        check_rules = spec.get("checks", [])

        if not isinstance(check_rules, list):
            raise TemplateError(f"{where}: checks must be a list of conditions")

        checks = tuple(
            _formula(item, f"{where} checks[{index}]")
            for index, item in enumerate(check_rules)
        )

        for check in checks:
            _check_names(check.names, with_answer, f"{where} checks")

        min_variety = spec.get("min_variety", 10)

        if (
            isinstance(min_variety, bool)
            or not isinstance(min_variety, int)
            or not 2 <= min_variety <= 1000
        ):
            raise TemplateError(f"{where}: min_variety must be 2 to 1000")

        for key in ("source", "notes"):
            if key in spec and not isinstance(spec[key], str):
                raise TemplateError(f"{where}: {key} must be text")

        canonical = dict(spec)
        fingerprint = template_fingerprint(canonical)

        return cls(
            template_id=template_id,
            concept_id=concept_id,
            difficulty=float(difficulty),
            question_type=question_type,
            spec=canonical,
            fingerprint=fingerprint,
            _vars=tuple(parsed_vars),
            _where=conditions,
            _prompt=prompt,
            _answer=answer,
            _format=format_name,
            _options=options,
            _working=working,
            _working_regular=working_regular,
            _checks=checks,
            min_variety=min_variety,
        )

    def instance_id(self, seed: int) -> str:
        return f"{self.template_id}{INSTANCE_SEPARATOR}{self.fingerprint}.{seed}"

    def generate(self, seed: int) -> Question:
        """The question this template gives for ``seed``.

        Raises ``TemplateError`` if no suitable values are found, or if a
        check fails (the template is wrong, not the values).
        """

        return self._generate(seed)[0]

    def _generate(self, seed: int) -> tuple[Question, int, int]:
        """The question for ``seed``, how many draws were thrown away because
        two multiple-choice options read the same, and how many draws it
        took in all."""

        if (
            isinstance(seed, bool)
            or not isinstance(seed, int)
            or not 0 <= seed <= MAX_SEED
        ):
            raise TemplateError(f"Seed must be a whole number from 0 to {MAX_SEED}")

        rng = random.Random(seed)
        last_problem = "the where conditions were never all true"
        clashes = 0

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                built = self._attempt(rng, seed)
            except EvaluationFailed as exc:
                last_problem = str(exc)
                continue
            except TemplateExpressionError as exc:
                raise TemplateError(f"Template {self.template_id}: {exc}") from exc

            if built is None:
                last_problem = "the where conditions were not all true"
                continue

            if built is _CLASH:
                clashes += 1
                last_problem = "two options read the same"
                continue

            values, question = built
            self._run_checks(values)
            return question, clashes, attempt

        raise TemplateError(
            f"Template {self.template_id} found no suitable values for seed {seed} "
            f"in {MAX_ATTEMPTS} tries (last problem: {last_problem})"
        )

    def _attempt(self, rng: random.Random, seed: int) -> Any:
        """One draw of values: (values, question), None when a where
        condition fails, or ``_CLASH`` when two options read the same."""
        values: dict[str, Any] = {}

        for name, expression in self._vars:
            values[name] = expression.evaluate(values, rng)

        if not all(condition.evaluate(values) for condition in self._where):
            return None

        answer_value = self._answer.evaluate(values)
        values["answer"] = answer_value

        if self.question_type == "true_false":
            if not isinstance(answer_value, bool):
                raise TemplateError(
                    f"Template {self.template_id}: a true/false answer must be a "
                    "condition (True or False)"
                )
            correct = "True" if answer_value else "False"
        else:
            correct = format_value(answer_value, self._format)

        if not correct.strip():
            return None

        options: tuple[str, ...] = ()

        if self.question_type == "multiple_choice":
            chosen = [(answer_value, correct)]

            for option in self._options:
                value = option.evaluate(values)
                text = format_value(value, self._format)

                if not text.strip() or any(
                    _same_option(value, text, other_value, other_text)
                    for other_value, other_text in chosen
                ):
                    # Two options would look the same (or equal the answer):
                    # choose other values.
                    return _CLASH

                chosen.append((value, text))

            texts = [text for _, text in chosen]
            rng.shuffle(texts)
            options = tuple(texts)

        prompt = self._prompt.render(values)
        working = self._render_steps(self._working, values, correct)
        working_regular = (
            self._render_steps(self._working_regular, values, correct)
            if self._working_regular
            else ""
        )

        question = Question(
            question_id=self.instance_id(seed),
            concept_id=self.concept_id,
            prompt=prompt,
            difficulty=self.difficulty,
            question_type=self.question_type,
            options=options,
            correct_answer=correct,
            working=working,
            working_regular=working_regular,
            template_id=self.template_id,
        )
        return values, question

    def _render_steps(
        self,
        steps: Iterable[_Step],
        values: Mapping[str, Any],
        correct: str,
    ) -> str:
        lines = []

        for step in steps:
            if step.when is not None and not step.when.evaluate(values):
                continue

            lines.append(f"{len(lines) + 1}. {step.text.render(values).strip()}")

        return "\n".join(lines) + f"\n\nAnswer: {correct}"

    def _run_checks(self, values: Mapping[str, Any]) -> None:
        for check in self._checks:
            try:
                passed = check.evaluate(values)
            except EvaluationFailed as exc:
                raise TemplateError(
                    f"Template {self.template_id}: check {check.source!r} could "
                    f"not be worked out: {exc}"
                ) from exc

            if passed is not True:
                shown = {
                    name: format_value(value, "auto")
                    if not isinstance(value, float)
                    else repr(value)
                    for name, value in values.items()
                }
                raise TemplateError(
                    f"Template {self.template_id}: check {check.source!r} failed "
                    f"with {shown}"
                )


_CLASH = object()

# A check refuses a template that needs more than this many draws per
# question on average: at 10 (1 in 10 accepted) the chance that a seed finds
# nothing in MAX_ATTEMPTS draws is below one in a billion.
MAX_AVERAGE_DRAWS = 10

# A check refuses a multiple-choice template that throws away more than this
# share of its draws because options clash: some of its questions (often a
# whole case, such as one kind of triangle) could never be asked.
MAX_CLASH_SHARE = 0.15


def _same_option(value: Any, text: str, other_value: Any, other_text: str) -> bool:
    if normalize_answer(text) == normalize_answer(other_text):
        return True

    if answers_match(text, other_text):
        return True

    if is_number(value) and is_number(other_value):
        try:
            return Fraction(value) == Fraction(other_value)
        except (TypeError, ValueError):
            return value == other_value

    return False


def _check_names(names: set[str], known: set[str], where: str) -> None:
    missing = names - known

    if missing:
        raise TemplateError(f"{where} uses unknown values: {sorted(missing)}")


def question_key(question: Question) -> str:
    """What makes two questions the same to a learner: the wording and, for
    multiple choice, the set of options ("Which of these is a factor of 36?"
    can be asked again with other options)."""

    options = sorted(normalize_answer(option) for option in question.options)
    return normalize_answer(question.prompt) + "\x1f" + "\x1f".join(options)


def template_fingerprint(spec: Mapping[str, Any]) -> str:
    """A short hash of the template's content, in order (the order of
    ``vars`` changes the numbers drawn). Questions made from an older version
    of a template carry the older fingerprint."""

    text = json.dumps(spec, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


@dataclass(frozen=True)
class InstanceId:
    template_id: str
    fingerprint: str
    seed: int


def parse_instance_id(question_id: str) -> InstanceId | None:
    """Read ``<template>@<fingerprint>.<seed>``; None for other IDs."""

    match = _INSTANCE.match(question_id)

    if match is None:
        return None

    seed = int(match["seed"])

    if seed > MAX_SEED:
        return None

    return InstanceId(match["template"], match["fingerprint"], seed)


@dataclass(frozen=True)
class TemplateReport:
    template_id: str
    samples: int
    distinct_prompts: int
    question_type: str


def check_template(template: QuestionTemplate, samples: int = 200) -> TemplateReport:
    """Make ``samples`` questions and fail on any problem.

    Every seed must give a question (within the attempt limit), every check
    must pass, few draws may be thrown away (``MAX_AVERAGE_DRAWS``) and
    multiple-choice options must rarely clash (``MAX_CLASH_SHARE``), and the
    template must give at least ``min_variety`` different
    questions (by wording and options), or as many as it was asked for if
    fewer.
    """

    prompts = set()
    clashes = draws = 0

    for seed in range(samples):
        question, thrown_away, used = template._generate(seed)
        clashes += thrown_away
        draws += used
        prompts.add(question_key(question))

    if draws > MAX_AVERAGE_DRAWS * samples:
        raise TemplateError(
            f"Template {template.template_id} needed {draws / samples:.1f} draws "
            f"per question on average (at most {MAX_AVERAGE_DRAWS}); choose "
            "values more directly so fewer are thrown away by where"
        )

    if clashes > MAX_CLASH_SHARE * (samples + clashes):
        raise TemplateError(
            f"Template {template.template_id} threw away {clashes} of "
            f"{samples + clashes} draws because two options read the same; "
            "check its wrong-answer formulas (some questions may never appear)"
        )

    needed = min(template.min_variety, samples)

    if len(prompts) < needed:
        raise TemplateError(
            f"Template {template.template_id} gave only {len(prompts)} different "
            f"questions in {samples} tries; it needs at least {needed}"
        )

    return TemplateReport(
        template_id=template.template_id,
        samples=samples,
        distinct_prompts=len(prompts),
        question_type=template.question_type,
    )
