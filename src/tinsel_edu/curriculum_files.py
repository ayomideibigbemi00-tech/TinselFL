"""Load a curriculum bundle from TOML data files.

A curriculum lives on disk as data, not code, so it can be reviewed, versioned
and eventually produced by curriculum ingestion. A curriculum directory holds:

* ``curriculum.toml`` with the curriculum's metadata, its academic fields and
  its subjects;
* ``topics/*.toml``, one file per topic, each holding the topic and its
  concepts. Every concept carries its lessons, worked examples and questions;
* optionally ``templates/*.toml``, each holding ``[[templates]]``: question
  templates that give learners fresh numbers every time (see
  ``docs/question-templates.md``).

Files in ``topics/`` are read in name order. See ``curricula/README.md`` for the
full format.
"""

import ast
import operator
import re
import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any

from .class_levels import CLASS_LEVELS
from .concepts import Concept
from .content import LESSON, WORKED_EXAMPLE, LearningContent
from .curriculum import AcademicField, Subject, Topic
from .question_templates import QuestionTemplate, TemplateError
from .questions import Question
from .seed import Curriculum, validate_curriculum

CURRICULUM_FILE = "curriculum.toml"
TOPICS_DIRECTORY = "topics"
TEMPLATES_DIRECTORY = "templates"

_QUESTION_TYPES = {"multiple_choice", "short_answer", "true_false"}


class CurriculumFileError(ValueError):
    """Raised when a curriculum file is malformed or inconsistent."""


@dataclass(frozen=True)
class CurriculumMetadata:
    """Describe where a curriculum comes from and how far it can be trusted."""

    curriculum_id: str
    name: str
    status: str
    alignment: str = ""
    notes: str = ""


@dataclass(frozen=True)
class AnswerCheck:
    """An arithmetic expression whose value must equal a question's answer."""

    question_id: str
    expression: str
    answer: str


@dataclass(frozen=True)
class LoadedCurriculum:
    """One or more curriculum bundles read from disk and merged.

    ``metadata`` describes the bundle that was asked for; ``bundles`` lists
    every bundle that was loaded, required bundles first.
    """

    metadata: CurriculumMetadata
    curriculum: Curriculum
    answer_checks: tuple[AnswerCheck, ...]
    concept_alignment: dict[str, str]
    bundles: tuple[CurriculumMetadata, ...] = ()


@dataclass(frozen=True)
class ContentStandards:
    """Optional per-bundle minimums, read from a ``[standards]`` table.

    ``increasing_difficulty`` asks every concept's worked examples and
    questions to be listed from easiest to hardest. Worked examples then need
    their own ``difficulty`` values, which are checked but not stored.
    """

    min_worked_examples: int = 0
    min_questions: int = 0
    increasing_difficulty: bool = False


@dataclass
class _Bundle:
    directory: Path
    metadata: CurriculumMetadata
    requires: tuple[str, ...]
    fields: list[AcademicField]
    subjects: list[Subject]
    topics: list[Topic]
    concepts: list[Concept]
    content: list[LearningContent]
    questions: list[Question]
    checks: list[AnswerCheck]
    alignment: dict[str, str]
    example_difficulties: dict[str, list[float | None]]
    standards: ContentStandards = ContentStandards()
    templates: list[QuestionTemplate] = field(default_factory=list)


def load_curriculum(directory: Path) -> LoadedCurriculum:
    """Read, build and validate the curriculum bundle in ``directory``.

    A bundle may name other bundles it builds on in ``requires`` (directory
    names beside it, such as ``"jss1-mathematics"``). Those are loaded first,
    recursively, and merged in, so prerequisites can point across classes.

    Raises ``CurriculumFileError`` for malformed files, duplicate IDs, unknown
    references, circular ``requires`` or failed answer checks, and
    ``ValueError`` from ``validate_curriculum`` for unknown or circular
    prerequisites and concepts without a lesson, worked example or question.
    """

    return load_curricula([directory])


