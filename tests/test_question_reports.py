"""Learners' reports of wrong or unclear questions, in the school database."""

import pytest

from tinsel_edu.database import Database
from tinsel_edu.question_reports import (
    MAX_NOTE_CHARACTERS,
    QuestionReportError,
    QuestionReportRepository,
)
from tinsel_edu.questions import Question


@pytest.fixture
def reports(tmp_path):
    database = Database("school_a", tmp_path)
    database.initialize()
    return QuestionReportRepository(database)


def question(question_id="q1", **changes):
    values = {
        "question_id": question_id,
        "concept_id": "fractions",
        "prompt": "What is 1/2 + 1/4?",
        "difficulty": 0.4,
        "question_type": "multiple_choice",
        "options": ("3/4", "2/6", "1/8"),
        "correct_answer": "3/4",
    }
    values.update(changes)
    return Question(**values)


def test_a_report_keeps_what_the_learner_saw(reports):
    result = reports.add(
        question=question(),
        learner_id="ada",
        class_level="jss1",
        reason="answer",
        note="  I think 3/4 is right but it was marked wrong ",
        submitted_answer="3/4",
        now=100,
    )

    assert not result.already_open
    stored = reports.get(result.report.report_id)
    assert stored.prompt == "What is 1/2 + 1/4?"
    assert stored.options == ("3/4", "2/6", "1/8")
    assert stored.correct_answer == "3/4"
    assert stored.submitted_answer == "3/4"
    assert stored.note == "I think 3/4 is right but it was marked wrong"
    assert stored.class_level == "jss1"
    assert stored.status == "open"
    assert stored.created_at == 100


def test_reporting_the_same_question_again_returns_the_open_report(reports):
    first = reports.add(
        question=question(), learner_id="ada", class_level="jss1", reason="unclear"
    )
    again = reports.add(
        question=question(), learner_id="ada", class_level="jss1", reason="display"
    )
    other_learner = reports.add(
        question=question(), learner_id="bo", class_level="jss1", reason="unclear"
    )

    assert again.already_open
    assert again.report.report_id == first.report.report_id
    assert again.report.reason == "unclear"
    assert not other_learner.already_open
    assert len(reports.list(status=None)) == 2


def test_after_a_report_is_closed_the_learner_can_report_again(reports):
    first = reports.add(
        question=question(), learner_id="ada", class_level="jss1", reason="unclear"
    )
    reports.close(first.report.report_id, outcome="dismissed", closed_by="teacher")

    again = reports.add(
        question=question(), learner_id="ada", class_level="jss1", reason="unclear"
    )

    assert not again.already_open
    assert again.report.report_id != first.report.report_id


def test_bad_reasons_and_long_notes_are_refused(reports):
    with pytest.raises(QuestionReportError):
        reports.add(
            question=question(), learner_id="ada", class_level="", reason="boring"
        )

    with pytest.raises(QuestionReportError):
        reports.add(
            question=question(),
            learner_id="ada",
            class_level="",
            reason="other",
            note="x" * (MAX_NOTE_CHARACTERS + 1),
        )

    with pytest.raises(QuestionReportError):
        reports.add(question=question(), learner_id=" ", class_level="", reason="other")

    assert reports.list(status=None) == []


def test_lists_filter_by_status_and_class_newest_first(reports):
    old = reports.add(
        question=question("q1"),
        learner_id="ada",
        class_level="jss1",
        reason="answer",
        now=10,
    ).report
    new = reports.add(
        question=question("q2"),
        learner_id="bo",
        class_level="jss2",
        reason="unclear",
        now=20,
    ).report
    unclassed = reports.add(
        question=question("q3"),
        learner_id="cy",
        class_level="",
        reason="other",
        now=30,
    ).report
    reports.close(old.report_id, outcome="fixed", closed_by="t", now=40)

    def ids(**filters):
        return [report.report_id for report in reports.list(**filters)]

    assert ids() == [unclassed.report_id, new.report_id]
    assert ids(status="closed") == [old.report_id]
    assert ids(status="fixed") == [old.report_id]
    assert ids(status=None) == [unclassed.report_id, new.report_id, old.report_id]
    assert ids(status=None, class_levels=("jss1",)) == [old.report_id]
    assert ids(class_levels=()) == []


def test_closing_records_who_and_when_and_only_once(reports):
    report = reports.add(
        question=question(), learner_id="ada", class_level="jss1", reason="answer"
    ).report

    closed = reports.close(report.report_id, outcome="fixed", closed_by="t1", now=55)

    assert (closed.status, closed.closed_by, closed.closed_at) == ("fixed", "t1", 55)

    with pytest.raises(QuestionReportError):
        reports.close(report.report_id, outcome="dismissed", closed_by="t2")

    other = reports.add(
        question=question("q9"), learner_id="ada", class_level="", reason="other"
    ).report

    with pytest.raises(QuestionReportError):
        reports.close(other.report_id, outcome="open", closed_by="t2")

    with pytest.raises(KeyError):
        reports.close("report_missing", outcome="fixed", closed_by="t1")


def test_an_existing_database_gets_the_table_on_start(tmp_path):
    database = Database("old_school", tmp_path)
    database.initialize()

    with database.connect() as connection:
        connection.execute("DROP TABLE question_reports")

    database.initialize()

    QuestionReportRepository(database).add(
        question=question(), learner_id="ada", class_level="", reason="other"
    )
