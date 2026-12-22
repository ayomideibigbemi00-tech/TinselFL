"""Learners report a question they think is wrong, unclear or shown badly.

Reports live in the institution's own database, like everything else about
its learners. A report copies what the learner saw (prompt, options, the
expected answer and their own answer, if any), so it still reads correctly
after the question is changed, and for a question made from a template that
was never stored. Staff close a report as fixed or as needing no change.

A learner has at most one open report per question: reporting it again
returns the open one instead of adding a duplicate.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import closing
from dataclasses import dataclass

from .database import Database
from .questions import Question

# Why the learner reports the question. The web app shows the wording.
REASONS = ("answer", "unclear", "display", "other")

OPEN = "open"
FIXED = "fixed"
DISMISSED = "dismissed"
CLOSED_STATUSES = (FIXED, DISMISSED)

MAX_NOTE_CHARACTERS = 500


class QuestionReportError(ValueError):
    """A report cannot be made or changed as asked."""


@dataclass(frozen=True)
class QuestionReport:
    report_id: str
    question_id: str
    template_id: str
    concept_id: str
    prompt: str
    options: tuple[str, ...]
    correct_answer: str
    submitted_answer: str
    learner_id: str
    class_level: str
    reason: str
    note: str
    status: str
    created_at: int
    closed_by: str = ""
    closed_at: int = 0


@dataclass(frozen=True)
class ReportResult:
    report: QuestionReport
    # True when the learner already had an open report for this question.
    already_open: bool


class QuestionReportRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        *,
        question: Question,
        learner_id: str,
        class_level: str,
        reason: str,
        note: str = "",
        submitted_answer: str = "",
        now: int | None = None,
    ) -> ReportResult:
        """Store a learner's report, or return their open one for the question."""

        if reason not in REASONS:
            raise QuestionReportError(f"reason must be one of: {', '.join(REASONS)}")

        if not learner_id.strip():
            raise QuestionReportError("learner_id cannot be empty")

        note = note.strip()

        if len(note) > MAX_NOTE_CHARACTERS:
            raise QuestionReportError(
                f"Keep the note under {MAX_NOTE_CHARACTERS} characters"
            )

        report = QuestionReport(
            report_id=f"report_{uuid.uuid4().hex}",
            question_id=question.question_id,
            template_id=question.template_id,
            concept_id=question.concept_id,
            prompt=question.prompt,
            options=tuple(question.options),
            correct_answer=question.correct_answer,
            submitted_answer=submitted_answer,
            learner_id=learner_id,
            class_level=class_level,
            reason=reason,
            note=note,
            status=OPEN,
            created_at=int(time.time()) if now is None else now,
        )

        with closing(self.database.connect()) as connection, connection:
            # BEGIN IMMEDIATE: two quick taps cannot both pass the check.
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT * FROM question_reports "
                "WHERE learner_id = ? AND question_id = ? AND status = ?",
                (learner_id, question.question_id, OPEN),
            ).fetchone()

            if existing is not None:
                return ReportResult(_from_row(existing), already_open=True)

            connection.execute(
                """
                INSERT INTO question_reports (
                    report_id, question_id, template_id, concept_id, prompt,
                    options, correct_answer, submitted_answer, learner_id,
                    class_level, reason, note, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.report_id,
                    report.question_id,
                    report.template_id,
                    report.concept_id,
                    report.prompt,
                    json.dumps(list(report.options)),
                    report.correct_answer,
                    report.submitted_answer,
                    report.learner_id,
                    report.class_level,
                    report.reason,
                    report.note,
                    report.status,
                    report.created_at,
                ),
            )

        return ReportResult(report, already_open=False)

    def get(self, report_id: str) -> QuestionReport:
        with closing(self.database.connect()) as connection, connection:
            row = connection.execute(
                "SELECT * FROM question_reports WHERE report_id = ?", (report_id,)
            ).fetchone()

        if row is None:
            raise KeyError(report_id)

        return _from_row(row)

    def list(
        self,
        *,
        status: str | None = OPEN,
        class_levels: tuple[str, ...] | None = None,
        limit: int = 200,
    ) -> list[QuestionReport]:
        """Reports, newest first.

        ``status`` is "open", "closed" (fixed or dismissed), a single closed
        status, or None for every status. ``class_levels`` None means every
        class; otherwise only reports from learners in those classes (a
        learner with no class is in class "").
        """

        clauses = []
        values: list[object] = []

        if status == "closed":
            clauses.append("status IN (?, ?)")
            values.extend(CLOSED_STATUSES)
        elif status is not None:
            clauses.append("status = ?")
            values.append(status)

        if class_levels is not None:
            if not class_levels:
                return []
            clauses.append(f"class_level IN ({', '.join('?' * len(class_levels))})")
            values.extend(class_levels)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        values.append(limit)

        with closing(self.database.connect()) as connection, connection:
            rows = connection.execute(
                f"SELECT * FROM question_reports {where} "
                "ORDER BY created_at DESC, report_id LIMIT ?",
                values,
            ).fetchall()

        return [_from_row(row) for row in rows]

    def close(
        self,
        report_id: str,
        *,
        outcome: str,
        closed_by: str,
        now: int | None = None,
    ) -> QuestionReport:
        """Mark an open report fixed or dismissed (no change needed)."""

        if outcome not in CLOSED_STATUSES:
            raise QuestionReportError(
                f"outcome must be one of: {', '.join(CLOSED_STATUSES)}"
            )

        with closing(self.database.connect()) as connection, connection:
            row = connection.execute(
                "SELECT status FROM question_reports WHERE report_id = ?",
                (report_id,),
            ).fetchone()

            if row is None:
                raise KeyError(report_id)

            if row["status"] != OPEN:
                raise QuestionReportError("This report is already closed")

            connection.execute(
                "UPDATE question_reports "
                "SET status = ?, closed_by = ?, closed_at = ? WHERE report_id = ?",
                (
                    outcome,
                    closed_by,
                    int(time.time()) if now is None else now,
                    report_id,
                ),
            )

        return self.get(report_id)


def _from_row(row) -> QuestionReport:
    return QuestionReport(
        report_id=row["report_id"],
        question_id=row["question_id"],
        template_id=row["template_id"],
        concept_id=row["concept_id"],
        prompt=row["prompt"],
        options=tuple(json.loads(row["options"] or "[]")),
        correct_answer=row["correct_answer"],
        submitted_answer=row["submitted_answer"],
        learner_id=row["learner_id"],
        class_level=row["class_level"],
        reason=row["reason"],
        note=row["note"],
        status=row["status"],
        created_at=row["created_at"],
        closed_by=row["closed_by"],
        closed_at=row["closed_at"],
    )
