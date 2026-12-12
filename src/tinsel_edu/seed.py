"""Seed an institution database with the Tinsel demo curriculum.

The demo curriculum stands in for a school's uploaded curriculum until
curriculum ingestion exists. It is simulated data: one subject, a small
prerequisite chain, and for every concept a lesson, worked examples of that
same concept, and questions.

Run from the repository root::

    python -m tinsel_edu.seed
    python -m tinsel_edu.seed --institution school_001
    python -m tinsel_edu.seed --institution tinsel_independent \
        --curriculum curricula/nerdc/jss1-mathematics

``--curriculum`` loads a curriculum from TOML data files instead of the built-in
demo; see ``curricula/README.md``.

``--refresh-content`` updates the lessons, worked examples and questions of a
database that is already seeded, keeping every learner record::

    python -m tinsel_edu.seed --institution tinsel_independent \
        --curriculum curricula/nerdc/sss3-mathematics --refresh-content
"""

import argparse
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field, replace
from pathlib import Path

from .catalogue import ConceptCatalogue
from .concepts import Concept
from .content import LESSON, WORKED_EXAMPLE, LearningContent
from .curriculum import AcademicField, Subject, Topic
from .database import Database
from .question_templates import QuestionTemplate, TemplateError, check_template
from .questions import Question
from .repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    LearningContentRepository,
    QuestionRepository,
    QuestionTemplateRepository,
    SubjectRepository,
    TopicRepository,
)

# Questions each template must make without a problem before it is stored.
TEMPLATE_CHECK_SAMPLES = 60


@dataclass(frozen=True)
class Curriculum:
    """A complete curriculum bundle ready to be stored."""

    fields: tuple[AcademicField, ...]
    subjects: tuple[Subject, ...]
    topics: tuple[Topic, ...]
    concepts: tuple[Concept, ...]
    content: tuple[LearningContent, ...]
    questions: tuple[Question, ...]
    # Question templates (fresh numbers for each learner); see
    # ``tinsel_edu.question_templates``.
    templates: tuple[QuestionTemplate, ...] = ()


@dataclass(frozen=True)
class SeedSummary:
    """Counts of records written by a seed run."""

    institution_id: str
    counts: dict[str, int] = field(default_factory=dict)


def _lesson(concept_id: str, title: str, body: str) -> LearningContent:
    return LearningContent(
        content_id=f"{concept_id}_lesson",
        concept_id=concept_id,
        kind=LESSON,
        title=title,
        body=body,
        position=0,
    )


def _example(
    concept_id: str,
    position: int,
    title: str,
    body: str,
) -> LearningContent:
    return LearningContent(
        content_id=f"{concept_id}_example_{position + 1}",
        concept_id=concept_id,
        kind=WORKED_EXAMPLE,
        title=title,
        body=body,
        position=position,
    )


