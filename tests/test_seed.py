"""Tests for the demo curriculum seed."""

import dataclasses
import sqlite3

import pytest

from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.content import LESSON, WORKED_EXAMPLE
from tinsel_edu.database import Database
from tinsel_edu.repositories import (
    ConceptRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
    TopicRepository,
)
from tinsel_edu.seed import (
    build_demo_curriculum,
    main,
    seed_institution,
    validate_curriculum,
)


@pytest.fixture
def database(tmp_path):
    return Database(institution_id="seed_test", database_directory=tmp_path)


def test_demo_curriculum_is_valid():
    validate_curriculum(build_demo_curriculum())


def test_every_concept_has_lesson_examples_and_questions():
    curriculum = build_demo_curriculum()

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

        assert kinds.count(LESSON) >= 1
        assert kinds.count(WORKED_EXAMPLE) >= 2
        assert len(questions) >= 3


def test_seed_writes_every_record(database):
    summary = seed_institution(database)
    curriculum = build_demo_curriculum()

    assert summary.institution_id == "seed_test"
    assert summary.counts == {
        "fields": 1,
        "subjects": 1,
        "topics": 3,
        "concepts": 4,
        "content": len(curriculum.content),
        "questions": len(curriculum.questions),
        "templates": 0,
    }
    assert len(ConceptRepository(database).get_all()) == 4
    assert len(QuestionRepository(database).get_all()) == len(curriculum.questions)

    long_division = LearningContentRepository(database).get_by_concept("long_division")
    assert long_division[0].kind == LESSON
    assert {item.kind for item in long_division[1:]} == {WORKED_EXAMPLE}


def test_seed_refuses_a_database_that_already_has_curriculum(database):
    seed_institution(database)

    with pytest.raises(ValueError, match="already has curriculum data"):
        seed_institution(database)

    assert len(ConceptRepository(database).get_all()) == 4


def test_seed_rolls_back_completely_on_failure(database):
    curriculum = build_demo_curriculum()
    duplicate = curriculum.questions[0]
    broken = dataclasses.replace(
        curriculum,
        questions=curriculum.questions + (duplicate,),
    )

    with pytest.raises(sqlite3.IntegrityError):
        seed_institution(database, broken)

    assert ConceptRepository(database).get_all() == []


def test_validate_rejects_circular_prerequisites():
    curriculum = build_demo_curriculum()
    concepts = list(curriculum.concepts)
    concepts[0] = dataclasses.replace(
        concepts[0],
        prerequisites=("long_division",),
    )

    with pytest.raises(ValueError, match="Circular"):
        validate_curriculum(dataclasses.replace(curriculum, concepts=tuple(concepts)))


def test_validate_rejects_a_concept_without_worked_examples():
    curriculum = build_demo_curriculum()
    content = tuple(
        item
        for item in curriculum.content
        if not (item.concept_id == "place_value" and item.kind == WORKED_EXAMPLE)
    )

    with pytest.raises(ValueError, match="place_value has no worked example"):
        validate_curriculum(dataclasses.replace(curriculum, content=content))


def test_seeded_answers_grade_correctly(database):
    seed_institution(database)
    service = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="seed_test",
        interactions=InteractionRepository(database),
    )

    for index, question in enumerate(QuestionRepository(database).get_all()):
        response = service.submit_answer(
            question_id=question.question_id,
            response_id=f"r{index}",
            learner_id="learner",
            submitted_answer=question.correct_answer,
            timestamp=index,
        )

        assert response.is_correct


def test_first_recommendation_on_seeded_data_is_place_value(database):
    seed_institution(database)
    service = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="seed_test",
        interactions=InteractionRepository(database),
    )
    concept_ids = [c.concept_id for c in ConceptRepository(database).get_all()]

    recommendation = service.recommend_next("new_learner", concept_ids)

    assert recommendation["recommended_concept"] == "place_value"


def test_command_line_seeds_and_then_refuses(tmp_path, capsys):
    arguments = ["--institution", "cli_school", "--database-directory", str(tmp_path)]

    assert main(arguments) == 0
    assert "Seeded cli_school" in capsys.readouterr().out

    with pytest.raises(SystemExit) as exit_info:
        main(arguments)

    assert exit_info.value.code == 1


