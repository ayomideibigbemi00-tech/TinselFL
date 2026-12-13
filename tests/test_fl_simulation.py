"""Tests for simulated schools, evaluation and the experiment report."""

from collections import Counter
from pathlib import Path

import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.questions import Question
from tinsel_fl.evaluation import (
    AUTHORED,
    CENTRALISED,
    FEDERATED,
    LOCAL,
    evaluate,
    responses_from,
)
from tinsel_fl.experiment import main, render, run
from tinsel_fl.simulation import SchoolSpec, SimulationConfig, simulate

REPO = Path(__file__).resolve().parents[1]
JSS1_MATHS = REPO / "curricula" / "nerdc" / "jss1-mathematics"


def _curriculum():
    concepts = [
        Concept("a", "Counting", "maths", "numbers", position=1),
        Concept("b", "Adding", "maths", "numbers", prerequisites=("a",), position=2),
        Concept("c", "Taking away", "maths", "numbers", prerequisites=("b",)),
    ]
    questions = [
        Question(
            question_id=f"{concept.concept_id}-{n:02d}",
            concept_id=concept.concept_id,
            prompt=f"Question {n}",
            difficulty=n / 10,
            question_type="short_answer",
            correct_answer="1",
        )
        for concept in concepts
        for n in range(1, 10)
    ]
    return concepts, questions


SMALL = SimulationConfig(
    schools=(SchoolSpec("small", 6, -0.3), SchoolSpec("large", 30, 0.4)),
    answers_per_learner=12,
)


def test_simulation_is_reproducible():
    concepts, questions = _curriculum()

    first = simulate(concepts, questions, SMALL)
    second = simulate(concepts, questions, SMALL)

    assert first.true_logits == second.true_logits
    assert [s.interactions for s in first.schools] == [
        s.interactions for s in second.schools
    ]


def test_simulated_answers_follow_the_engine_rules():
    concepts, questions = _curriculum()
    authored = {q.question_id: q.difficulty for q in questions}

    world = simulate(concepts, questions, SMALL)

    for school in world.schools:
        per_learner = Counter(row.learner_id for row in school.interactions)
        assert len(per_learner) == school.spec.learners
        assert max(per_learner.values()) <= SMALL.answers_per_learner

        for row in school.interactions:
            assert row.school_id == school.spec.school_id
            # The live system records the authored difficulty.
            assert row.difficulty == authored[row.question_id]

        # No learner answers the same question twice.
        pairs = [(row.learner_id, row.question_id) for row in school.interactions]
        assert len(pairs) == len(set(pairs))

        # True mastery is known for exactly the concepts each learner tried.
        tried = {(row.learner_id, row.concept_id) for row in school.interactions}
        assert set(school.true_mastery) == tried


def test_first_answers_respect_prerequisites():
    concepts, questions = _curriculum()

    world = simulate(concepts, questions, SMALL)

    for school in world.schools:
        firsts = {}
        for row in school.interactions:
            firsts.setdefault(row.learner_id, row.concept_id)
        # With no history, the recommender starts every learner on "a".
        assert set(firsts.values()) == {"a"}


def test_template_questions_are_left_out():
    concepts, questions = _curriculum()
    template = Question(
        question_id="a-template",
        concept_id="a",
        prompt="Fresh numbers",
        difficulty=0.5,
        question_type="short_answer",
        correct_answer="1",
        template_id="t1",
    )

    world = simulate(concepts, [*questions, template], SMALL)

    assert "a-template" not in world.true_logits


def test_perfect_authors_leave_nothing_to_fix():
    concepts, questions = _curriculum()
    config = SimulationConfig(
        schools=SMALL.schools,
        answers_per_learner=12,
        authoring_error_sd=0.0,
        mislabelled_share=0.0,
    )

    reports = evaluate(simulate(concepts, questions, config))

    for report in reports:
        authored = report.scores[AUTHORED]
        assert authored.difficulty_error == pytest.approx(0.0)
        assert authored.mislabel_recall is None
        assert authored.mislabel_precision is None


def test_evaluation_scores_every_approach_for_every_school():
    concepts, questions = _curriculum()

    reports = evaluate(simulate(concepts, questions, SMALL))

    assert [report.school_id for report in reports] == ["small", "large"]

    for report in reports:
        assert set(report.scores) == {AUTHORED, LOCAL, CENTRALISED, FEDERATED}
        assert report.answers > 0
        for score in report.scores.values():
            assert 0.0 <= score.difficulty_error <= 1.0
            assert 0.0 <= score.mastery_error <= 1.0
            assert 0.0 <= score.mastered_agreement <= 1.0
        # Authored difficulty never moves, so it never flags a question.
        assert report.scores[AUTHORED].mislabel_recall in (None, 0.0)


def test_pooled_learners_keep_their_school():
    concepts, questions = _curriculum()
    world = simulate(concepts, questions, SMALL)

    pooled = [row for school in world.schools for row in school.interactions]
    keys = {response.learner_key for response in responses_from(pooled)}

    assert all(key.startswith(("small/", "large/")) for key in keys)


def test_simulation_rejects_bad_config():
    with pytest.raises(ValueError):
        SimulationConfig(schools=())

    with pytest.raises(ValueError):
        SimulationConfig(schools=(SchoolSpec("x", 1, 0), SchoolSpec("x", 2, 0)))

    with pytest.raises(ValueError):
        SimulationConfig(answers_per_learner=0)

    with pytest.raises(ValueError):
        SchoolSpec("x", 0, 0.0)

    with pytest.raises(ValueError):
        simulate([], [])


def test_experiment_runs_on_the_jss1_maths_curriculum():
    config = SimulationConfig(
        schools=(SchoolSpec("one", 3, 0.0), SchoolSpec("two", 4, 0.5)),
        answers_per_learner=8,
    )

    runs = run(JSS1_MATHS, seeds=[1, 2], config=config, min_answers=1)
    report = render(runs, [1, 2], min_answers=1)

    assert len(runs) == 2
    assert "## Difficulty error" in report
    assert "| one | 3 |" in report
    assert "Centralised" in report
    assert "Federated" in report
    assert "No raw answers are shared." in report


@pytest.mark.parametrize(
    "arguments",
    [["--seeds", "0"], ["--min-answers", "0"], ["--noise-sd", "-1"]],
)
def test_experiment_rejects_bad_arguments(arguments):
    with pytest.raises(SystemExit):
        main(arguments)


def test_core_engine_and_api_never_import_the_fl_layer():
    """Federated learning stays a separate layer on top of the engine."""

    for folder in (REPO / "src" / "tinsel_edu", REPO / "apps" / "api"):
        for path in folder.rglob("*.py"):
            assert "tinsel_fl" not in path.read_text(encoding="utf-8"), path