def build_demo_curriculum() -> Curriculum:
    """Return the demo arithmetic curriculum."""

    fields = (
        AcademicField(
            field_id="mathematics",
            name="Mathematics",
            description="Number, algebra, geometry and data.",
        ),
    )

    subjects = (
        Subject(
            subject_id="arithmetic",
            name="Arithmetic",
            field_id="mathematics",
            description="Working with whole numbers.",
        ),
    )

    topics = (
        Topic(
            topic_id="arith_place_value",
            name="Place value",
            subject_id="arithmetic",
            description="What each digit in a number is worth.",
        ),
        Topic(
            topic_id="arith_multiplication",
            name="Multiplication",
            subject_id="arithmetic",
            description="Multiplication facts up to 12 x 12.",
        ),
        Topic(
            topic_id="arith_division",
            name="Division",
            subject_id="arithmetic",
            description="Sharing and grouping whole numbers.",
        ),
    )

    concepts = (
        Concept(
            concept_id="place_value",
            name="Place value",
            subject_id="arithmetic",
            topic_id="arith_place_value",
            description="Ones, tens, hundreds and thousands.",
        ),
        Concept(
            concept_id="multiplication_facts",
            name="Multiplication facts",
            subject_id="arithmetic",
            topic_id="arith_multiplication",
            description="Recall products up to 12 x 12.",
            prerequisites=("place_value",),
        ),
        Concept(
            concept_id="short_division",
            name="Short division",
            subject_id="arithmetic",
            topic_id="arith_division",
            description="Dividing by a single digit, with remainders.",
            prerequisites=("multiplication_facts",),
        ),
        Concept(
            concept_id="long_division",
            name="Long division",
            subject_id="arithmetic",
            topic_id="arith_division",
            description="Dividing by a two-digit number, writing every step.",
            prerequisites=("place_value", "short_division"),
        ),
    )

    content = (
        _lesson(
            "place_value",
            "What each digit is worth",
            "In a whole number, each digit's value depends on its place. From the "
            "right, the places are ones, tens, hundreds and thousands, and each "
            "place is worth ten times the place to its right.\n\n"
            "In 4,372 the 4 is worth 4,000, the 3 is worth 300, the 7 is worth 70 "
            "and the 2 is worth 2. Writing a number as the sum of its place values "
            "is called expanded form: 4,000 + 300 + 70 + 2.",
        ),
        _example(
            "place_value",
            0,
            "Value of a digit",
            "What is the value of the 6 in 5,682?\n\n"
            "1. Count places from the right: 2 is ones, 8 is tens, 6 is hundreds.\n"
            "2. The 6 is in the hundreds place, so it is worth 6 x 100.\n\n"
            "Answer: 600.",
        ),
        _example(
            "place_value",
            1,
            "Expanded form",
            "Write 7,049 in expanded form.\n\n"
            "1. 7 is in the thousands place: 7,000.\n"
            "2. 0 is in the hundreds place: 0, so it can be left out.\n"
            "3. 4 is in the tens place: 40.\n"
            "4. 9 is in the ones place: 9.\n\n"
            "Answer: 7,000 + 40 + 9.",
        ),
        _lesson(
            "multiplication_facts",
            "Multiplication as repeated addition",
            "Multiplying means adding equal groups. 4 x 3 means four groups of "
            "three: 3 + 3 + 3 + 3 = 12. The order does not matter, so 4 x 3 and "
            "3 x 4 are both 12.\n\n"
            "Knowing facts up to 12 x 12 by heart makes division much faster, "
            "because every division fact is a multiplication fact in reverse.",
        ),
        _example(
            "multiplication_facts",
            0,
            "Using a fact you know",
            "Work out 7 x 8.\n\n"
            "1. If you know 7 x 4 = 28, double it: 7 x 8 = 2 x (7 x 4).\n"
            "2. 2 x 28 = 56.\n\n"
            "Answer: 56.",
        ),
        _example(
            "multiplication_facts",
            1,
            "Splitting a number",
            "Work out 6 x 12.\n\n"
            "1. Split 12 into 10 + 2.\n"
            "2. 6 x 10 = 60 and 6 x 2 = 12.\n"
            "3. Add: 60 + 12 = 72.\n\n"
            "Answer: 72.",
        ),
        _lesson(
            "short_division",
            "Dividing by a single digit",
            "Short division divides one digit at a time, from left to right. At "
            "each step, ask how many times the divisor fits into the current "
            "number, write that above, and carry any remainder to the next digit "
            "as tens.\n\n"
            "If something is left at the end, it is the remainder: 17 / 5 = 3 "
            "remainder 2, because 3 x 5 = 15 and 17 - 15 = 2.",
        ),
        _example(
            "short_division",
            0,
            "No remainder",
            "Work out 84 / 4.\n\n"
            "1. 8 / 4 = 2. Write 2.\n"
            "2. 4 / 4 = 1. Write 1.\n\n"
            "Answer: 21. Check: 21 x 4 = 84.",
        ),
        _example(
            "short_division",
            1,
            "Carrying a remainder",
            "Work out 96 / 7.\n\n"
            "1. 9 / 7 = 1 remainder 2. Write 1 and carry the 2 to make 26.\n"
            "2. 26 / 7 = 3 remainder 5. Write 3.\n\n"
            "Answer: 13 remainder 5. Check: 13 x 7 + 5 = 96.",
        ),
        _lesson(
            "long_division",
            "Long division step by step",
            "Long division is short division with every step written out, which "
            "makes it manageable for two-digit divisors. Repeat four steps until "
            "no digits are left:\n\n"
            "1. Divide: how many times does the divisor fit?\n"
            "2. Multiply: the answer digit by the divisor.\n"
            "3. Subtract: to find what is left.\n"
            "4. Bring down: the next digit.\n\n"
            "Whatever is left after the last digit is the remainder.",
        ),
        _example(
            "long_division",
            0,
            "Two-digit divisor, no remainder",
            "Work out 672 / 12.\n\n"
            "1. 12 does not fit into 6, so use 67. 67 / 12 = 5. Write 5.\n"
            "2. Multiply: 5 x 12 = 60. Subtract: 67 - 60 = 7.\n"
            "3. Bring down the 2 to make 72. 72 / 12 = 6. Write 6.\n"
            "4. Multiply: 6 x 12 = 72. Subtract: 72 - 72 = 0.\n\n"
            "Answer: 56. Check: 56 x 12 = 672.",
        ),
        _example(
            "long_division",
            1,
            "With a remainder",
            "Work out 935 / 15.\n\n"
            "1. 93 / 15 = 6. Multiply: 6 x 15 = 90. Subtract: 93 - 90 = 3.\n"
            "2. Bring down the 5 to make 35. 35 / 15 = 2. Write 2.\n"
            "3. Multiply: 2 x 15 = 30. Subtract: 35 - 30 = 5.\n\n"
            "Answer: 62 remainder 5. Check: 62 x 15 + 5 = 935.",
        ),
    )

    questions = (
        Question(
            question_id="pv_q1",
            concept_id="place_value",
            prompt="What is the value of the 4 in 3,481?",
            difficulty=0.2,
            question_type="short_answer",
            correct_answer="400",
        ),
        Question(
            question_id="pv_q2",
            concept_id="place_value",
            prompt="Which number is 6,000 + 50 + 3?",
            difficulty=0.4,
            question_type="multiple_choice",
            options=("6,503", "6,053", "6,530", "653"),
            correct_answer="6,053",
        ),
        Question(
            question_id="pv_q3",
            concept_id="place_value",
            prompt="True or false: in 9,027 the 0 is in the tens place.",
            difficulty=0.5,
            question_type="true_false",
            correct_answer="False",
        ),
        Question(
            question_id="pv_q4",
            concept_id="place_value",
            prompt="How many tens are there in 1,250 altogether?",
            difficulty=0.8,
            question_type="short_answer",
            correct_answer="125",
        ),
        Question(
            question_id="mf_q1",
            concept_id="multiplication_facts",
            prompt="What is 6 x 7?",
            difficulty=0.2,
            question_type="short_answer",
            correct_answer="42",
        ),
        Question(
            question_id="mf_q2",
            concept_id="multiplication_facts",
            prompt="What is 9 x 8?",
            difficulty=0.4,
            question_type="multiple_choice",
            options=("63", "72", "81", "64"),
            correct_answer="72",
        ),
        Question(
            question_id="mf_q3",
            concept_id="multiplication_facts",
            prompt="True or false: 12 x 11 = 132.",
            difficulty=0.6,
            question_type="true_false",
            correct_answer="True",
        ),
        Question(
            question_id="mf_q4",
            concept_id="multiplication_facts",
            prompt="What is 12 x 12?",
            difficulty=0.7,
            question_type="short_answer",
            correct_answer="144",
        ),
        Question(
            question_id="sd_q1",
            concept_id="short_division",
            prompt="What is 63 / 3?",
            difficulty=0.2,
            question_type="short_answer",
            correct_answer="21",
        ),
        Question(
            question_id="sd_q2",
            concept_id="short_division",
            prompt="What is 85 / 5?",
            difficulty=0.4,
            question_type="multiple_choice",
            options=("15", "16", "17", "18"),
            correct_answer="17",
        ),
        Question(
            question_id="sd_q3",
            concept_id="short_division",
            prompt="What is 47 / 6? Write the answer as '7 r 5' style.",
            difficulty=0.6,
            question_type="short_answer",
            correct_answer="7 r 5",
        ),
        Question(
            question_id="sd_q4",
            concept_id="short_division",
            prompt="What is 534 / 6?",
            difficulty=0.8,
            question_type="short_answer",
            correct_answer="89",
        ),
        Question(
            question_id="ld_q1",
            concept_id="long_division",
            prompt="What is 288 / 12?",
            difficulty=0.3,
            question_type="short_answer",
            correct_answer="24",
        ),
        Question(
            question_id="ld_q2",
            concept_id="long_division",
            prompt="What is 845 / 13?",
            difficulty=0.5,
            question_type="multiple_choice",
            options=("63", "65", "67", "75"),
            correct_answer="65",
        ),
        Question(
            question_id="ld_q3",
            concept_id="long_division",
            prompt="True or false: 1,000 / 25 = 40.",
            difficulty=0.5,
            question_type="true_false",
            correct_answer="True",
        ),
        Question(
            question_id="ld_q4",
            concept_id="long_division",
            prompt="What is 7,893 / 21?",
            difficulty=0.8,
            question_type="short_answer",
            correct_answer="375 r 18",
        ),
    )

    return Curriculum(
        fields=fields,
        subjects=subjects,
        topics=topics,
        concepts=concepts,
        content=content,
        questions=questions,
    )


