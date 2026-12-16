"""Tests for loading curricula from TOML data files."""

import re
from fractions import Fraction
from pathlib import Path

import pytest

from tinsel_edu.content import LESSON, WORKED_EXAMPLE
from tinsel_edu.curriculum_files import (
    AnswerCheck,
    CurriculumFileError,
    evaluate_expression,
    load_curriculum,
    parse_number,
    verify_answer_checks,
)
from tinsel_edu.database import Database
from tinsel_edu.seed import main, seed_institution

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
CURRICULA_ROOT = REPOSITORY_ROOT / "curricula"
BUNDLED = sorted(path.parent for path in CURRICULA_ROOT.rglob("curriculum.toml"))

ROOT_FILE = """
[curriculum]
id = "test_curriculum"
name = "Test curriculum"
status = "draft"

[[fields]]
id = "mathematics"
name = "Mathematics"

[[subjects]]
id = "maths"
name = "Maths"
field = "mathematics"
"""


def concept_block(
    concept_id: str,
    prerequisites: tuple[str, ...] = (),
    *,
    lesson: bool = True,
    example: bool = True,
    question: str | None = None,
) -> str:
    prereqs = ", ".join(f'"{item}"' for item in prerequisites)
    parts = [
        f"""
[[concepts]]
id = "{concept_id}"
name = "{concept_id} name"
prerequisites = [{prereqs}]
"""
    ]

    if lesson:
        parts.append('[[concepts.lessons]]\ntitle = "Lesson"\nbody = "Teach."\n')

    if example:
        parts.append('[[concepts.examples]]\ntitle = "Example"\nbody = "Show."\n')

    parts.append(
        question
        if question is not None
        else (
            '[[concepts.questions]]\nprompt = "2 + 2?"\ntype = "short_answer"\n'
            'answer = "4"\ncheck = "2 + 2"\ndifficulty = 0.2\n'
        )
    )

    return "\n".join(parts)


def write_curriculum(
    directory: Path,
    concepts: str,
    *,
    root: str = ROOT_FILE,
    subject: str = "maths",
) -> Path:
    (directory / "topics").mkdir(parents=True)
    (directory / "curriculum.toml").write_text(root, encoding="utf-8")
    (directory / "topics" / "01-topic.toml").write_text(
        f'[topic]\nid = "topic_one"\nname = "Topic one"\nsubject = "{subject}"\n'
        f'alignment = "Test theme"\n{concepts}',
        encoding="utf-8",
    )
    return directory


def test_loads_a_small_curriculum(tmp_path: Path) -> None:
    directory = write_curriculum(
        tmp_path,
        concept_block("a") + concept_block("b", ("a",)),
    )

    loaded = load_curriculum(directory)

    assert loaded.metadata.curriculum_id == "test_curriculum"
    assert loaded.metadata.status == "draft"
    assert [c.concept_id for c in loaded.curriculum.concepts] == ["a", "b"]
    assert loaded.curriculum.concepts[1].prerequisites == ("a",)
    assert loaded.curriculum.concepts[0].topic_id == "topic_one"
    assert loaded.curriculum.concepts[0].subject_id == "maths"
    assert loaded.concept_alignment == {"a": "Test theme", "b": "Test theme"}
    assert {item.content_id for item in loaded.curriculum.content} == {
        "a_lesson_1",
        "a_example_1",
        "b_lesson_1",
        "b_example_1",
    }
    assert [q.question_id for q in loaded.curriculum.questions] == ["a_q1", "b_q1"]
    assert len(loaded.answer_checks) == 2


def test_rejects_a_prerequisite_cycle(tmp_path: Path) -> None:
    directory = write_curriculum(
        tmp_path,
        concept_block("a", ("c",))
        + concept_block("b", ("a",))
        + concept_block("c", ("b",)),
    )

    with pytest.raises(ValueError, match="Circular prerequisite"):
        load_curriculum(directory)


def test_rejects_an_unknown_prerequisite(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, concept_block("a", ("missing",)))

    with pytest.raises(ValueError, match="Unknown prerequisite"):
        load_curriculum(directory)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"lesson": False}, "has no lesson"),
        ({"example": False}, "has no worked example"),
        ({"question": ""}, "has no questions"),
    ],
)
def test_rejects_a_concept_missing_teaching_or_questions(
    tmp_path: Path, kwargs: dict, message: str
) -> None:
    directory = write_curriculum(tmp_path, concept_block("a", **kwargs))

    with pytest.raises(ValueError, match=message):
        load_curriculum(directory)