def load_curricula(directories: Iterable[Path]) -> LoadedCurriculum:
    """Load several bundles (and everything they require) as one curriculum."""

    ordered: list[_Bundle] = []
    loaded: dict[Path, _Bundle] = {}
    active: list[Path] = []

    def visit(directory: Path) -> None:
        directory = Path(directory).resolve()

        if directory in loaded:
            return

        if directory in active:
            chain = " -> ".join(path.name for path in [*active, directory])
            raise CurriculumFileError(f"Circular bundle requirement: {chain}")

        active.append(directory)
        bundle = _read_bundle(directory)

        for name in bundle.requires:
            visit(directory.parent / name)

        active.pop()
        loaded[directory] = bundle
        ordered.append(bundle)

    requested = [Path(directory).resolve() for directory in directories]

    if not requested:
        raise CurriculumFileError("No curriculum directories given")

    for directory in requested:
        visit(directory)

    fields: dict[str, AcademicField] = {}

    for bundle in ordered:
        for item in bundle.fields:
            existing = fields.get(item.field_id)

            if existing is not None and existing != item:
                raise CurriculumFileError(
                    f"Field {item.field_id} is defined differently in "
                    f"{bundle.directory.name}"
                )

            fields[item.field_id] = item

    curriculum = Curriculum(
        fields=tuple(fields.values()),
        subjects=tuple(item for b in ordered for item in b.subjects),
        topics=tuple(item for b in ordered for item in b.topics),
        concepts=tuple(item for b in ordered for item in b.concepts),
        content=tuple(item for b in ordered for item in b.content),
        questions=tuple(item for b in ordered for item in b.questions),
        templates=tuple(item for b in ordered for item in b.templates),
    )
    checks = tuple(item for b in ordered for item in b.checks)
    alignment = {key: value for b in ordered for key, value in b.alignment.items()}

    _check_references(curriculum)
    validate_curriculum(curriculum)
    verify_answer_checks(checks)

    return LoadedCurriculum(
        metadata=loaded[requested[0]].metadata,
        curriculum=curriculum,
        answer_checks=checks,
        concept_alignment=alignment,
        bundles=tuple(bundle.metadata for bundle in ordered),
    )


def _read_bundle(directory: Path) -> _Bundle:
    root = _read_toml(directory / CURRICULUM_FILE)
    metadata = _metadata(root, directory / CURRICULUM_FILE)
    requires = root["curriculum"].get("requires", [])

    if not isinstance(requires, list) or not all(
        isinstance(item, str)
        and item.strip()
        and item not in (".", "..")
        and "/" not in item
        and "\\" not in item
        for item in requires
    ):
        raise CurriculumFileError(
            f"{directory.name}/{CURRICULUM_FILE}: requires must be a list of "
            "bundle directory names"
        )

    bundle = _Bundle(
        directory=directory,
        metadata=metadata,
        requires=tuple(requires),
        fields=[
            AcademicField(
                field_id=_text(item, "id", CURRICULUM_FILE),
                name=_text(item, "name", CURRICULUM_FILE),
                description=item.get("description", ""),
            )
            for item in _tables(root, "fields", CURRICULUM_FILE)
        ],
        subjects=[
            Subject(
                subject_id=_text(item, "id", CURRICULUM_FILE),
                name=_text(item, "name", CURRICULUM_FILE),
                field_id=_text(item, "field", CURRICULUM_FILE),
                description=item.get("description", ""),
                class_level=_class_level(item, directory.name),
            )
            for item in _tables(root, "subjects", CURRICULUM_FILE)
        ],
        topics=[],
        concepts=[],
        content=[],
        questions=[],
        checks=[],
        alignment={},
        example_difficulties={},
        standards=_standards(root, directory.name),
    )

    topic_files = sorted((directory / TOPICS_DIRECTORY).glob("*.toml"))

    if not topic_files:
        raise CurriculumFileError(f"No topic files in {directory / TOPICS_DIRECTORY}")

    for path in topic_files:
        _load_topic_file(
            path,
            topics=bundle.topics,
            concepts=bundle.concepts,
            content=bundle.content,
            questions=bundle.questions,
            checks=bundle.checks,
            alignment=bundle.alignment,
            example_difficulties=bundle.example_difficulties,
        )

    _check_standards(bundle)
    bundle.templates = _read_templates(directory)

    return bundle


def _read_templates(directory: Path) -> list[QuestionTemplate]:
    """Read ``templates/*.toml`` (optional), in name order."""

    templates = []

    for path in sorted((directory / TEMPLATES_DIRECTORY).glob("*.toml")):
        data = _read_toml(path)
        where = f"{directory.name}/{TEMPLATES_DIRECTORY}/{path.name}"
        unknown = set(data) - {"templates"}

        if unknown:
            raise CurriculumFileError(f"{where} has unknown keys: {sorted(unknown)}")

        for item in _tables(data, "templates", where):
            try:
                templates.append(QuestionTemplate.from_spec(item))
            except TemplateError as exc:
                raise CurriculumFileError(f"{where}: {exc}") from exc

    return templates