def validate_curriculum(curriculum: Curriculum) -> None:
    """Check a curriculum bundle before writing it.

    Raises ``ValueError`` for unknown or circular prerequisites, for any
    concept that lacks a lesson, a worked example or a question (fixed or
    from a template), and for templates that name an unknown concept, reuse
    an ID, or fail ``check_template``.
    """

    catalogue = ConceptCatalogue()

    for concept in curriculum.concepts:
        catalogue.add(concept)

    catalogue.validate_prerequisites()

    for concept in curriculum.concepts:
        kinds = {
            item.kind
            for item in curriculum.content
            if item.concept_id == concept.concept_id
        }

        if LESSON not in kinds:
            raise ValueError(f"Concept {concept.concept_id} has no lesson")

        if WORKED_EXAMPLE not in kinds:
            raise ValueError(f"Concept {concept.concept_id} has no worked example")

        if not any(
            question.concept_id == concept.concept_id
            for question in (*curriculum.questions, *curriculum.templates)
        ):
            raise ValueError(f"Concept {concept.concept_id} has no questions")

    validate_templates(curriculum)


def validate_templates(
    curriculum: Curriculum,
    samples: int = TEMPLATE_CHECK_SAMPLES,
) -> None:
    """Check every template: known concept, unique ID, and ``samples``
    questions made and checked without a problem."""

    concept_ids = {concept.concept_id for concept in curriculum.concepts}
    question_ids = {question.question_id for question in curriculum.questions}
    seen: set[str] = set()

    for template in curriculum.templates:
        template_id = template.template_id

        if template_id in seen:
            raise ValueError(f"Duplicate template ID: {template_id}")

        if template_id in question_ids:
            raise ValueError(f"Template ID {template_id} is also a question ID")

        if template.concept_id not in concept_ids:
            raise ValueError(
                f"Template {template_id} names unknown concept {template.concept_id}"
            )

        seen.add(template_id)

        try:
            _check_once(template, samples)
        except TemplateError as exc:
            raise ValueError(str(exc)) from exc


