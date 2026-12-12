"""Every question's step-by-step working, shown after the learner answers."""

import tomllib
from pathlib import Path

import pytest

from tinsel_edu.curriculum_files import load_curricula

ROOT = Path(__file__).resolve().parents[1]
BUNDLES = ROOT / "curricula" / "nerdc"

# Classes whose every question has its working written. Add each class as it
# is finished.
COMPLETE = ["jss1", "jss2", "jss3", "sss1", "sss2", "sss3"]

# Classes whose generated questions all have working (hand-written ones may
# still be missing).
GENERATED_COMPLETE = ["jss1", "jss2", "jss3", "sss1", "sss2", "sss3"]


@pytest.fixture(scope="module")
def questions():
    curriculum = load_curricula([BUNDLES / "sss3-mathematics"]).curriculum
    return curriculum.questions


def _class_of(question) -> str:
    return question.concept_id.split("_", 1)[0]


def test_every_question_in_finished_classes_has_working(questions):
    missing = [
        question.question_id
        for question in questions
        if _class_of(question) in COMPLETE and not question.working
    ]

    assert missing == []


def test_generated_questions_have_working():
    missing = []

    for name in GENERATED_COMPLETE:
        for path in sorted((BUNDLES / f"{name}-mathematics" / "topics").glob("*.toml")):
            topic = tomllib.loads(path.read_text(encoding="utf-8"))
            missing += [
                entry["prompt"]
                for concept in topic.get("concepts", [])
                for entry in concept.get("questions", [])
                if entry.get("generated") and not entry.get("working")
            ]

    assert missing == []


def test_working_ends_with_the_stored_answer(questions):
    wrong = [
        question.question_id
        for question in questions
        for text in (question.working, question.working_regular)
        if text and not text.rstrip().endswith(f"Answer: {question.correct_answer}")
    ]

    assert wrong == []


def test_working_never_just_repeats_the_answer(questions):
    bare = [
        question.question_id
        for question in questions
        if question.working and question.working.lstrip().startswith("Answer:")
    ]

    assert bare == []
