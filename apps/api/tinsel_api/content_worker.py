"""The generation worker's API, and the Tinsel admin's view of it.

The worker (GitHub Actions on a schedule, or a PC with Ollama) is not a
person and has no Clerk account: it proves itself with a long secret token
set on both sides (``TINSEL_WORKER_TOKEN``). It can only take queued topic
jobs and hand them back; whatever it sends is checked again here before it
reaches a school's database. Learners never wait on it.

Tinsel admins see counts per school (never curriculum or learner data), can
put failed jobs back in the queue, and can start a worker run at once
("Run now") when ``TINSEL_GITHUB_TOKEN`` is set.
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import urllib.error
import urllib.request
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Path
from pydantic import Field

from tinsel_api.curriculum_uploads import get_curriculum, get_reference
from tinsel_api.dependencies import CurrentAccount, get_database, get_directory
from tinsel_api.schemas import APIModel
from tinsel_edu.content_jobs import (
    ContentJob,
    ContentJobRepository,
    id_prefix,
)
from tinsel_edu.directory import ACTIVE, INDEPENDENT, SCHOOL
from tinsel_edu.lesson_notes import mark_written
from tinsel_edu.school_content import (
    GeneratedTopicError,
    install_generated_topic,
    plan_waiting_uploads,
)

MIN_TOKEN_LENGTH = 32
MAX_TOPIC_CHARACTERS = 2_000_000
MAX_RECORDS = 5_000
GITHUB_REPOSITORY = "ayomideibigbemi00-tech/TinselFL"
WORKFLOW_FILE = "content-worker.yml"

LOGGER = logging.getLogger(__name__)

JobRef = Annotated[str, Path(min_length=3, max_length=200)]

router = APIRouter(tags=["content worker"])


# --------------------------------------------------------------------------
# Worker authentication


def require_worker(authorization: Annotated[str, Header()] = "") -> None:
    expected = os.environ.get("TINSEL_WORKER_TOKEN", "").strip()

    if len(expected) < MIN_TOKEN_LENGTH:
        raise HTTPException(status_code=503, detail="The content worker is not set up")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not hmac.compare_digest(
        token.strip().encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail="Not the content worker")


Worker = Annotated[None, Depends(require_worker)]


# Schools, and Tinsel Independent (whose own schemes of work go through the
# same upload path: tinsel_edu.scheme_library).
_SERVED_KINDS = (SCHOOL, INDEPENDENT)


def _served():
    return [
        item
        for item in get_directory().list_institutions(ACTIVE)
        if item.kind in _SERVED_KINDS
    ]


def _schools() -> list[str]:
    return [item.institution_id for item in _served()]


def _split_ref(ref: str) -> tuple[str, str]:
    institution_id, _, job_id = ref.partition(".")

    if not job_id or institution_id not in _schools():
        raise HTTPException(status_code=404, detail="Not found")

    return institution_id, job_id


def _job_for_worker(institution_id: str, job: ContentJob) -> dict:
    return {
        "job_id": f"{institution_id}.{job.job_id}",
        "class_level": job.class_level,
        "subject": job.subject,
        "term": job.term,
        "title": job.title,
        "brief": job.brief,
        "training_allowed": job.training_allowed,
        "attempt": job.attempts,
    }


# --------------------------------------------------------------------------
# Worker routes


class ClaimResponse(APIModel):
    job: dict | None


class CompleteRequest(APIModel):
    topic_toml: str = Field(min_length=1, max_length=MAX_TOPIC_CHARACTERS)
    records: list[dict] = Field(default_factory=list, max_length=MAX_RECORDS)


class FailRequest(APIModel):
    reason: str = Field(default="", max_length=500)
    records: list[dict] = Field(default_factory=list, max_length=MAX_RECORDS)
    # True when the content was not at fault (models offline, allowance used
    # up): the job waits for the next run without using up an attempt.
    retry: bool = False


class JobOutcome(APIModel):
    status: str
    error: str = ""


@router.post("/api/v1/worker/jobs/claim", response_model=ClaimResponse)
def claim_job(_: Worker):
    """The longest-waiting topic of any school, or nothing."""

    waiting = []

    for institution_id in _schools():
        database = get_database(institution_id)

        # One school's broken upload must never stop the others' topics.
        try:
            plan_waiting_uploads(database, get_reference(), get_curriculum())
        except Exception:
            LOGGER.exception("Planning uploads failed for one school")

        oldest = ContentJobRepository(database).oldest_waiting()

        if oldest is not None:
            waiting.append((oldest, institution_id))

    for _, institution_id in sorted(waiting):
        job = ContentJobRepository(get_database(institution_id)).claim()

        if job is not None:
            return ClaimResponse(job=_job_for_worker(institution_id, job))

    return ClaimResponse(job=None)


@router.post("/api/v1/worker/jobs/{job_ref}/complete", response_model=JobOutcome)
def complete_job(job_ref: JobRef, request: CompleteRequest, _: Worker):
    """Check the worker's topic again and copy it into the school."""

    institution_id, job_id = _split_ref(job_ref)
    database = get_database(institution_id)
    jobs = ContentJobRepository(database)
    job = _running(jobs, job_id)
    jobs.add_log(job_id, job.attempts, request.records)

    try:
        install_generated_topic(
            database,
            job.class_level,
            id_prefix(job.class_level, job.job_id),
            request.topic_toml,
            subject_key=job.brief.get("subject_key") or "mathematics",
            subject_name=job.subject,
        )
    except GeneratedTopicError as exc:
        failed = jobs.fail(job_id, str(exc))
        return JobOutcome(status=failed.status, error=str(exc)[:500])

    topic_id = _topic_id(request.topic_toml)
    outcome = JobOutcome(status=jobs.complete(job_id, topic_id).status)
    # A teacher's note the topic was written around is now its lesson.
    mark_written(database, job, topic_id)
    return outcome