def _standards(root: dict, bundle_name: str) -> ContentStandards:
    table = root.get("standards")

    if table is None:
        return ContentStandards()

    where = f"{bundle_name}/{CURRICULUM_FILE}: [standards]"

    if not isinstance(table, dict):
        raise CurriculumFileError(f"{where} must be a table")

    unknown = set(table) - {
        "min_worked_examples",
        "min_questions",
        "increasing_difficulty",
    }

    if unknown:
        raise CurriculumFileError(f"{where} has unknown keys: {sorted(unknown)}")

    minimums = {}

    for key in ("min_worked_examples", "min_questions"):
        value = table.get(key, 0)

        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise CurriculumFileError(f"{where}: {key} must be a whole number")

        minimums[key] = value

    increasing = table.get("increasing_difficulty", False)

    if not isinstance(increasing, bool):
        raise CurriculumFileError(
            f"{where}: increasing_difficulty must be true or false"
        )

    return ContentStandards(
        min_worked_examples=minimums["min_worked_examples"],
        min_questions=minimums["min_questions"],
        increasing_difficulty=increasing,
    )


def _check_standards(bundle: _Bundle) -> None:
    standards = bundle.standards
    name = bundle.directory.name

    for concept in bundle.concepts:
        concept_id = concept.concept_id
        where = f"{name}: concept {concept_id}"
        examples = bundle.example_difficulties.get(concept_id, [])
        question_difficulties = [
            question.difficulty
            for question in bundle.questions
            if question.concept_id == concept_id
        ]

        if len(examples) < standards.min_worked_examples:
            raise CurriculumFileError(
                f"{where} has {len(examples)} worked examples; the bundle "
                f"requires at least {standards.min_worked_examples}"
            )

        if len(question_difficulties) < standards.min_questions:
            raise CurriculumFileError(
                f"{where} has {len(question_difficulties)} questions; the bundle "
                f"requires at least {standards.min_questions}"
            )

        if not standards.increasing_difficulty:
            continue

        if any(value is None for value in examples):
            raise CurriculumFileError(
                f"{where}: every worked example needs a difficulty when the "
                "bundle requires increasing difficulty"
            )

        for label, values in (
            ("worked examples", examples),
            ("questions", question_difficulties),
        ):
            for position in range(1, len(values)):
                if values[position] < values[position - 1]:
                    raise CurriculumFileError(
                        f"{where}: {label} must go from easiest to hardest, but "
                        f"number {position + 1} is easier than number {position}"
                    )