def test_seed_keeps_the_curriculum_teaching_order(database):
    curriculum = build_demo_curriculum()
    seed_institution(database)

    topics = TopicRepository(database).get_all()
    concepts = ConceptRepository(database).get_all()

    assert [t.topic_id for t in topics] == [t.topic_id for t in curriculum.topics]
    assert [c.concept_id for c in concepts] == [
        c.concept_id for c in curriculum.concepts
    ]
    assert [c.position for c in concepts] == list(range(1, len(concepts) + 1))


def test_seeded_nerdc_maths_lists_topics_and_concepts_in_teaching_order(
    database,
):
    from pathlib import Path

    from tinsel_edu.curriculum_files import load_curriculum

    root = Path(__file__).resolve().parents[1]
    loaded = load_curriculum(root / "curricula" / "nerdc" / "jss2-mathematics")
    seed_institution(database, loaded.curriculum)

    topics = TopicRepository(database).get_by_subject("jss1_mathematics")
    first_topic = topics[0]
    concepts = ConceptRepository(database).get_by_topic(first_topic.topic_id)
    expected = [
        c.concept_id
        for c in loaded.curriculum.concepts
        if c.topic_id == first_topic.topic_id
    ]

    # JSS1 starts with whole numbers (topic file 01), not alphabetically.
    assert first_topic.topic_id == loaded.curriculum.topics[0].topic_id
    assert [c.concept_id for c in concepts] == expected
    # JSS1 concepts come before JSS2 ones in the whole list.
    all_ids = [c.concept_id for c in ConceptRepository(database).get_all()]
    assert all_ids.index("jss1_large_numbers") < all_ids.index(
        next(i for i in all_ids if i.startswith("jss2_"))
    )


def _with_content(curriculum, content):
    return dataclasses.replace(curriculum, content=tuple(content))


def test_refresh_content_updates_text_and_adds_new_items(database):
    from tinsel_edu.content import LearningContent
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)

    first = curriculum.content[0]
    changed = dataclasses.replace(first, body="A much clearer explanation.")
    extra = LearningContent(
        content_id=f"{first.concept_id}_lesson_extra",
        concept_id=first.concept_id,
        kind=LESSON,
        title="One more lesson",
        body="Another part.",
        position=1,
    )
    new = _with_content(curriculum, (changed, *curriculum.content[1:], extra))

    summary = refresh_content(database, new)

    assert (summary.updated, summary.added) == (1, 1)
    assert summary.unchanged == len(curriculum.content) - 1

    assert first.kind == LESSON
    lessons = [
        item
        for item in LearningContentRepository(database).get_by_concept(first.concept_id)
        if item.kind == LESSON
    ]
    assert [item.body for item in lessons] == [
        "A much clearer explanation.",
        "Another part.",
    ]


def test_refresh_content_keeps_learner_records(database):
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first = curriculum.content[0]

    with database.connect() as connection:
        connection.execute(
            "INSERT INTO content_completions VALUES (?, ?, ?, ?)",
            ("done_1", "learner_1", first.content_id, 1),
        )

    changed = dataclasses.replace(first, title="New title")
    refresh_content(
        database, _with_content(curriculum, (changed, *curriculum.content[1:]))
    )

    with database.connect() as connection:
        rows = connection.execute("SELECT * FROM content_completions").fetchall()

    assert len(rows) == 1
    assert refresh_content(database, curriculum).updated == 1


def test_refresh_content_needs_a_seeded_database(database):
    from tinsel_edu.seed import refresh_content

    with pytest.raises(ValueError, match="seed it first"):
        refresh_content(database, build_demo_curriculum())


def test_refresh_content_refuses_unknown_concepts(database):
    from pathlib import Path

    from tinsel_edu.curriculum_files import load_curriculum
    from tinsel_edu.seed import refresh_content

    seed_institution(database)
    root = Path(__file__).resolve().parents[1]
    loaded = load_curriculum(root / "curricula" / "nerdc" / "jss1-mathematics")

    with pytest.raises(ValueError, match="does not have"):
        refresh_content(database, loaded.curriculum)


def test_refresh_content_rolls_back_on_a_clash(database):
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first = curriculum.content[0]
    clash = dataclasses.replace(first, content_id="clash", body="Clash")
    changed = dataclasses.replace(curriculum.content[1], body="Changed first")

    with pytest.raises(ValueError, match="nothing was changed"):
        refresh_content(
            database,
            _with_content(curriculum, (changed, *curriculum.content[2:], first, clash)),
        )

    stored = LearningContentRepository(database).get(curriculum.content[1].content_id)
    assert stored.body == curriculum.content[1].body


