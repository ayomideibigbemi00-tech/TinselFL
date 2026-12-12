"""Recommendations stay a handful of database round trips on a full curriculum.

The dashboard was slow on the hosted server because one recommendation opened
the database file hundreds of times (once per concept and once per answered
question). These tests load all of Maths (JSS1 to SS3) and check that the
number of connections no longer grows with the curriculum or with answers, and
that the bulk lookups agree with the one-at-a-time ones they replace.
"""

from collections import Counter
from contextlib import closing
from pathlib import Path

import pytest

from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.content import WORKED_EXAMPLE, ContentCompletion
from tinsel_edu.curriculum_files import load_curricula
from tinsel_edu.database import Database
from tinsel_edu.learning_service import LearningService
from tinsel_edu.repositories import (
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
)
from tinsel_edu.seed import seed_institution

MATHS = Path(__file__).resolve().parent.parent / "curricula/nerdc/sss3-mathematics"
LEARNER = "learner_1"

# A recommendation reads concepts, subjects, questions, content, responses,
# completions and interactions a few times each. The old code needed ~380 for
# a learner with 150 answers; anything near this bound is a regression.
MAX_CONNECTIONS_PER_RECOMMENDATION = 25


class CountingDatabase(Database):
    """A database that counts how often it is opened."""

    connections = 0

    def connect(self):
        CountingDatabase.connections += 1
        return super().connect()


@pytest.fixture(scope="module")
def maths(tmp_path_factory):
    database = CountingDatabase(
        institution_id="maths_school",
        database_directory=tmp_path_factory.mktemp("maths"),
    )
    database.initialize()
    seed_institution(database, load_curricula([MATHS]).curriculum)

    return database


@pytest.fixture
def services(maths):
    questions = QuestionRepository(maths)
    content = LearningContentRepository(maths)
    completions = ContentCompletionRepository(maths)
    assessment = AssessmentService(
        questions=questions,
        responses=ResponseRepository(maths),
        school_id=maths.institution_id,
        interactions=InteractionRepository(maths),
        content=content,
        completions=completions,
    )
    learning = LearningService(
        assessment=assessment,
        concepts=ConceptRepository(maths),
        content=content,
        completions=completions,
    )

    return assessment, learning


def _answer_many(assessment, learning, count):
    """Answer ``count`` recommended questions, alternately right and wrong."""

    index = 0

    while index < count:
        activity = learning.next_activity(LEARNER, "evaluation_first")
        question = activity["question"]

        if question is None:
            # The path asks for a lesson or worked example first.
            learning.complete_content(
                LEARNER,
                activity["content"].content_id,
                f"completion_{index}_{activity['content'].content_id}",
                timestamp=1_000 + index,
            )
            continue

        answer = question.correct_answer if index % 2 == 0 else "wrong answer"
        assessment.submit_answer(
            question_id=question.question_id,
            response_id=f"response_{index}",
            learner_id=LEARNER,
            submitted_answer=answer,
            timestamp=1_000 + index,
        )
        index += 1


def test_concept_list_matches_one_at_a_time_lookups(maths):
    concepts = ConceptRepository(maths)
    every = concepts.get_all()

    assert len(every) == 214
    assert any(concept.prerequisites for concept in every)
    assert every == [concepts.get(concept.concept_id) for concept in every]


def test_bulk_question_and_example_maps_match_per_item_lookups(maths):
    questions = QuestionRepository(maths)
    content = LearningContentRepository(maths)
    concept_of = questions.concept_ids_by_question()
    examples = content.content_ids_by_concept(WORKED_EXAMPLE)

    assert concept_of == {
        question.question_id: question.concept_id for question in questions.get_all()
    }

    for concept in ConceptRepository(maths).get_all():
        per_concept = [
            item.content_id
            for item in content.get_by_concept(concept.concept_id)
            if item.kind == WORKED_EXAMPLE
        ]
        assert examples.get(concept.concept_id, []) == per_concept


