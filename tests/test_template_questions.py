"""Questions made from templates: fresh numbers per learner, the repeat rule,
the evaluation, seeding and refreshing."""

import sqlite3
from dataclasses import replace

import pytest

from tinsel_edu.assessment_service import (
    AssessmentService,
    QuestionAlreadyAnsweredError,
    StaleQuestionError,
)
from tinsel_edu.content import ContentCompletion
from tinsel_edu.database import Database
from tinsel_edu.learning_paths import EVALUATION_FIRST
from tinsel_edu.learning_service import LearningService
from tinsel_edu.question_templates import QuestionTemplate, parse_instance_id
from tinsel_edu.repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    QuestionTemplateRepository,
    ResponseRepository,
)
from tinsel_edu.seed import build_demo_curriculum, refresh_content, seed_institution

EXAMPLES = ("multiplication_facts_example_1", "multiplication_facts_example_2")


def times_table(template_id="mf_times_t1", difficulty=0.5, **changes):
    return QuestionTemplate.from_spec(
        {
            "id": template_id,
            "concept": "multiplication_facts",
            "difficulty": difficulty,
            "type": "short_answer",
            "prompt": "What is {a} × {b}?",
            "answer": "a * b",
            "vars": {"a": "randint(2, 12)", "b": "randint(2, 12)"},
            "working": ["{a} × {b} = {answer}."],
            **changes,
        }
    )


def curriculum_with(*templates):
    return replace(build_demo_curriculum(), templates=templates)


class Clock:
    def __init__(self) -> None:
        self.now = 1000

    def tick(self) -> int:
        self.now += 10
        return self.now


@pytest.fixture
def clock():
    return Clock()


def services(database):
    assessment = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id=database.institution_id,
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
        templates=QuestionTemplateRepository(database),
    )
    learning = LearningService(
        assessment=assessment,
        concepts=ConceptRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )
    return assessment, learning


@pytest.fixture
def database(tmp_path):
    database = Database("template_test", tmp_path)
    seed_institution(database, curriculum_with(times_table()))
    return database


def template_question(assessment, learner="ana", concept="multiplication_facts"):
    return next(
        question
        for question in assessment.open_questions(learner, concept)
        if question.template_id
    )


def answer(assessment, clock, question, text=None, learner="ana"):
    return assessment.submit_answer(
        question_id=question.question_id,
        response_id=f"r{clock.tick()}",
        learner_id=learner,
        submitted_answer=text if text is not None else question.correct_answer,
        timestamp=clock.now,
        require_open=True,
    )


def complete_examples(learning, clock, learner="ana"):
    for content_id in EXAMPLES:
        learning.complete_content(learner, content_id, f"c{clock.tick()}", clock.now)


def test_seed_stores_templates_and_they_load_back(database):
    templates = QuestionTemplateRepository(database)

    assert [item.template_id for item in templates.get_all()] == ["mf_times_t1"]
    assert templates.get("mf_times_t1") == times_table()
    assert templates.get_by_concept("multiplication_facts")[0].fingerprint == (
        times_table().fingerprint
    )
    assert templates.concept_ids_by_template() == {
        "mf_times_t1": "multiplication_facts"
    }


def test_a_learner_sees_the_same_template_question_until_they_answer(database):
    assessment, _ = services(database)

    first = template_question(assessment)

    assert template_question(assessment) == first
    assert parse_instance_id(first.question_id).template_id == "mf_times_t1"


def test_learners_get_their_own_numbers(database):
    assessment, _ = services(database)
    prompts = {template_question(assessment, f"learner_{n}").prompt for n in range(12)}

    assert len(prompts) > 6