# Templates already checked in this process, by content fingerprint: loading
# and seeding the same curriculum again does not repeat the check.
_CHECKED: set[tuple[str, str, int]] = set()


def _check_once(template: QuestionTemplate, samples: int) -> None:
    key = (template.template_id, template.fingerprint, samples)

    if key not in _CHECKED:
        check_template(template, samples=samples)
        _CHECKED.add(key)


def seed_institution(
    database: Database,
    curriculum: Curriculum | None = None,
) -> SeedSummary:
    """Write a curriculum into an empty institution database in one transaction.

    Raises ``ValueError`` if the database already has curriculum data, so a seed
    never mixes with or overwrites existing records.
    """

    curriculum = curriculum if curriculum is not None else build_demo_curriculum()
    validate_curriculum(curriculum)

    database.initialize()

    with closing(database.connect()) as connection:
        existing = connection.execute(
            "SELECT COUNT(*) FROM academic_fields"
        ).fetchone()[0]

        if existing:
            raise ValueError(
                f"Institution {database.institution_id!r} already has curriculum "
                "data; seeding only runs on an empty database"
            )

        with connection:
            for item in curriculum.fields:
                AcademicFieldRepository(database).add(item, connection=connection)

            for item in curriculum.subjects:
                SubjectRepository(database).add(item, connection=connection)

            # Topics and concepts keep the curriculum's teaching order
            # (bundle, then topic file, then file order), counted from 1.
            for position, item in enumerate(curriculum.topics, start=1):
                TopicRepository(database).add(
                    replace(item, position=position), connection=connection
                )

            positions = {
                concept.concept_id: position
                for position, concept in enumerate(curriculum.concepts, start=1)
            }

            # Insert concepts in prerequisite order so foreign keys hold.
            for item in _prerequisite_order(curriculum.concepts):
                ConceptRepository(database).add(
                    replace(item, position=positions[item.concept_id]),
                    connection=connection,
                )

            for item in curriculum.content:
                LearningContentRepository(database).add(item, connection=connection)

            for item in curriculum.questions:
                QuestionRepository(database).add(item, connection=connection)

            for template in curriculum.templates:
                QuestionTemplateRepository(database).add(
                    template, connection=connection
                )

    return SeedSummary(
        institution_id=database.institution_id,
        counts={
            "fields": len(curriculum.fields),
            "subjects": len(curriculum.subjects),
            "topics": len(curriculum.topics),
            "concepts": len(curriculum.concepts),
            "content": len(curriculum.content),
            "questions": len(curriculum.questions),
            "templates": len(curriculum.templates),
        },
    )


