"""Copying Tinsel's own topics into a school, the content job queue, and
checking topics written by the generation worker."""

import tomllib
from pathlib import Path

import pytest

from tinsel_edu.content_jobs import (
    DONE,
    FAILED,
    MAX_ATTEMPTS,
    QUEUED,
    REUSED,
    RUNNING,
    STALE_AFTER_SECONDS,
    UNSUPPORTED,
    ContentJobError,
    ContentJobRepository,
    id_prefix,
)
from tinsel_edu.database import Database
from tinsel_edu.scheme_import import default_reference, read_scheme
from tinsel_edu.scheme_uploads import SchemeUploadRepository
from tinsel_edu.school_content import (
    GeneratedTopicError,
    class_bundle,
    concepts_with_prerequisites,
    install_generated_topic,
    install_topics,
    nerdc_curriculum,
    plan_upload,
    plan_waiting_uploads,
)
from tools.curriculum.tomlio import dump_topic

ROOT = Path(__file__).resolve().parents[1]
NERDC = ROOT / "curricula/nerdc"

SCHEME = """JSS 1 MATHEMATICS
FIRST TERM
Week 1: Whole numbers and place value
Week 2: Fractions: types of fractions, equivalent fractions
Week 3: Number bases: binary
Week 4: Estimation and approximation in market prices
JSS 1 BASIC SCIENCE
FIRST TERM
- Living things
"""


@pytest.fixture(scope="module")
def curriculum():
    return nerdc_curriculum()


@pytest.fixture(scope="module")
def reference():
    return default_reference()


@pytest.fixture
def database(tmp_path):
    database = Database("school_a", tmp_path)
    database.initialize()
    return database


def count(database, table):
    with database.connect() as connection:
        return connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def confirmed_upload(database, reference, text=SCHEME, training=True):
    extracted, split = read_scheme(text.encode(), "", reference)
    uploads = SchemeUploadRepository(database)
    upload = uploads.add(
        filename="scheme.txt",
        file_kind=extracted.file_kind,
        uploaded_by="head",
        training_allowed=training,
        lines=extracted.lines,
        split=split,
    )
    return uploads.confirm(upload.upload_id, "head")


# --------------------------------------------------------------------------
# Copying Tinsel's topics


def test_a_topic_brings_its_prerequisite_chain(curriculum):
    concepts = concepts_with_prerequisites(curriculum, ["jss1_fractions"])
    ids = {concept.concept_id for concept in concepts}

    assert {
        c.concept_id for c in curriculum.concepts if c.topic_id == "jss1_fractions"
    } <= ids
    for concept in concepts:
        assert set(concept.prerequisites) <= ids


def test_install_is_complete_and_safe_to_repeat(database, curriculum):
    first = install_topics(database, curriculum, ["jss1_fractions"])

    assert "jss1_fractions" in first.topics
    assert first.concepts == count(database, "concepts")
    assert first.questions == count(database, "questions") > 0
    assert first.content == count(database, "learning_content") > 0

    again = install_topics(database, curriculum, ["jss1_fractions"])

    assert again.concepts == again.questions == 0
    assert again.skipped_concepts == first.concepts
    assert again.topics == []


def test_unknown_topics_are_refused(database, curriculum):
    with pytest.raises(KeyError):
        install_topics(database, curriculum, ["no_such_topic"])


# --------------------------------------------------------------------------
# Planning a confirmed upload


def test_confirming_reuses_queues_and_flags(database, reference, curriculum):
    upload = confirmed_upload(database, reference)

    summary = plan_upload(database, upload, reference, curriculum)

    assert (summary.reused, summary.queued, summary.unsupported) == (3, 1, 1)
    jobs = ContentJobRepository(database).for_upload(upload.upload_id)
    assert [job.status for job in jobs] == [REUSED, REUSED, REUSED, QUEUED, UNSUPPORTED]
    assert jobs[0].topic_id == "jss1_whole_numbers"
    assert jobs[3].class_level == "jss1"
    assert jobs[3].training_allowed is True
    assert "Whole numbers and place value" in jobs[3].brief["other_topics"]
    assert count(database, "questions") > 0

    # Once only.
    assert plan_upload(database, upload, reference, curriculum) is None
    assert len(ContentJobRepository(database).for_upload(upload.upload_id)) == 5


def test_a_confirmed_upload_without_jobs_is_planned_later(
    database, reference, curriculum
):
    confirmed_upload(database, reference)

    assert plan_waiting_uploads(database, reference, curriculum) == 1
    assert plan_waiting_uploads(database, reference, curriculum) == 0


# --------------------------------------------------------------------------
# The queue


def queued_job(database, reference, curriculum):
    upload = confirmed_upload(database, reference)
    plan_upload(database, upload, reference, curriculum)
    return ContentJobRepository(database)


def test_claim_takes_each_job_once(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)

    job = jobs.claim()

    assert job.status == RUNNING and job.attempts == 1
    assert jobs.claim() is None
    assert jobs.oldest_waiting() is None