def test_answering_stores_the_question_and_grades_it(database, clock):
    assessment, _ = services(database)
    question = template_question(assessment)

    response = answer(assessment, clock, question)

    assert response.is_correct
    stored = QuestionRepository(database).get(question.question_id)
    assert stored == question
    assert stored.working.endswith(f"Answer: {question.correct_answer}")
    # The stored question is not part of the concept's fixed bank.
    assert question.question_id not in {
        item.question_id
        for item in QuestionRepository(database).get_by_concept("multiplication_facts")
    }
    assert question.question_id in {
        item.question_id
        for item in QuestionRepository(database).get_by_concept(
            "multiplication_facts", include_instances=True
        )
    }


def test_a_wrong_answer_is_marked_wrong(database, clock):
    assessment, _ = services(database)
    question = template_question(assessment)

    assert not answer(assessment, clock, question, text="-1").is_correct


def test_the_template_closes_and_reopens_with_new_numbers(database, clock):
    assessment, learning = services(database)
    first = template_question(assessment)
    answer(assessment, clock, first)

    assert "mf_times_t1" in assessment.closed_question_ids("ana")
    assert not [
        item
        for item in assessment.open_questions("ana", "multiplication_facts")
        if item.template_id
    ]

    with pytest.raises(QuestionAlreadyAnsweredError):
        answer(assessment, clock, first)

    complete_examples(learning, clock)
    second = template_question(assessment)

    assert second.question_id != first.question_id
    assert second.prompt != first.prompt

    # The old question is not the current one any more.
    with pytest.raises(StaleQuestionError):
        answer(assessment, clock, first)

    answer(assessment, clock, second)


def test_only_the_current_question_can_be_answered(database, clock):
    assessment, _ = services(database)
    current = template_question(assessment)
    other = times_table().generate(parse_instance_id(current.question_id).seed + 1)

    with pytest.raises(StaleQuestionError):
        answer(assessment, clock, other)

    # A question from an older version of the template is stale too.
    old_id = current.question_id.replace(times_table().fingerprint, "0" * 8)
    with pytest.raises(StaleQuestionError):
        answer(assessment, clock, replace(current, question_id=old_id))


def test_unknown_templates_are_not_found(database, clock):
    assessment, _ = services(database)

    with pytest.raises(KeyError):
        assessment.submit_answer(
            question_id="no_such_template@00000000.1",
            response_id="r1",
            learner_id="ana",
            submitted_answer="1",
            timestamp=1,
            require_open=True,
        )


def test_retakes_outside_the_learner_api_can_use_any_seed(database, clock):
    assessment, _ = services(database)
    question = times_table().generate(99)

    response = assessment.submit_answer(
        question_id=question.question_id,
        response_id="r1",
        learner_id="ana",
        submitted_answer=question.correct_answer,
        timestamp=clock.tick(),
    )

    assert response.is_correct


def test_templates_keep_a_concept_available_to_the_recommender(database, clock):
    assessment, _ = services(database)
    questions = QuestionRepository(database)

    for question in questions.get_by_concept("multiplication_facts"):
        answer(assessment, clock, question, text="wrong")

    # The four fixed questions are closed, but the template is open.
    result = assessment.recommend_next(
        "ana", ["multiplication_facts"], presumed_mastered=["place_value"]
    )
    assert result["recommended_concept"] == "multiplication_facts"

    answer(assessment, clock, template_question(assessment), text="wrong")

    from tinsel_edu.recommender import NoEligibleConceptError

    with pytest.raises(NoEligibleConceptError):
        assessment.recommend_next(
            "ana", ["multiplication_facts"], presumed_mastered=["place_value"]
        )


def test_practice_prefers_a_template_on_a_tie(tmp_path, clock):
    database = Database("tie_test", tmp_path)
    # mf_q2 has difficulty 0.4; so does this template.
    seed_institution(database, curriculum_with(times_table(difficulty=0.4)))
    assessment, _ = services(database)

    question = assessment.get_next_question("ana", "multiplication_facts", 0.4)

    assert question.template_id == "mf_times_t1"