@dataclass(frozen=True)
class RefreshSummary:
    """What a content refresh changed."""

    institution_id: str
    updated: int
    added: int
    unchanged: int
    questions_updated: int = 0
    questions_added: int = 0
    templates_updated: int = 0
    templates_added: int = 0
    templates_removed: int = 0


def refresh_content(database: Database, curriculum: Curriculum) -> RefreshSummary:
    """Bring the lessons, worked examples and questions of a seeded database
    up to date.

    Content is matched by ``content_id`` and questions by ``question_id``.
    Changed items are updated in place and new ones (for example an extra
    lesson) are added, all in one transaction. Nothing is deleted, and
    learners' completions, answers and mastery are left alone: an answer
    already given keeps the mark it got. Concepts and topics are not touched,
    and a question cannot move to another concept.

    Question templates are matched by ``template_id``. A template that is no
    longer in the curriculum, for a concept the curriculum covers, is removed:
    templates hold no learner records (questions learners answered were
    stored when they answered them and stay).

    Raises ``ValueError`` if the database has no curriculum yet, or if the
    curriculum has content or questions for a concept the database does not
    have (that needs a full seed, not a refresh).
    """

    validate_curriculum(curriculum)
    database.initialize()

    with closing(database.connect()) as connection:
        known = {
            row[0] for row in connection.execute("SELECT concept_id FROM concepts")
        }

        if not known:
            raise ValueError(
                f"Institution {database.institution_id!r} has no curriculum yet; "
                "seed it first"
            )

        missing = sorted(
            {
                item.concept_id
                for item in (
                    *curriculum.content,
                    *curriculum.questions,
                    *curriculum.templates,
                )
            }
            - known
        )

        if missing:
            raise ValueError(
                "the curriculum has concepts this database does not have "
                f"({', '.join(missing[:5])}"
                + (", ..." if len(missing) > 5 else "")
                + "); a refresh only updates existing concepts"
            )

        current = {
            row[0]: tuple(row[1:])
            for row in connection.execute(
                "SELECT content_id, concept_id, kind, title, body, position, "
                "regular_body FROM learning_content"
            )
        }
        updated = added = unchanged = 0
        current_questions = {
            row[0]: tuple(row[1:])
            for row in connection.execute(
                "SELECT question_id, concept_id, prompt, difficulty, "
                "question_type, options, correct_answer, working, "
                "working_regular FROM questions"
            )
        }
        questions_updated = questions_added = unchanged_questions = 0
        current_templates = {
            row[0]: (row[1], row[2])
            for row in connection.execute(
                "SELECT template_id, concept_id, spec FROM question_templates"
            )
        }
        templates_updated = templates_added = templates_removed = 0

        try:
            with connection:
                for item in curriculum.content:
                    values = (
                        item.concept_id,
                        item.kind,
                        item.title,
                        item.body,
                        item.position,
                        item.regular_body,
                    )
                    old = current.get(item.content_id)

                    if old == values:
                        unchanged += 1
                        continue

                    if old is None:
                        added += 1
                    else:
                        updated += 1

                    connection.execute(
                        "INSERT INTO learning_content "
                        "(content_id, concept_id, kind, title, body, position, "
                        "regular_body) VALUES (?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT (content_id) DO UPDATE SET "
                        "concept_id = excluded.concept_id, kind = excluded.kind, "
                        "title = excluded.title, body = excluded.body, "
                        "position = excluded.position, "
                        "regular_body = excluded.regular_body",
                        (item.content_id, *values),
                    )

                for question in curriculum.questions:
                    values = (
                        question.concept_id,
                        question.prompt,
                        question.difficulty,
                        question.question_type,
                        json.dumps(question.options),
                        question.correct_answer,
                        question.working,
                        question.working_regular,
                    )
                    old = current_questions.get(question.question_id)

                    if old == values:
                        unchanged_questions += 1
                        continue

                    if old is None:
                        questions_added += 1
                    elif old[0] != question.concept_id:
                        raise ValueError(
                            f"question {question.question_id} would move from "
                            f"{old[0]} to {question.concept_id}; a refresh "
                            "cannot move questions between concepts"
                        )
                    else:
                        questions_updated += 1

                    connection.execute(
                        "INSERT INTO questions (question_id, concept_id, prompt, "
                        "difficulty, question_type, options, correct_answer, "
                        "working, working_regular) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                        "ON CONFLICT (question_id) DO UPDATE SET "
                        "prompt = excluded.prompt, "
                        "difficulty = excluded.difficulty, "
                        "question_type = excluded.question_type, "
                        "options = excluded.options, "
                        "correct_answer = excluded.correct_answer, "
                        "working = excluded.working, "
                        "working_regular = excluded.working_regular",
                        (question.question_id, *values),
                    )

                covered = {concept.concept_id for concept in curriculum.concepts}
                wanted = {template.template_id for template in curriculum.templates}

                for template_id, (concept_id, _) in current_templates.items():
                    if concept_id in covered and template_id not in wanted:
                        connection.execute(
                            "DELETE FROM question_templates WHERE template_id = ?",
                            (template_id,),
                        )
                        templates_removed += 1

                for template in curriculum.templates:
                    spec = QuestionTemplateRepository.spec_json(template)
                    old_template = current_templates.get(template.template_id)

                    if old_template == (template.concept_id, spec):
                        continue

                    if old_template is None:
                        templates_added += 1
                    elif old_template[0] != template.concept_id:
                        raise ValueError(
                            f"template {template.template_id} would move from "
                            f"{old_template[0]} to {template.concept_id}; a "
                            "refresh cannot move templates between concepts"
                        )
                    else:
                        templates_updated += 1

                    connection.execute(
                        "INSERT INTO question_templates (template_id, concept_id, "
                        "difficulty, question_type, spec) VALUES (?, ?, ?, ?, ?) "
                        "ON CONFLICT (template_id) DO UPDATE SET "
                        "difficulty = excluded.difficulty, "
                        "question_type = excluded.question_type, "
                        "spec = excluded.spec",
                        (
                            template.template_id,
                            template.concept_id,
                            template.difficulty,
                            template.question_type,
                            spec,
                        ),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"content refresh failed and nothing was changed: {exc}"
            ) from exc

    return RefreshSummary(
        institution_id=database.institution_id,
        updated=updated,
        added=added,
        unchanged=unchanged,
        questions_updated=questions_updated,
        questions_added=questions_added,
        templates_updated=templates_updated,
        templates_added=templates_added,
        templates_removed=templates_removed,
    )


