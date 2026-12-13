"""The work list behind a confirmed scheme of work, kept in the school's own
database.

Each topic of a confirmed upload gets one job:

* ``reused``: Tinsel already teaches it; its content was copied in at once.
* ``queued``: waiting for the generation worker.
* ``running``: claimed by a worker run.
* ``done``: written, checked and copied in (``topic_id`` says where).
* ``failed``: the worker tried ``MAX_ATTEMPTS`` times and the content never
  passed Tinsel's checks. A Tinsel admin can put it back in the queue.
* ``unsupported``: waiting to be switched on. Mathematics is queued at once;
  other subjects are queued when a Tinsel admin switches them on
  (``queue_waiting``), because the free model allowance writes only a few
  topics a day.
* ``superseded``: still waiting when a newer upload asked for the same
  topic, so only the newer job is written.

Nothing is lost when a model is offline or the free allowance runs out: the
worker hands the job back without using up an attempt, and a run that dies
half way is noticed (``STALE_AFTER_SECONDS``) and queued again.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import closing
from dataclasses import dataclass, field

from .database import Database

REUSED = "reused"
QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
UNSUPPORTED = "unsupported"
SUPERSEDED = "superseded"
STATUSES = (REUSED, QUEUED, RUNNING, DONE, FAILED, UNSUPPORTED, SUPERSEDED)

MAX_ATTEMPTS = 3
# A claimed job with no answer after this long is assumed lost (a GitHub run
# can last at most 6 hours, ours far less) and goes back in the queue.
STALE_AFTER_SECONDS = 3 * 60 * 60


@dataclass
class ContentJob:
    job_id: str
    upload_id: str
    section_index: int
    topic_index: int
    class_level: str
    subject: str
    term: int
    title: str
    status: str
    brief: dict = field(default_factory=dict)
    attempts: int = 0
    last_error: str = ""
    topic_id: str = ""
    training_allowed: bool = False
    created_at: int = 0
    claimed_at: int = 0
    finished_at: int = 0


class ContentJobError(ValueError):
    """A job is not in a state that allows the change."""


class ContentJobRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add_many(self, jobs: list[ContentJob]) -> None:
        now = int(time.time())

        with closing(self.database.connect()) as connection, connection:
            for job in jobs:
                connection.execute(
                    """
                    INSERT INTO content_jobs (
                        job_id, upload_id, section_index, topic_index,
                        class_level, subject, term, title, brief, status,
                        topic_id, training_allowed, created_at, finished_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job.job_id or new_job_id(),
                        job.upload_id,
                        job.section_index,
                        job.topic_index,
                        job.class_level,
                        job.subject,
                        job.term,
                        job.title,
                        json.dumps(job.brief),
                        job.status,
                        job.topic_id,
                        int(job.training_allowed),
                        job.created_at or now,
                        now if job.status in (REUSED, UNSUPPORTED) else 0,
                    ),
                )

    def get(self, job_id: str) -> ContentJob:
        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT * FROM content_jobs WHERE job_id = ?", (job_id,)
            ).fetchone()

        if row is None:
            raise KeyError(job_id)

        return _from_row(row)

    def for_upload(self, upload_id: str) -> list[ContentJob]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM content_jobs WHERE upload_id = ? "
                "ORDER BY section_index, topic_index",
                (upload_id,),
            ).fetchall()

        return [_from_row(row) for row in rows]

    def all(self) -> list[ContentJob]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM content_jobs ORDER BY created_at, job_id"
            ).fetchall()

        return [_from_row(row) for row in rows]

    def supersede(self, job_ids: list[str]) -> None:
        """Retire queued jobs that a newer upload repeats."""

        with closing(self.database.connect()) as connection, connection:
            for job_id in job_ids:
                connection.execute(
                    "UPDATE content_jobs SET status = ?, finished_at = ? "
                    "WHERE job_id = ? AND status = ?",
                    (SUPERSEDED, int(time.time()), job_id, QUEUED),
                )

    def counts(self) -> dict[str, int]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT status, COUNT(*) FROM content_jobs GROUP BY status"
            ).fetchall()

        found = {row[0]: row[1] for row in rows}
        return {status: found.get(status, 0) for status in STATUSES}

    def oldest_waiting(self, now: int | None = None) -> int | None:
        """When the longest-waiting job joined the queue (lost runs count as
        waiting), or None when nothing waits."""

        now = int(time.time()) if now is None else now

        with closing(self.database.connect()) as connection:
            row = connection.execute(
                "SELECT MIN(created_at) FROM content_jobs WHERE status = ? "
                "OR (status = ? AND claimed_at < ?)",
                (QUEUED, RUNNING, now - STALE_AFTER_SECONDS),
            ).fetchone()

        return row[0]

    def claim(self, now: int | None = None) -> ContentJob | None:
        """Take the oldest queued job, or None when there is nothing to do.
        Lost runs are put back first."""

        now = int(time.time()) if now is None else now

        with closing(self.database.connect()) as connection:
            with connection:
                connection.execute(
                    "UPDATE content_jobs SET status = ?, last_error = ? "
                    "WHERE status = ? AND claimed_at < ?",
                    (
                        QUEUED,
                        "The last run stopped without an answer.",
                        RUNNING,
                        now - STALE_AFTER_SECONDS,
                    ),
                )

            # Two runs could pick the same row; the status guard lets only
            # one of them have it, and the other tries the next row.
            for _ in range(5):
                row = connection.execute(
                    "SELECT job_id FROM content_jobs WHERE status = ? "
                    "ORDER BY created_at, upload_id, section_index, topic_index, "
                    "job_id LIMIT 1",
                    (QUEUED,),
                ).fetchone()

                if row is None:
                    return None

                with connection:
                    changed = connection.execute(
                        "UPDATE content_jobs SET status = ?, claimed_at = ?, "
                        "attempts = attempts + 1 WHERE job_id = ? AND status = ?",
                        (RUNNING, now, row[0], QUEUED),
                    ).rowcount

                if changed == 1:
                    return self.get(row[0])

        return None

    def complete(self, job_id: str, topic_id: str) -> ContentJob:
        return self._finish(job_id, DONE, topic_id=topic_id)

    def fail(
        self, job_id: str, error: str, *, count_attempt: bool = True
    ) -> ContentJob:
        """Hand a job back. ``count_attempt=False`` is for failures that are
        not the content's fault (a model offline, the free allowance used up):
        the job simply waits for the next run."""

        job = self.get(job_id)

        if job.status != RUNNING:
            raise ContentJobError(f"Job {job_id} is not running.")

        attempts = job.attempts if count_attempt else max(0, job.attempts - 1)
        status = FAILED if count_attempt and attempts >= MAX_ATTEMPTS else QUEUED
        return self._finish(job_id, status, error=error[:500], attempts=attempts)

    def queue_waiting(
        self,
        subject_keys: set[str],
        class_levels: set[str] | None = None,
        *,
        dry_run: bool = False,
    ) -> list[ContentJob]:
        """Queue the ``unsupported`` jobs of ``subject_keys`` (only
        ``class_levels`` when given) for the worker. They join the back of
        the queue, in the scheme's own topic order. Returns the jobs."""

        chosen = [
            job
            for job in self.all()
            if job.status == UNSUPPORTED
            and job.brief.get("subject_key") in subject_keys
            and job.class_level
            and (not class_levels or job.class_level in class_levels)
        ]

        if dry_run or not chosen:
            return chosen

        now = int(time.time())

        with closing(self.database.connect()) as connection, connection:
            for job in chosen:
                connection.execute(
                    "UPDATE content_jobs SET status = ?, created_at = ?, "
                    "finished_at = 0 WHERE job_id = ? AND status = ?",
                    (QUEUED, now, job.job_id, UNSUPPORTED),
                )

        return chosen

    def requeue_failed(self) -> int:
        """Give every failed job a fresh set of attempts."""

        with closing(self.database.connect()) as connection, connection:
            return connection.execute(
                "UPDATE content_jobs SET status = ?, attempts = 0, finished_at = 0 "
                "WHERE status = ?",
                (QUEUED, FAILED),
            ).rowcount

    def add_log(self, job_id: str, attempt: int, records: list[dict]) -> None:
        with closing(self.database.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO content_job_logs (log_id, job_id, attempt, records, "
                "created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    f"log_{uuid.uuid4().hex}",
                    job_id,
                    attempt,
                    json.dumps(records),
                    int(time.time()),
                ),
            )

    def logs(self, job_id: str) -> list[list[dict]]:
        with closing(self.database.connect()) as connection:
            rows = connection.execute(
                "SELECT records FROM content_job_logs WHERE job_id = ? "
                "ORDER BY created_at, log_id",
                (job_id,),
            ).fetchall()

        return [json.loads(row[0]) for row in rows]

    def _finish(
        self,
        job_id: str,
        status: str,
        *,
        topic_id: str = "",
        error: str = "",
        attempts: int | None = None,
    ) -> ContentJob:
        now = int(time.time())

        with closing(self.database.connect()) as connection, connection:
            changed = connection.execute(
                "UPDATE content_jobs SET status = ?, topic_id = ?, last_error = ?, "
                "attempts = COALESCE(?, attempts), finished_at = ? "
                "WHERE job_id = ? AND status = ?",
                (
                    status,
                    topic_id,
                    error,
                    attempts,
                    now if status in (DONE, FAILED) else 0,
                    job_id,
                    RUNNING,
                ),
            ).rowcount

        if changed != 1:
            raise ContentJobError(f"Job {job_id} is not running.")

        return self.get(job_id)