def _load_topic_file(
    path: Path,
    *,
    topics: list[Topic],
    concepts: list[Concept],
    content: list[LearningContent],
    questions: list[Question],
    checks: list[AnswerCheck],
    alignment: dict[str, str],
    example_difficulties: dict[str, list[float | None]] | None = None,
) -> None:
    data = _read_toml(path)
    where = path.name
    topic_table = data.get("topic")

    if not isinstance(topic_table, dict):
        raise CurriculumFileError(f"{where}: missing [topic] table")

    topic = Topic(
        topic_id=_text(topic_table, "id", where),
        name=_text(topic_table, "name", where),
        subject_id=_text(topic_table, "subject", where),
        description=topic_table.get("description", ""),
    )
    topics.append(topic)
    topic_alignment = topic_table.get("alignment", "")

    for item in _tables(data, "concepts", where):
        concept_id = _text(item, "id", where)
        concept_where = f"{where}: concept {concept_id}"

        concepts.append(
            Concept(
                concept_id=concept_id,
                name=_text(item, "name", concept_where),
                subject_id=topic.subject_id,
                topic_id=topic.topic_id,
                description=item.get("description", ""),
                prerequisites=tuple(item.get("prerequisites", ())),
            )
        )
        alignment[concept_id] = item.get("alignment", topic_alignment)

        for position, lesson in enumerate(_tables(item, "lessons", concept_where)):
            content.append(
                LearningContent(
                    content_id=f"{concept_id}_lesson_{position + 1}",
                    concept_id=concept_id,
                    kind=LESSON,
                    title=_text(lesson, "title", concept_where),
                    body=_body(lesson, concept_where),
                    position=position,
                    regular_body=_regular(lesson, concept_where),
                )
            )

        concept_examples: list[float | None] = []

        if example_difficulties is not None:
            example_difficulties[concept_id] = concept_examples

        for position, example in enumerate(_tables(item, "examples", concept_where)):
            example_difficulty = example.get("difficulty")

            if example_difficulty is not None and (
                isinstance(example_difficulty, bool)
                or not isinstance(example_difficulty, int | float)
                or not 0.0 <= example_difficulty <= 1.0
            ):
                raise CurriculumFileError(
                    f"{concept_where}: worked example {position + 1} needs a "
                    "difficulty between 0 and 1"
                )

            concept_examples.append(
                None if example_difficulty is None else float(example_difficulty)
            )
            content.append(
                LearningContent(
                    content_id=f"{concept_id}_example_{position + 1}",
                    concept_id=concept_id,
                    kind=WORKED_EXAMPLE,
                    title=_text(example, "title", concept_where),
                    body=_body(example, concept_where),
                    position=position,
                    regular_body=_regular(example, concept_where),
                )
            )

        for number, entry in enumerate(
            _tables(item, "questions", concept_where), start=1
        ):
            question_id = f"{concept_id}_q{number}"
            question_type = entry.get("type")

            if question_type not in _QUESTION_TYPES:
                raise CurriculumFileError(
                    f"{concept_where}: question {number} has an unknown type "
                    f"{entry.get('type')!r}"
                )

            answer = entry.get("answer")
            difficulty = entry.get("difficulty")

            if isinstance(difficulty, bool) or not isinstance(difficulty, int | float):
                raise CurriculumFileError(
                    f"{concept_where}: question {number} needs a numeric difficulty"
                )

            if isinstance(answer, bool):
                answer = "True" if answer else "False"

            if not isinstance(answer, str):
                raise CurriculumFileError(
                    f"{concept_where}: question {number} needs a text answer"
                )

            options = tuple(entry.get("options", ()))

            if len(options) != len(set(options)):
                raise CurriculumFileError(
                    f"{concept_where}: question {number} repeats an option"
                )

            questions.append(
                Question(
                    question_id=question_id,
                    concept_id=concept_id,
                    prompt=_text(entry, "prompt", concept_where),
                    difficulty=float(difficulty),
                    question_type=question_type,
                    options=options,
                    correct_answer=answer,
                    working=_optional_text(entry, "working", concept_where),
                    working_regular=_optional_text(
                        entry, "working_regular", concept_where
                    ),
                )
            )

            if "check" in entry:
                checks.append(
                    AnswerCheck(
                        question_id=question_id,
                        expression=_text(entry, "check", concept_where),
                        answer=answer,
                    )
                )


def _check_references(curriculum: Curriculum) -> None:
    """Reject duplicate IDs and references to fields, subjects or topics that
    the curriculum does not define."""

    for label, ids in (
        ("field", [item.field_id for item in curriculum.fields]),
        ("subject", [item.subject_id for item in curriculum.subjects]),
        ("topic", [item.topic_id for item in curriculum.topics]),
        ("concept", [item.concept_id for item in curriculum.concepts]),
        ("content", [item.content_id for item in curriculum.content]),
        ("question", [item.question_id for item in curriculum.questions]),
        ("template", [item.template_id for item in curriculum.templates]),
    ):
        duplicates = sorted({item for item in ids if ids.count(item) > 1})

        if duplicates:
            raise CurriculumFileError(f"Duplicate {label} IDs: {', '.join(duplicates)}")

    field_ids = {item.field_id for item in curriculum.fields}
    subject_ids = {item.subject_id for item in curriculum.subjects}

    for subject in curriculum.subjects:
        if subject.field_id not in field_ids:
            raise CurriculumFileError(
                f"Subject {subject.subject_id} names unknown field {subject.field_id}"
            )

    for topic in curriculum.topics:
        if topic.subject_id not in subject_ids:
            raise CurriculumFileError(
                f"Topic {topic.topic_id} names unknown subject {topic.subject_id}"
            )


def verify_answer_checks(checks: Iterable[AnswerCheck]) -> None:
    """Recompute every checked answer and fail on the first mismatch."""

    for check in checks:
        expected = evaluate_expression(check.expression)
        stated = parse_number(check.answer)

        if stated is None:
            raise CurriculumFileError(
                f"Question {check.question_id}: answer {check.answer!r} is not a "
                "number, so it cannot be checked"
            )

        if expected != stated:
            raise CurriculumFileError(
                f"Question {check.question_id}: answer {check.answer!r} does not "
                f"match {check.expression} = {expected}"
            )