def _prerequisite_order(concepts: tuple[Concept, ...]) -> list[Concept]:
    """Order concepts so every prerequisite comes before its dependants."""

    by_id = {concept.concept_id: concept for concept in concepts}
    ordered: list[Concept] = []
    placed: set[str] = set()

    def place(concept_id: str) -> None:
        if concept_id in placed:
            return

        for prerequisite_id in by_id[concept_id].prerequisites:
            place(prerequisite_id)

        placed.add(concept_id)
        ordered.append(by_id[concept_id])

    for concept in concepts:
        place(concept.concept_id)

    return ordered


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description=(
            "Seed an empty institution database with the demo curriculum, or "
            "with a curriculum directory of TOML files."
        ),
    )
    parser.add_argument(
        "--curriculum",
        type=Path,
        action="append",
        default=None,
        help=(
            "curriculum bundle directory (holding curriculum.toml and topics/); "
            "repeat to load several, and required bundles load automatically"
        ),
    )
    parser.add_argument(
        "--refresh-content",
        action="store_true",
        help=(
            "update the lessons, worked examples and questions of an already "
            "seeded database, keeping all learner records"
        ),
    )
    parser.add_argument("--institution", default="tinsel_demo")
    parser.add_argument(
        "--database-directory",
        type=Path,
        default=Path("data/institutions"),
    )
    args = parser.parse_args(argv)

    database = Database(args.institution, args.database_directory)

    try:
        curriculum = None

        if args.curriculum is not None:
            from .curriculum_files import load_curricula

            curriculum = load_curricula(args.curriculum).curriculum

        if args.refresh_content:
            refreshed = refresh_content(
                database,
                curriculum if curriculum is not None else build_demo_curriculum(),
            )
            print(
                f"Refreshed {refreshed.institution_id} at {database.database_path}: "
                f"{refreshed.updated} updated, {refreshed.added} added, "
                f"{refreshed.unchanged} unchanged; questions: "
                f"{refreshed.questions_updated} updated, "
                f"{refreshed.questions_added} added; templates: "
                f"{refreshed.templates_updated} updated, "
                f"{refreshed.templates_added} added, "
                f"{refreshed.templates_removed} removed"
            )
            return 0

        summary = seed_institution(database, curriculum)
    except ValueError as exc:
        parser.exit(1, f"error: {exc}\n")

    counts = ", ".join(f"{count} {name}" for name, count in summary.counts.items())
    print(f"Seeded {summary.institution_id} at {database.database_path}: {counts}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