def test_recommendation_connections_do_not_grow_with_answers(services):
    assessment, learning = services
    _answer_many(assessment, learning, 40)

    for class_level in ("", "jss1", "ss2"):
        before = CountingDatabase.connections
        learning.recommend(LEARNER, class_level, "mathematics")
        used = CountingDatabase.connections - before

        assert used <= MAX_CONNECTIONS_PER_RECOMMENDATION, (class_level, used)


def test_reopened_questions_still_reopen(services, maths):
    """Completing a concept's worked examples reopens its answered questions."""

    assessment, _ = services
    question = QuestionRepository(maths).get_by_concept("jss1_large_numbers")[0]
    assessment.submit_answer(
        question_id=question.question_id,
        response_id="reopen_answer",
        learner_id="learner_2",
        submitted_answer="wrong answer",
        timestamp=100,
    )

    assert question.question_id in assessment.closed_question_ids("learner_2")

    examples = LearningContentRepository(maths).content_ids_by_concept(WORKED_EXAMPLE)[
        "jss1_large_numbers"
    ]
    completions = ContentCompletionRepository(maths)

    for index, content_id in enumerate(examples):
        completions.add(
            ContentCompletion(
                completion_id=f"completion_{index}",
                learner_id="learner_2",
                content_id=content_id,
                timestamp=200,
            )
        )

    assert question.question_id not in assessment.closed_question_ids("learner_2")


def test_unknown_answered_question_still_raises(services, maths):
    """A response whose question is gone fails loudly, as before."""

    assessment, _ = services

    connection = maths.connect()
    connection.execute("PRAGMA foreign_keys = OFF")

    with closing(connection), connection:
        connection.execute(
            "INSERT INTO responses (response_id, learner_id, question_id, "
            "submitted_answer, is_correct, timestamp) "
            "VALUES ('orphan', 'learner_3', 'no_such_question', 'x', 0, 1)"
        )

    with pytest.raises(KeyError, match="no_such_question"):
        assessment.closed_question_ids("learner_3")


def test_counts_are_per_concept(maths):
    """Sanity check on the seeded data the other tests rely on."""

    concept_of = QuestionRepository(maths).concept_ids_by_question()
    per_concept = Counter(concept_of.values())

    assert len(per_concept) == 214
    assert min(per_concept.values()) >= 15


# A next activity with question templates also reads the templates and the
# concept's answered template questions: a few more round trips, still fixed.
MAX_CONNECTIONS_PER_ACTIVITY = 30


@pytest.fixture
def template_services(maths):
    from tinsel_edu.repositories import QuestionTemplateRepository

    questions = QuestionRepository(maths)
    content = LearningContentRepository(maths)
    completions = ContentCompletionRepository(maths)
    assessment = AssessmentService(
        questions=questions,
        responses=ResponseRepository(maths),
        school_id=maths.institution_id,
        interactions=InteractionRepository(maths),
        content=content,
        completions=completions,
        templates=QuestionTemplateRepository(maths),
    )
    learning = LearningService(
        assessment=assessment,
        concepts=ConceptRepository(maths),
        content=content,
        completions=completions,
    )

    return assessment, learning


def test_template_activity_connections_do_not_grow_with_answers(template_services):
    assessment, learning = template_services
    learner = "template_learner"

    def answer_on(concept_id, count):
        for index in range(count):
            question = learning.next_activity(
                learner, "evaluation_first", concept_id=concept_id
            )["question"]
            assessment.submit_answer(
                question_id=question.question_id,
                response_id=f"{learner}_{concept_id}_{index}",
                learner_id=learner,
                submitted_answer=question.correct_answer,
                timestamp=10_000 + index,
                require_open=True,
            )

    answer_on("jss1_hcf", 10)
    answer_on("jss1_lcm", 10)

    for path in ("evaluation_first", "lessons_first"):
        before = CountingDatabase.connections
        learning.next_activity(learner, path, concept_id="jss1_add_subtract_fractions")
        used = CountingDatabase.connections - before

        assert used <= MAX_CONNECTIONS_PER_ACTIVITY, (path, used)