def test_the_evaluation_counts_templates_and_never_repeats_one(tmp_path, clock):
    database = Database("evaluation_test", tmp_path)
    templates = [
        times_table(f"mf_times_t{number}", difficulty=difficulty)
        for number, difficulty in enumerate((0.1, 0.3, 0.5, 0.7, 0.9), start=1)
    ]
    seed_institution(database, curriculum_with(*templates))
    assessment, learning = services(database)
    seen = []

    for _ in range(9):
        activity = learning.next_activity(
            "ana", EVALUATION_FIRST, concept_id="multiplication_facts"
        )
        question = activity["question"]
        seen.append(question.template_id or question.question_id)
        answer(assessment, clock, question)

    evaluation = learning.next_activity(
        "ana", EVALUATION_FIRST, concept_id="multiplication_facts"
    )["evaluation"]

    # 4 fixed questions + 5 templates.
    assert evaluation["total"] == 9
    assert evaluation["answered"] == 9
    assert evaluation["correct"] == 9
    assert len(set(seen)) == 9
    # Easiest first, hardest last.
    assert seen[0] == "mf_times_t1"
    assert seen[-1] == "mf_times_t5"
    # The results screen can show every question, template ones included.
    assert all(item["prompt"] for item in evaluation["items"])


def test_a_broken_template_is_skipped_not_shown(tmp_path, clock, caplog):
    database = Database("broken_test", tmp_path)
    seed_institution(database, curriculum_with(times_table()))

    with database.connect() as connection:
        connection.execute(
            "UPDATE question_templates SET spec = json_set(spec, '$.where', "
            "json_array('a > 100'))"
        )

    assessment, learning = services(database)

    assert not [
        item
        for item in assessment.open_questions("ana", "multiplication_facts")
        if item.template_id
    ]
    activity = learning.next_activity(
        "ana", EVALUATION_FIRST, concept_id="multiplication_facts"
    )
    assert activity["question"].template_id == ""
    assert "is broken" in caplog.text


def test_without_templates_nothing_changes(tmp_path):
    database = Database("plain_test", tmp_path)
    seed_institution(database)
    with_templates, _ = services(database)
    without = AssessmentService(
        questions=QuestionRepository(database),
        responses=ResponseRepository(database),
        school_id="plain_test",
        interactions=InteractionRepository(database),
        content=LearningContentRepository(database),
        completions=ContentCompletionRepository(database),
    )

    for target in (0.1, 0.4, 0.6, 0.9):
        assert with_templates.get_next_question(
            "ana", "place_value", target
        ) == without.get_next_question("ana", "place_value", target)


def test_refresh_adds_updates_and_removes_templates(database):
    summary = refresh_content(
        database,
        curriculum_with(
            times_table(difficulty=0.6),
            times_table("mf_times_t2", difficulty=0.2),
        ),
    )

    assert (summary.templates_added, summary.templates_updated) == (1, 1)
    templates = QuestionTemplateRepository(database)
    assert templates.get("mf_times_t1").difficulty == 0.6

    summary = refresh_content(
        database, curriculum_with(times_table("mf_times_t2", difficulty=0.2))
    )

    assert summary.templates_removed == 1
    assert [item.template_id for item in templates.get_all()] == ["mf_times_t2"]


def test_a_refresh_keeps_answered_template_questions(database, clock):
    assessment, _ = services(database)
    question = template_question(assessment)
    answer(assessment, clock, question)

    refresh_content(database, curriculum_with(times_table(difficulty=0.6)))

    assert QuestionRepository(database).get(question.question_id) == question


def test_seeding_refuses_a_template_for_an_unknown_concept(tmp_path):
    database = Database("unknown_test", tmp_path)
    stray = QuestionTemplate.from_spec(
        {**times_table().spec, "concept": "trigonometry"}
    )

    with pytest.raises(ValueError, match="unknown concept"):
        seed_institution(database, curriculum_with(stray))


def test_seeding_refuses_a_template_that_fails_its_check(tmp_path):
    database = Database("failing_test", tmp_path)

    with pytest.raises(ValueError, match="check"):
        seed_institution(database, curriculum_with(times_table(checks=["answer == 0"])))