def topic_key(class_level: str, subject_key: str, title: str) -> tuple[str, str, str]:
    """Two jobs with the same key ask for the same topic."""

    words = "".join(ch if ch.isalnum() else " " for ch in title.lower()).split()
    return class_level, subject_key, " ".join(words)


def id_prefix(class_level: str, job_id: str) -> str:
    """How every ID a job's topic introduces starts, e.g. ``jss1_x1a2b3c4d_``:
    unique to the job, so its content can never clash with Tinsel's own
    topics or another job's."""

    tag = "".join(ch for ch in job_id.lower() if ch.isascii() and ch.isalnum())
    return f"{class_level}_x{tag[-8:]}_"


def new_job_id() -> str:
    return f"job_{uuid.uuid4().hex}"


def _from_row(row) -> ContentJob:
    return ContentJob(
        job_id=row["job_id"],
        upload_id=row["upload_id"],
        section_index=row["section_index"],
        topic_index=row["topic_index"],
        class_level=row["class_level"],
        subject=row["subject"],
        term=row["term"],
        title=row["title"],
        status=row["status"],
        brief=json.loads(row["brief"]),
        attempts=row["attempts"],
        last_error=row["last_error"],
        topic_id=row["topic_id"],
        training_allowed=bool(row["training_allowed"]),
        created_at=row["created_at"],
        claimed_at=row["claimed_at"],
        finished_at=row["finished_at"],
    )