def test_command_line_refreshes_content(tmp_path, capsys):
    arguments = ["--institution", "cli_school", "--database-directory", str(tmp_path)]
    assert main(arguments) == 0
    capsys.readouterr()

    assert main([*arguments, "--refresh-content"]) == 0
    assert "0 updated, 0 added" in capsys.readouterr().out


def test_refresh_content_updates_the_regular_text(database):
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first = curriculum.content[0]
    changed = dataclasses.replace(first, regular_body="Fewer words.")

    summary = refresh_content(
        database, _with_content(curriculum, (changed, *curriculum.content[1:]))
    )

    assert summary.updated == 1
    stored = LearningContentRepository(database).get(first.content_id)
    assert stored.regular_body == "Fewer words."


def _with_questions(curriculum, questions):
    return dataclasses.replace(curriculum, questions=tuple(questions))


def test_refresh_content_updates_questions_and_keeps_answers(database):
    from tinsel_edu.questions import Question
    from tinsel_edu.repositories import QuestionRepository
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first = curriculum.questions[0]

    with database.connect() as connection:
        connection.execute(
            "INSERT INTO responses (response_id, learner_id, question_id,"
            " submitted_answer, is_correct, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            ("answer_1", "learner_1", first.question_id, "x", 0, 1),
        )

    reworded = dataclasses.replace(first, prompt="A clearer question?")
    extra = Question(
        question_id=f"{first.concept_id}_extra",
        concept_id=first.concept_id,
        prompt="One more?",
        difficulty=0.5,
        question_type="short_answer",
        correct_answer="1",
    )
    summary = refresh_content(
        database,
        _with_questions(curriculum, (reworded, *curriculum.questions[1:], extra)),
    )

    assert (summary.questions_updated, summary.questions_added) == (1, 1)
    repository = QuestionRepository(database)
    assert repository.get(first.question_id).prompt == "A clearer question?"
    assert repository.get(extra.question_id).prompt == "One more?"

    with database.connect() as connection:
        rows = connection.execute("SELECT * FROM responses").fetchall()

    assert len(rows) == 1


def test_refresh_content_refuses_to_move_a_question(database):
    from tinsel_edu.repositories import QuestionRepository
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first, second = curriculum.questions[0], curriculum.questions[-1]
    assert first.concept_id != second.concept_id
    moved = dataclasses.replace(first, concept_id=second.concept_id, prompt="Moved")
    changed = dataclasses.replace(curriculum.content[0], body="Changed")

    with pytest.raises(ValueError, match="cannot move questions"):
        refresh_content(
            database,
            dataclasses.replace(
                curriculum,
                content=(changed, *curriculum.content[1:]),
                questions=(moved, *curriculum.questions[1:]),
            ),
        )

    # Nothing changed, the lesson text included.
    assert QuestionRepository(database).get(first.question_id).prompt == first.prompt
    stored = LearningContentRepository(database).get(changed.content_id)
    assert stored.body == curriculum.content[0].body


def test_refresh_content_updates_question_working(database):
    from tinsel_edu.repositories import QuestionRepository
    from tinsel_edu.seed import refresh_content

    curriculum = build_demo_curriculum()
    seed_institution(database, curriculum)
    first = curriculum.questions[0]
    explained = dataclasses.replace(
        first, working="1. Step one.\n\nAnswer: 400", working_regular="1. Short."
    )

    summary = refresh_content(
        database, _with_questions(curriculum, (explained, *curriculum.questions[1:]))
    )

    assert summary.questions_updated == 1
    stored = QuestionRepository(database).get(first.question_id)
    assert (stored.working, stored.working_regular) == (
        "1. Step one.\n\nAnswer: 400",
        "1. Short.",
    )
    # Lists of questions leave the working out; only ``get`` reads it.
    listed = QuestionRepository(database).get_by_concept(first.concept_id)
    assert all(item.working == "" for item in listed)


def test_older_databases_gain_the_working_columns(tmp_path):
    import sqlite3

    from tinsel_edu.database import Database

    path = tmp_path / "old_school.db"
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE questions (question_id TEXT PRIMARY KEY, concept_id TEXT, "
            "prompt TEXT, difficulty REAL, question_type TEXT, options TEXT, "
            "correct_answer TEXT)"
        )

    Database("old_school", tmp_path).initialize()

    with sqlite3.connect(path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(questions)")}

    assert {"working", "working_regular"} <= columns