_BINARY: dict[type, Callable[[Fraction, Fraction], Fraction]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def evaluate_expression(expression: str) -> Fraction:
    """Evaluate an arithmetic expression exactly.

    Only numbers, ``+ - * /``, whole-number powers ``**`` and brackets are
    allowed. Decimals are read exactly, so ``0.1 + 0.2`` equals ``0.3``.
    """

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise CurriculumFileError(f"Cannot parse check {expression!r}") from exc

    def walk(node: ast.AST) -> Fraction:
        if isinstance(node, ast.Expression):
            return walk(node.body)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            source = ast.get_source_segment(expression, node) or str(node.value)
            try:
                return Fraction(source)
            except ValueError as exc:
                raise CurriculumFileError(
                    f"Check {expression!r} has an unsupported number literal"
                ) from exc

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)

        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            try:
                return _BINARY[type(node.op)](walk(node.left), walk(node.right))
            except ZeroDivisionError as exc:
                raise CurriculumFileError(
                    f"Check {expression!r} divides by zero"
                ) from exc

        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            exponent = walk(node.right)

            if exponent.denominator != 1 or abs(exponent) > 64:
                raise CurriculumFileError(
                    f"Check {expression!r} needs a small whole-number power"
                )

            try:
                return walk(node.left) ** int(exponent)
            except ZeroDivisionError as exc:
                raise CurriculumFileError(
                    f"Check {expression!r} divides by zero"
                ) from exc

        raise CurriculumFileError(f"Check {expression!r} has an unsupported part")

    return walk(tree)


_MIXED = re.compile(r"^(-?)(\d+) (\d+)/(\d+)$")
_FRACTION = re.compile(r"^-?\d+/\d+$")
_DECIMAL = re.compile(r"^-?\d+(\.\d+)?$")


def parse_number(answer: str) -> Fraction | None:
    """Read an answer as a number: ``12``, ``-3``, ``0.25``, ``3/4`` or
    ``2 1/3``. Thousands separators are ignored. Returns ``None`` otherwise."""

    text = answer.strip().replace(",", "")

    if match := _MIXED.match(text):
        sign, whole, numerator, denominator = match.groups()
        try:
            value = int(whole) + Fraction(int(numerator), int(denominator))
        except ZeroDivisionError:
            return None
        return -value if sign else value

    if _FRACTION.match(text) or _DECIMAL.match(text):
        try:
            return Fraction(text)
        except ZeroDivisionError:
            return None

    return None


def _read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError as exc:
        raise CurriculumFileError(f"Missing curriculum file {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise CurriculumFileError(f"{path.name}: {exc}") from exc


def _metadata(root: dict[str, Any], path: Path) -> CurriculumMetadata:
    table = root.get("curriculum")

    if not isinstance(table, dict):
        raise CurriculumFileError(f"{path.name}: missing [curriculum] table")

    return CurriculumMetadata(
        curriculum_id=_text(table, "id", path.name),
        name=_text(table, "name", path.name),
        status=_text(table, "status", path.name),
        alignment=table.get("alignment", ""),
        notes=table.get("notes", ""),
    )


def _tables(data: dict[str, Any], key: str, where: str) -> list[dict[str, Any]]:
    value = data.get(key, [])

    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise CurriculumFileError(f"{where}: {key} must be an array of tables")

    return value


def _class_level(subject: dict[str, Any], bundle_name: str) -> str:
    """Read a subject's optional ``class_level`` (jss1 to ss3)."""

    value = subject.get("class_level", "")

    if value != "" and value not in CLASS_LEVELS:
        raise CurriculumFileError(
            f"{bundle_name}/{CURRICULUM_FILE}: subject {subject.get('id')!r} has "
            f"unknown class_level {value!r}; use one of " + ", ".join(CLASS_LEVELS)
        )

    return value


def _text(data: dict[str, Any], key: str, where: str) -> str:
    value = data.get(key)

    if not isinstance(value, str) or not value.strip():
        raise CurriculumFileError(f"{where}: {key!r} must be non-empty text")

    return value


def _body(data: dict[str, Any], where: str) -> str:
    return _text(data, "body", where).strip()


def _optional_text(data: dict[str, Any], key: str, where: str) -> str:
    """Read optional text, such as a question's working; "" when absent."""

    if key not in data:
        return ""

    return _text(data, key, where).strip()


def _regular(data: dict[str, Any], where: str) -> str:
    """Read the optional Regular version of a lesson or worked example."""

    if "regular" not in data:
        return ""

    return _text(data, "regular", where).strip()