def test_an_offline_model_does_not_use_up_attempts(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)

    for _ in range(MAX_ATTEMPTS + 2):
        job = jobs.claim()
        assert jobs.fail(job.job_id, "offline", count_attempt=False).status == QUEUED

    assert jobs.get(job.job_id).attempts == 0


def test_content_failures_stop_after_the_last_attempt(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        job = jobs.claim()
        status = jobs.fail(job.job_id, "checks failed").status
        assert status == (FAILED if attempt == MAX_ATTEMPTS else QUEUED)

    assert jobs.claim() is None
    assert jobs.requeue_failed() == 1
    assert jobs.claim().attempts == 1


def test_a_lost_run_is_queued_again(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)
    job = jobs.claim(now=1_000)

    assert jobs.claim(now=1_000 + STALE_AFTER_SECONDS - 1) is None
    again = jobs.claim(now=1_000 + STALE_AFTER_SECONDS + 1)

    assert again.job_id == job.job_id
    assert again.attempts == 2


def test_only_running_jobs_can_finish(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)
    job = jobs.claim()
    jobs.complete(job.job_id, "topic")

    assert jobs.get(job.job_id).status == DONE
    with pytest.raises(ContentJobError):
        jobs.complete(job.job_id, "topic")
    with pytest.raises(ContentJobError):
        jobs.fail(job.job_id, "late")


def test_logs_are_kept_per_job(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)
    job = jobs.claim()
    jobs.add_log(job.job_id, 1, [{"file": "drafts.jsonl", "record": {"a": 1}}])

    assert jobs.logs(job.job_id) == [[{"file": "drafts.jsonl", "record": {"a": 1}}]]


# --------------------------------------------------------------------------
# Topics from the worker


def renamed_topic(prefix: str, source: str = "07-approximation.toml") -> str:
    """One of Tinsel's own topics with a job's IDs: content that passes every
    check, standing in for what the worker writes."""

    with (NERDC / "jss1-mathematics/topics" / source).open("rb") as handle:
        data = tomllib.load(handle)

    names = {c["id"]: prefix + c["id"].removeprefix("jss1_") for c in data["concepts"]}
    data["topic"]["id"] = prefix + "topic"

    for concept in data["concepts"]:
        concept["id"] = names[concept["id"]]
        concept["prerequisites"] = [
            names.get(p, p) for p in concept.get("prerequisites", [])
        ]

    return dump_topic(data)


def test_a_good_worker_topic_is_installed(database):
    prefix = id_prefix("jss1", "job_0123456789abcdef")
    summary = install_generated_topic(database, "jss1", prefix, renamed_topic(prefix))

    assert prefix + "topic" in summary.topics
    assert summary.questions > 0
    # Its prerequisites from Tinsel's own topics came with it.
    assert summary.concepts > len(tomllib.loads(renamed_topic(prefix))["concepts"])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda text, prefix: text.replace(prefix + "topic", "jss1_fractions"),
            "this job",
        ),
        (lambda text, prefix: "not toml [", "not readable"),
        (
            # A stated answer that its own check disproves.
            lambda text, prefix: text.replace(
                'answer = "7350"', 'answer = "7350"\ncheck = "7351"', 1
            ),
            "refused",
        ),
    ],
)
def test_bad_worker_topics_are_refused(database, change, message):
    prefix = id_prefix("jss1", "job_0123456789abcdef")

    with pytest.raises(GeneratedTopicError, match=message):
        install_generated_topic(
            database, "jss1", prefix, change(renamed_topic(prefix), prefix)
        )

    assert count(database, "concepts") == 0


def test_a_worker_topic_is_not_installed_twice(database):
    prefix = id_prefix("jss1", "job_0123456789abcdef")
    install_generated_topic(database, "jss1", prefix, renamed_topic(prefix))

    with pytest.raises(GeneratedTopicError, match="already has"):
        install_generated_topic(database, "jss1", prefix, renamed_topic(prefix))


def test_class_bundles_cover_every_class():
    for level, name in [("jss1", "jss1"), ("ss1", "sss1"), ("ss3", "sss3")]:
        assert class_bundle(level).name == f"{name}-mathematics"


def test_uploading_again_does_not_write_a_topic_twice(database, reference, curriculum):
    jobs = queued_job(database, reference, curriculum)
    first = jobs.oldest_waiting()

    # A second upload of the same scheme replaces the waiting request.
    upload = confirmed_upload(database, reference)
    plan_upload(database, upload, reference, curriculum)

    assert jobs.counts()["queued"] == 1
    assert jobs.counts()["superseded"] == 1
    assert jobs.oldest_waiting() >= first

    # Once written, a later upload reuses it instead of queueing it again.
    job = jobs.claim()
    jobs.complete(job.job_id, "jss1_xabc_topic")
    upload = confirmed_upload(database, reference)
    plan_upload(database, upload, reference, curriculum)

    latest = ContentJobRepository(database).for_upload(upload.upload_id)
    estimation = next(j for j in latest if j.title.startswith("Estimation"))
    assert estimation.status == REUSED
    assert estimation.topic_id == "jss1_xabc_topic"
    assert jobs.counts()["queued"] == 0