def test_a_concept_with_only_templates_is_valid(tmp_path):
    curriculum = build_demo_curriculum()
    curriculum = replace(
        curriculum,
        questions=tuple(
            question
            for question in curriculum.questions
            if question.concept_id != "multiplication_facts"
        ),
        templates=(times_table(),),
    )

    seed_institution(Database("only_templates", tmp_path), curriculum)


def test_older_databases_gain_the_template_column(tmp_path):
    path = tmp_path / "old_school.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE questions (
            question_id TEXT PRIMARY KEY,
            concept_id TEXT NOT NULL,
            prompt TEXT NOT NULL,
            difficulty REAL NOT NULL,
            question_type TEXT NOT NULL,
            options TEXT NOT NULL DEFAULT '[]',
            correct_answer TEXT NOT NULL DEFAULT ''
        );
        """
    )
    connection.close()

    Database("old_school", tmp_path).initialize()

    with sqlite3.connect(path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(questions)")}
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert {"template_id", "working"} <= columns
    assert "question_templates" in tables


def test_completions_reopen_by_concept(database, clock):
    """Completing another concept's examples does not reopen a template."""

    assessment, learning = services(database)
    answer(assessment, clock, template_question(assessment))
    learning.complete_content("ana", "place_value_example_1", "c1", clock.tick())
    ContentCompletionRepository(database).add(
        ContentCompletion("c2", "ana", "place_value_example_2", clock.tick())
    )

    assert "mf_times_t1" in assessment.closed_question_ids("ana")


def test_stored_templates_keep_the_order_of_their_values(tmp_path):
    """Values are worked out in order, so storing must not sort them."""

    ordered = times_table(
        "mf_ordered_t1",
        vars={"z": "randint(2, 12)", "a": "z + 1", "b": "randint(2, 5)"},
        prompt="What is {a} × {b}?",
    )
    database = Database("order_test", tmp_path)
    seed_institution(database, curriculum_with(ordered))

    stored = QuestionTemplateRepository(database).get("mf_ordered_t1")

    assert stored.fingerprint == ordered.fingerprint
    assert stored.generate(5) == ordered.generate(5)


def test_other_learners_template_questions_are_not_read(database, clock):
    """The cost of a request follows the learner's own history."""

    assessment, _ = services(database)

    for number in range(5):
        answer(
            assessment,
            clock,
            template_question(assessment, f"other_{number}"),
            learner=f"other_{number}",
        )

    mine = template_question(assessment)
    answer(assessment, clock, mine)
    answered = assessment.answered_template_questions(
        ResponseRepository(database).get_by_learner("ana")
    )

    assert [question.question_id for question in answered] == [mine.question_id]


def test_every_template_between_two_evaluation_steps_still_gets_used(tmp_path, clock):
    # 4 fixed questions + 12 templates make a ladder of 16 for 10 steps, so
    # the steps' targets are about 1.7 rungs apart and some templates sit
    # between two targets. Each must still belong to a step and be asked.
    database = Database("gap_test", tmp_path)
    templates = [
        times_table(f"mf_times_t{number}", difficulty=round(0.05 + number * 0.07, 2))
        for number in range(1, 13)
    ]
    seed_institution(database, curriculum_with(*templates))
    assessment, learning = services(database)
    seen = []

    for _ in range(10):
        question = learning.next_activity(
            "ana", EVALUATION_FIRST, concept_id="multiplication_facts"
        )["question"]
        seen.append((question.difficulty, question.template_id))
        answer(assessment, clock, question)

    # 9 of the 10 steps have a template in their stretch of the ladder (the
    # old rule, which only looked near each target, used 7).
    assert sum(1 for _, template_id in seen if template_id) == 9
    assert [difficulty for difficulty, _ in seen] == sorted(
        difficulty for difficulty, _ in seen
    )
