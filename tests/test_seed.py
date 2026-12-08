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