def test_rejects_duplicate_concept_ids(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, concept_block("a") + concept_block("a"))

    with pytest.raises(CurriculumFileError, match="Duplicate concept IDs: a"):
        load_curriculum(directory)


def test_rejects_a_topic_with_an_unknown_subject(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, concept_block("a"), subject="physics")

    with pytest.raises(CurriculumFileError, match="unknown subject physics"):
        load_curriculum(directory)


def test_rejects_a_wrong_checked_answer(tmp_path: Path) -> None:
    question = (
        '[[concepts.questions]]\nprompt = "3/4 + 1/8?"\ntype = "short_answer"\n'
        'answer = "4/12"\ncheck = "3/4 + 1/8"\ndifficulty = 0.4\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a", question=question))

    with pytest.raises(CurriculumFileError, match="does not match"):
        load_curriculum(directory)


def test_rejects_a_question_without_difficulty(tmp_path: Path) -> None:
    question = (
        '[[concepts.questions]]\nprompt = "2 + 2?"\ntype = "short_answer"\n'
        'answer = "4"\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a", question=question))

    with pytest.raises(CurriculumFileError, match="numeric difficulty"):
        load_curriculum(directory)


def test_rejects_an_unknown_question_type(tmp_path: Path) -> None:
    question = (
        '[[concepts.questions]]\nprompt = "Explain."\ntype = "essay"\n'
        'answer = "x"\ndifficulty = 0.4\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a", question=question))

    with pytest.raises(CurriculumFileError, match="unknown type"):
        load_curriculum(directory)


def test_reports_malformed_toml(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, "[[concepts]\nid = ")

    with pytest.raises(CurriculumFileError, match="01-topic.toml"):
        load_curriculum(directory)


def test_reports_a_missing_root_file(tmp_path: Path) -> None:
    with pytest.raises(CurriculumFileError, match="Missing curriculum file"):
        load_curriculum(tmp_path)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3 * 4", Fraction(14)),
        ("3/4 + 1/8", Fraction(7, 8)),
        ("0.1 + 0.2", Fraction(3, 10)),
        ("-5 - (-8)", Fraction(3)),
        ("2**3 * 3**2", Fraction(72)),
    ],
)
def test_evaluates_check_expressions_exactly(
    expression: str, expected: Fraction
) -> None:
    assert evaluate_expression(expression) == expected


@pytest.mark.parametrize("expression", ["__import__('os')", "abs(-1)", "2 ** 0.5"])
def test_refuses_unsafe_or_unsupported_expressions(expression: str) -> None:
    with pytest.raises(CurriculumFileError):
        evaluate_expression(expression)


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("12", Fraction(12)),
        ("-3", Fraction(-3)),
        ("0.25", Fraction(1, 4)),
        ("3/4", Fraction(3, 4)),
        ("2 1/3", Fraction(7, 3)),
        ("1,250,000", Fraction(1_250_000)),
        ("12 cm", None),
    ],
)
def test_parses_numeric_answers(answer: str, expected: Fraction | None) -> None:
    assert parse_number(answer) == expected


def test_a_non_numeric_checked_answer_is_an_error() -> None:
    with pytest.raises(CurriculumFileError, match="not a number"):
        verify_answer_checks([AnswerCheck("q", "2 + 2", "four")])


def test_seed_command_loads_a_curriculum_directory(tmp_path: Path) -> None:
    directory = write_curriculum(
        tmp_path / "curriculum",
        concept_block("a") + concept_block("b", ("a",)),
    )

    exit_code = main(
        [
            "--institution",
            "school_test",
            "--database-directory",
            str(tmp_path / "institutions"),
            "--curriculum",
            str(directory),
        ]
    )

    assert exit_code == 0
    assert (tmp_path / "institutions" / "school_test.db").exists()


# --- Bundled curricula --------------------------------------------------------


def test_there_is_at_least_one_bundled_curriculum() -> None:
    assert BUNDLED