@router.post("/api/v1/worker/jobs/{job_ref}/fail", response_model=JobOutcome)
def fail_job(job_ref: JobRef, request: FailRequest, _: Worker):
    institution_id, job_id = _split_ref(job_ref)
    jobs = ContentJobRepository(get_database(institution_id))
    job = _running(jobs, job_id)

    if request.records:
        jobs.add_log(job_id, job.attempts, request.records)

    failed = jobs.fail(job_id, request.reason, count_attempt=not request.retry)
    return JobOutcome(status=failed.status)


def _running(jobs: ContentJobRepository, job_id: str) -> ContentJob:
    try:
        job = jobs.get(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc

    if job.status != "running":
        raise HTTPException(status_code=409, detail="This job is not running")

    return job


def _topic_id(topic_toml: str) -> str:
    import tomllib

    return tomllib.loads(topic_toml)["topic"]["id"]


# --------------------------------------------------------------------------
# Tinsel admin


class SchoolContentCounts(APIModel):
    institution_id: str
    name: str
    counts: dict[str, int]


class ContentJobsOverview(APIModel):
    schools: list[SchoolContentCounts]
    run_now_available: bool


class RunNowResponse(APIModel):
    started: bool
    message: str


class RequeueResponse(APIModel):
    requeued: int


def _require_platform_admin(account) -> None:
    if not account.is_platform_admin:
        raise HTTPException(status_code=403, detail="Tinsel admins only")


def _github_token() -> str:
    return os.environ.get("TINSEL_GITHUB_TOKEN", "").strip()


@router.get("/api/v1/platform/content-jobs", response_model=ContentJobsOverview)
def content_jobs_overview(account: CurrentAccount):
    _require_platform_admin(account)
    schools = []

    for item in _served():
        counts = ContentJobRepository(get_database(item.institution_id)).counts()

        if any(counts.values()):
            schools.append(
                SchoolContentCounts(
                    institution_id=item.institution_id, name=item.name, counts=counts
                )
            )

    return ContentJobsOverview(schools=schools, run_now_available=bool(_github_token()))


@router.post("/api/v1/platform/content-jobs/run", response_model=RunNowResponse)
def run_now(account: CurrentAccount):
    """Start the GitHub Actions worker now instead of waiting for its timer."""

    _require_platform_admin(account)
    token = _github_token()

    if not token:
        raise HTTPException(
            status_code=503,
            detail="Run now is not set up: TINSEL_GITHUB_TOKEN is missing on the server",
        )

    repository = os.environ.get("TINSEL_GITHUB_REPOSITORY", GITHUB_REPOSITORY)
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}/actions/workflows/"
        f"{WORKFLOW_FILE}/dispatches",
        data=json.dumps({"ref": "main"}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "tinsel-api",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20):
            pass
    except urllib.error.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub refused to start the worker ({exc.code}). Check the token.",
        ) from exc
    except OSError as exc:
        raise HTTPException(
            status_code=502, detail="GitHub could not be reached"
        ) from exc

    return RunNowResponse(
        started=True,
        message="The worker is starting. It usually begins within a minute.",
    )


@router.post(
    "/api/v1/platform/content-jobs/requeue-failed", response_model=RequeueResponse
)
def requeue_failed(account: CurrentAccount):
    """Give every failed topic in every school a fresh set of attempts."""

    _require_platform_admin(account)
    total = 0

    for institution_id in _schools():
        total += ContentJobRepository(get_database(institution_id)).requeue_failed()

    return RequeueResponse(requeued=total)