@pytest.mark.parametrize("directory", BUNDLED, ids=lambda path: path.name)
def test_bundled_curriculum_is_valid_and_complete(directory: Path) -> None:
    loaded = load_curriculum(directory)
    curriculum = loaded.curriculum

    for concept in curriculum.concepts:
        kinds = [
            item.kind
            for item in curriculum.content
            if item.concept_id == concept.concept_id
        ]
        questions = [
            question
            for question in curriculum.questions
            if question.concept_id == concept.concept_id
        ]

        assert kinds.count(LESSON) >= 1, concept.concept_id
        assert kinds.count(WORKED_EXAMPLE) >= 2, concept.concept_id
        assert len(questions) >= 4, concept.concept_id
        assert loaded.concept_alignment[concept.concept_id], concept.concept_id


@pytest.mark.parametrize("directory", BUNDLED, ids=lambda path: path.name)
def test_bundled_curriculum_seeds_an_empty_institution(
    directory: Path, tmp_path: Path
) -> None:
    loaded = load_curriculum(directory)
    database = Database("school_test", tmp_path)

    summary = seed_institution(database, loaded.curriculum)

    assert summary.counts["concepts"] == len(loaded.curriculum.concepts)
    assert summary.counts["questions"] == len(loaded.curriculum.questions)


def test_rejects_repeated_multiple_choice_options(tmp_path: Path) -> None:
    question = (
        '[[concepts.questions]]\nprompt = "Pick one."\ntype = "multiple_choice"\n'
        'options = ["4", "4", "5"]\nanswer = "4"\ndifficulty = 0.4\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a", question=question))

    with pytest.raises(CurriculumFileError, match="repeats an option"):
        load_curriculum(directory)


# --- Bundles that build on other bundles ----------------------------------------


def write_bundle(
    directory: Path,
    bundle_id: str,
    subject: str,
    concepts: str,
    requires: tuple[str, ...] = (),
    field_name: str = "Mathematics",
) -> Path:
    required = ", ".join(f'"{item}"' for item in requires)
    root = f"""
[curriculum]
id = "{bundle_id}"
name = "{bundle_id}"
status = "draft"
requires = [{required}]

[[fields]]
id = "mathematics"
name = "{field_name}"

[[subjects]]
id = "{subject}"
name = "{subject}"
field = "mathematics"
"""
    (directory / "topics").mkdir(parents=True)
    (directory / "curriculum.toml").write_text(root, encoding="utf-8")
    (directory / "topics" / "01-topic.toml").write_text(
        f'[topic]\nid = "{subject}_topic"\nname = "Topic"\nsubject = "{subject}"\n'
        f'alignment = "Test theme"\n{concepts}',
        encoding="utf-8",
    )
    return directory


def test_a_bundle_loads_the_bundles_it_requires(tmp_path: Path) -> None:
    write_bundle(tmp_path / "one", "one", "maths_1", concept_block("a"))
    two = write_bundle(
        tmp_path / "two",
        "two",
        "maths_2",
        concept_block("b", ("a",)),
        requires=("one",),
    )

    loaded = load_curriculum(two)

    assert loaded.metadata.curriculum_id == "two"
    assert [b.curriculum_id for b in loaded.bundles] == ["one", "two"]
    assert [c.concept_id for c in loaded.curriculum.concepts] == ["a", "b"]
    assert [f.field_id for f in loaded.curriculum.fields] == ["mathematics"]


def test_a_cross_bundle_prerequisite_needs_the_requirement(tmp_path: Path) -> None:
    write_bundle(tmp_path / "one", "one", "maths_1", concept_block("a"))
    two = write_bundle(tmp_path / "two", "two", "maths_2", concept_block("b", ("a",)))

    with pytest.raises(ValueError, match="Unknown prerequisite 'a'"):
        load_curriculum(two)


def test_a_missing_required_bundle_is_reported(tmp_path: Path) -> None:
    two = write_bundle(
        tmp_path / "two",
        "two",
        "maths_2",
        concept_block("b"),
        requires=("nowhere",),
    )

    with pytest.raises(CurriculumFileError, match="Missing curriculum file"):
        load_curriculum(two)


def test_circular_bundle_requirements_are_rejected(tmp_path: Path) -> None:
    write_bundle(
        tmp_path / "one", "one", "maths_1", concept_block("a"), requires=("two",)
    )
    two = write_bundle(
        tmp_path / "two", "two", "maths_2", concept_block("b"), requires=("one",)
    )

    with pytest.raises(CurriculumFileError, match="Circular bundle requirement"):
        load_curriculum(two)


def test_a_field_defined_differently_in_two_bundles_is_rejected(
    tmp_path: Path,
) -> None:
    write_bundle(tmp_path / "one", "one", "maths_1", concept_block("a"))
    two = write_bundle(
        tmp_path / "two",
        "two",
        "maths_2",
        concept_block("b"),
        requires=("one",),
        field_name="Maths",
    )

    with pytest.raises(CurriculumFileError, match="defined differently"):
        load_curriculum(two)


def test_seed_command_accepts_several_bundles(tmp_path: Path) -> None:
    one = write_bundle(tmp_path / "one", "one", "maths_1", concept_block("a"))
    other = write_bundle(tmp_path / "other", "other", "english", concept_block("e"))

    exit_code = main(
        [
            "--institution",
            "school_test",
            "--database-directory",
            str(tmp_path / "institutions"),
            "--curriculum",
            str(one),
            "--curriculum",
            str(other),
        ]
    )

    assert exit_code == 0


@pytest.mark.parametrize("directory", BUNDLED, ids=lambda path: path.name)
def test_bundled_curriculum_coverage_names_every_concept(directory: Path) -> None:
    coverage_file = directory / "COVERAGE.md"
    assert coverage_file.exists(), f"{directory.name} has no COVERAGE.md"

    loaded = load_curriculum(directory)
    own_subjects = {
        subject.subject_id
        for subject in loaded.curriculum.subjects
        if subject.subject_id.startswith(directory.name.split("-")[0])
    }
    own = {
        concept.concept_id
        for concept in loaded.curriculum.concepts
        if concept.subject_id in own_subjects
    }
    every = {concept.concept_id for concept in loaded.curriculum.concepts}
    named = set(re.findall(r"`([a-z0-9]+_[a-z0-9_]+)`", coverage_file.read_text()))

    assert own, directory.name
    assert own <= named, f"Not in COVERAGE.md: {sorted(own - named)}"
    assert named <= every, f"COVERAGE.md names unknown concepts: {named - every}"


@pytest.mark.parametrize("directory", BUNDLED, ids=lambda path: path.name)
def test_bundled_long_numeric_answers_say_how_to_write_them(directory: Path) -> None:
    loaded = load_curriculum(directory)

    for question in loaded.curriculum.questions:
        if question.question_type != "short_answer":
            continue

        answer = question.correct_answer

        if re.fullmatch(r"-?\d{4,}", answer):
            assert (
                "without commas" in question.prompt or "digits only" in question.prompt
            ), question.question_id

        if re.fullmatch(r"-?\d{1,3}(,\d{3})+", answer):
            assert "with commas" in question.prompt, question.question_id


def test_a_check_that_divides_by_zero_is_reported() -> None:
    with pytest.raises(CurriculumFileError, match="divides by zero"):
        evaluate_expression("1 / (2 - 2)")


def test_an_answer_with_a_zero_denominator_is_not_a_number() -> None:
    assert parse_number("3/0") is None


@pytest.mark.parametrize("name", ["../one", "..", "a/b"])
def test_requires_names_only_sibling_bundles(tmp_path: Path, name: str) -> None:
    bundle = write_bundle(
        tmp_path / "two", "two", "maths_2", concept_block("b"), requires=(name,)
    )

    with pytest.raises(CurriculumFileError, match="bundle directory names"):
        load_curriculum(bundle)


def graded_concept(
    concept_id: str,
    example_difficulties: tuple[float | None, ...],
    question_difficulties: tuple[float, ...],
) -> str:
    parts = [
        (
            f'\n[[concepts]]\nid = "{concept_id}"\nname = "{concept_id}"\n'
            "prerequisites = []\n"
        ),
        '[[concepts.lessons]]\ntitle = "Lesson"\nbody = "Teach."\n',
    ]

    for value in example_difficulties:
        line = "" if value is None else f"difficulty = {value}\n"
        parts.append(f'[[concepts.examples]]\ntitle = "E"\nbody = "Show."\n{line}')

    for number, value in enumerate(question_difficulties, start=1):
        parts.append(
            f'[[concepts.questions]]\nprompt = "Question {number}"\n'
            f'type = "short_answer"\nanswer = "1"\ndifficulty = {value}\n'
        )

    return "\n".join(parts)


STANDARDS = """
[standards]
min_worked_examples = 2
min_questions = 3
increasing_difficulty = true
"""


def test_standards_accept_concepts_that_meet_them(tmp_path: Path) -> None:
    directory = write_curriculum(
        tmp_path,
        graded_concept("a", (0.1, 0.4), (0.2, 0.2, 0.6)),
        root=ROOT_FILE + STANDARDS,
    )

    assert len(load_curriculum(directory).curriculum.questions) == 3


@pytest.mark.parametrize(
    ("examples", "questions", "message"),
    [
        ((0.1,), (0.1, 0.2, 0.3), "1 worked examples"),
        ((0.1, 0.2), (0.1, 0.2), "2 questions"),
        ((0.5, 0.2), (0.1, 0.2, 0.3), "worked examples must go from easiest"),
        ((0.1, 0.2), (0.1, 0.5, 0.3), "questions must go from easiest"),
        ((0.1, None), (0.1, 0.2, 0.3), "needs a difficulty"),
    ],
)
def test_standards_reject_short_or_unordered_concepts(
    tmp_path: Path,
    examples: tuple[float | None, ...],
    questions: tuple[float, ...],
    message: str,
) -> None:
    directory = write_curriculum(
        tmp_path,
        graded_concept("a", examples, questions),
        root=ROOT_FILE + STANDARDS,
    )

    with pytest.raises(CurriculumFileError, match=message):
        load_curriculum(directory)


def test_standards_reject_unknown_keys(tmp_path: Path) -> None:
    directory = write_curriculum(
        tmp_path,
        concept_block("a"),
        root=ROOT_FILE + "\n[standards]\nmin_question = 3\n",
    )

    with pytest.raises(CurriculumFileError, match="unknown keys"):
        load_curriculum(directory)


def test_bundles_without_standards_keep_the_old_minimums(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, graded_concept("a", (0.9,), (0.5, 0.1)))

    assert len(load_curriculum(directory).curriculum.questions) == 2


def test_a_subject_can_name_its_class(tmp_path: Path) -> None:
    root = ROOT_FILE.replace(
        'field = "mathematics"\n', 'field = "mathematics"\nclass_level = "jss2"\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a"), root=root)

    loaded = load_curriculum(directory)

    assert loaded.curriculum.subjects[0].class_level == "jss2"


def test_a_subject_without_a_class_has_none(tmp_path: Path) -> None:
    directory = write_curriculum(tmp_path, concept_block("a"))

    assert load_curriculum(directory).curriculum.subjects[0].class_level == ""


def test_an_unknown_subject_class_is_rejected(tmp_path: Path) -> None:
    root = ROOT_FILE.replace(
        'field = "mathematics"\n', 'field = "mathematics"\nclass_level = "sss2"\n'
    )
    directory = write_curriculum(tmp_path, concept_block("a"), root=root)

    with pytest.raises(CurriculumFileError, match="class_level"):
        load_curriculum(directory)


@pytest.mark.parametrize("directory", BUNDLED, ids=lambda path: path.name)
def test_bundled_nerdc_subjects_name_their_class(directory: Path) -> None:
    subjects = load_curriculum(directory).curriculum.subjects
    expected = directory.name.split("-")[0].replace("sss", "ss")

    own = [
        item
        for item in subjects
        if item.subject_id.startswith(directory.name.split("-")[0])
    ]

    assert own and all(item.class_level == expected for item in own)


def test_reads_the_optional_regular_explanation(tmp_path: Path) -> None:
    block = concept_block("a", lesson=False, example=False).replace(
        "[[concepts.questions]]",
        '[[concepts.lessons]]\ntitle = "Lesson"\nbody = "Every word explained."\n'
        'regular = "  In fewer words.  "\n\n'
        '[[concepts.examples]]\ntitle = "Example"\nbody = "Show."\n\n'
        "[[concepts.questions]]",
    )
    loaded = load_curriculum(write_curriculum(tmp_path, block))

    lesson, example = loaded.curriculum.content
    assert lesson.body == "Every word explained."
    assert lesson.regular_body == "In fewer words."
    assert example.regular_body == ""


def test_rejects_a_blank_regular_explanation(tmp_path: Path) -> None:
    block = concept_block("a").replace(
        'body = "Teach."\n', 'body = "Teach."\nregular = "  "\n'
    )

    with pytest.raises(CurriculumFileError, match="'regular' must be non-empty"):
        load_curriculum(write_curriculum(tmp_path, block))


def test_parse_number_and_evaluate_expression_edge_cases() -> None:
    assert parse_number("2 1/0") is None

    with pytest.raises(CurriculumFileError, match="divides by zero"):
        evaluate_expression("0 ** -1")

    with pytest.raises(CurriculumFileError, match="unsupported number literal"):
        evaluate_expression("0x10")
