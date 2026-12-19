"""The content worker: writes the topics schools are waiting for.

It runs anywhere Python runs (GitHub Actions on a schedule, or E's own PC
with Ollama) and talks to Tinsel's server only through the worker API:

1. claim a queued topic (``POST /api/v1/worker/jobs/claim``);
2. outline it into concepts, draft each concept, check every item in code,
   have a second model review the wording (``tools.generate`` pipeline);
3. send the topic file and every draft back (``.../complete``). The server
   checks the topic again itself before it goes into the school's database.

When every model is unreachable, or the free allowance is used up, the job
is handed back without counting as a failed attempt (``.../fail`` with
``retry``) and the run stops: the next run picks it up.

GitHub Actions logs are public, so this prints counts only, never curriculum
text, school names or model replies.
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field, replace
from pathlib import Path

from tinsel_edu.content_jobs import id_prefix
from tinsel_edu.curriculum_files import CurriculumFileError, load_curricula
from tinsel_edu.lesson_notes import assign_paragraphs, note_lessons
from tinsel_edu.school_content import (
    MATHEMATICS,
    GeneratedTopicError,
    class_bundle,
    subject_bundle,
    subject_id,
)
from tools.curriculum.tomlio import dump_topic

from .datalog import FILES, GenerationLog
from .outline import check_outline
from .parse import ParseError, extract_json
from .pipeline import DEFAULT_TARGETS, ConceptResult, generate_concept
from .prompts import OUTLINE_SYSTEM, PROMPT_VERSION, ConceptBrief, outline_prompt
from .review import review_topic
from .runners import Completion, ModelRunner, RunnerError

NERDC_ROOT = Path(__file__).resolve().parents[2] / "curricula" / "nerdc"
MAX_CONCEPTS = 5
CLASS_NAMES = {
    "jss1": "JSS1",
    "jss2": "JSS2",
    "jss3": "JSS3",
    "ss1": "SS1",
    "ss2": "SS2",
    "ss3": "SS3",
}
TERM_NAMES = {1: "first term", 2: "second term", 3: "third term"}
_SLUG = re.compile(r"[^a-z0-9]+")


# A school's weekly topic in subjects such as English often joins several
# strands (a speech sound and a grammar point), and models then teach the
# same idea in two concepts.
GENERAL_OUTLINE_GUIDANCE = (
    "The scheme topic may join several strands (for example a speech sound "
    "and a grammar point): give each strand its own concepts. Concepts must "
    "not overlap: never teach the same idea in two concepts."
)


class JobProblem(Exception):
    """The content did not pass Tinsel's checks (counts as an attempt)."""


# --------------------------------------------------------------------------
# Talking to the server


@dataclass
class WorkerClient:
    base_url: str
    token: str
    timeout: float = 120.0

    def _post(self, path: str, payload: dict) -> dict | None:
        request = urllib.request.Request(
            self.base_url.rstrip("/") + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"The server answered {exc.code} to {path}") from exc

        return json.loads(body) if body else None

    def claim(self) -> dict | None:
        reply = self._post("/api/v1/worker/jobs/claim", {})
        return (reply or {}).get("job")

    def complete(self, job_id: str, topic_toml: str, records: list[dict]) -> dict:
        return self._post(
            f"/api/v1/worker/jobs/{job_id}/complete",
            {"topic_toml": topic_toml, "records": records},
        )

    def fail(self, job_id: str, reason: str, records: list[dict], *, retry: bool):
        return self._post(
            f"/api/v1/worker/jobs/{job_id}/fail",
            {"reason": reason[:500], "records": records, "retry": retry},
        )


# --------------------------------------------------------------------------
# Models


class WatchedRunner:
    """Passes calls through and remembers whether the model was unreachable,
    because the review step reports such failures instead of raising them."""

    def __init__(self, runner: ModelRunner) -> None:
        self.runner = runner
        self.unreachable: str | None = None

    @property
    def name(self) -> str:
        return self.runner.name

    @property
    def model(self) -> str:
        return self.runner.model

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        try:
            return self.runner.complete(system, prompt, max_tokens=max_tokens)
        except RunnerError as exc:
            self.unreachable = str(exc)
            raise


# --------------------------------------------------------------------------
# One job


@dataclass
class JobResult:
    topic_toml: str = ""
    concepts: int = 0
    questions: int = 0
    examples: int = 0
    records: list[dict] = field(default_factory=list)
    # Set when the models could not be reached (not the content's fault).
    unreachable: str = ""
    # Set when the content failed Tinsel's checks.
    problem: str = ""


def scheme_text(job: dict) -> str:
    """What the models are told about the school's topic."""

    brief = job.get("brief") or {}
    lines = [
        f"Class: {CLASS_NAMES.get(job['class_level'], job['class_level'])}",
        f"Subject: {job['subject']}",
    ]

    if job.get("term") in TERM_NAMES:
        lines.append(f"Term: {TERM_NAMES[job['term']]}")

    lines.append(f"Scheme of work topic: {job['title']}")

    for detail in brief.get("details") or []:
        lines.append(f"- {detail}")

    others = brief.get("other_topics") or []

    if others:
        lines.append("")
        lines.append(
            "Other topics the school teaches this term (they are NOT part of "
            "this topic): " + "; ".join(others[:20])
        )

    return "\n".join(lines)


# How much of a teacher's note the outline sees, and how much of a concept's
# own stretch of it the drafting prompt sees (its lessons travel in full).
NOTE_OUTLINE_LIMIT = 8000
NOTE_CONCEPT_LIMIT = 4000

NOTE_OUTLINE_GUIDANCE = (
    "A teacher wrote a lesson note for this topic (below). It is the lesson: "
    "base the concepts on what the note teaches, in the note's order, and "
    "name them as the note does."
)


def note_paragraphs(job: dict) -> list[str]:
    """The teacher's lesson note sent with the job, if there is one."""

    note = (job.get("brief") or {}).get("note") or {}
    paragraphs = note.get("paragraphs") if isinstance(note, dict) else None
    return [p for p in paragraphs or [] if isinstance(p, str) and p.strip()]


def note_text(paragraphs: list[str], limit: int) -> str:
    text = "\n\n".join(paragraphs)
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " ..."


def outline_text(job: dict) -> str:
    """The scheme topic, and the teacher's note when there is one."""

    paragraphs = note_paragraphs(job)

    if not paragraphs:
        return scheme_text(job)

    return (
        scheme_text(job)
        + "\n\nThe teacher's lesson note for this topic:\n"
        + note_text(paragraphs, NOTE_OUTLINE_LIMIT)
    )


def teacher_lessons(job: dict, concepts: list[dict]) -> dict[str, list[dict]]:
    """Each concept's stretch of the teacher's note, as lesson cards, in the
    teacher's own words (no model). Concepts the note doesn't cover are
    missing from the result, so they get lessons written as usual."""

    paragraphs = note_paragraphs(job)

    if not paragraphs or not concepts:
        return {}

    owners = assign_paragraphs(
        paragraphs,
        [f"{c['name']} {c['name']} {c.get('description', '')}" for c in concepts],
    )
    lessons = {}

    for index, concept in enumerate(concepts):
        stretch = [
            p for p, owner in zip(paragraphs, owners, strict=True) if owner == index
        ]

        if stretch:
            lessons[concept["id"]] = note_lessons(concept["name"], stretch)

    return lessons


def concept_source(job: dict, lessons: list[dict]) -> str:
    """What a concept's drafting prompt is told: the scheme topic, and the
    teacher's lesson for this concept when there is one."""

    text = scheme_text(job)

    if lessons:
        text += (
            "\n\nThe teacher's lesson for this concept (worked examples and "
            "questions must follow it):\n"
            + note_text([lesson["body"] for lesson in lessons], NOTE_CONCEPT_LIMIT)
        )

    return text


def _slug(text: str, limit: int) -> str:
    return _SLUG.sub("_", text.lower()).strip("_")[:limit].strip("_") or "concept"


def outline_topic(
    runner: ModelRunner,
    log: GenerationLog,
    run_id: str,
    job: dict,
    *,
    subject_id: str,
    known: dict[str, str],
    max_tokens: int = 8192,
    guidance: str = "",
) -> dict:
    """One topic of 1 to ``MAX_CONCEPTS`` concepts, with IDs made unique to
    this job. Raises ``JobProblem`` when the model's outline fails the checks."""

    if note_paragraphs(job):
        guidance = f"{guidance} {NOTE_OUTLINE_GUIDANCE}".strip()

    text = (
        outline_text(job)
        + "\n\nMake exactly ONE topic for this scheme topic only, with 2 to "
        f"{MAX_CONCEPTS} concepts in teaching order."
        + (f" {guidance}" if guidance else "")
    )
    prompt = outline_prompt(text, subject_id, known)
    completion = runner.complete(OUTLINE_SYSTEM, prompt, max_tokens=max_tokens)
    draft_id = log.record_draft(
        run_id,
        concept_id="(outline)",
        round_number=1,
        system=OUTLINE_SYSTEM,
        prompt=prompt,
        completion=completion,
    )

    try:
        reply = extract_json(completion.text)
    except ParseError as exc:
        log.record_verdicts(
            draft_id, concept_id="(outline)", verdicts=[], parse_error=str(exc)
        )
        raise JobProblem(f"The outline was not valid JSON: {exc}") from exc

    checked = check_outline(reply, set(known), subject_id)
    log.record_verdicts(
        draft_id,
        concept_id="(outline)",
        verdicts=[
            {
                "kind": "outline",
                "kept": not checked.problems,
                "checks": {"outline": not checked.problems},
                "reasons": checked.problems,
                "draft": reply,
            }
        ],
    )

    if checked.problems:
        raise JobProblem(
            "The outline failed its checks: " + "; ".join(checked.problems[:3])
        )

    concepts = [c for topic in checked.topics for c in topic["concepts"]][:MAX_CONCEPTS]
    prefix = id_prefix(job["class_level"], job["job_id"])
    renamed: dict[str, str] = {}

    for concept in concepts:
        base = concept["id"].removeprefix(f"{job['class_level']}_")
        new_id = prefix + _slug(base, 63 - len(prefix))

        while new_id in renamed.values():
            new_id = new_id[:60] + f"_{len(renamed)}"

        renamed[concept["id"]] = new_id

    first = checked.topics[0]
    return {
        "topic": {
            "id": f"{prefix}topic",
            "name": job["title"][:120],
            "subject": subject_id,
            "description": str(first.get("description", ""))[:300],
            "alignment": f"School scheme of work: {job['title']}"[:200],
        },
        "concepts": [
            {
                "id": renamed[c["id"]],
                "name": str(c["name"])[:120],
                "description": str(c.get("description", ""))[:300],
                "prerequisites": [
                    renamed.get(p, p)
                    for p in c.get("prerequisites") or []
                    if p in renamed or p in known
                ],
            }
            for c in concepts
        ],
    }


def build_topic(
    job: dict,
    drafter: ModelRunner,
    reviewer: ModelRunner,
    *,
    nerdc_root: Path = NERDC_ROOT,
) -> JobResult:
    """Outline, draft, check and review one school topic. Never raises for
    model or content trouble: ``unreachable`` or ``problem`` says what went
    wrong, and ``records`` always holds every draft (training data)."""

    watched_drafter = WatchedRunner(drafter)
    watched_reviewer = WatchedRunner(reviewer)
    result = JobResult()

    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary)
        log = GenerationLog(workspace / "log")

        try:
            _build(
                job,
                watched_drafter,
                watched_reviewer,
                log,
                workspace,
                nerdc_root,
                result,
            )
        except RunnerError as exc:
            result.unreachable = str(exc)
        except JobProblem as exc:
            result.problem = str(exc)

        for runner in (watched_drafter, watched_reviewer):
            if runner.unreachable and not result.unreachable:
                result.unreachable = runner.unreachable

        if result.unreachable:
            result.topic_toml = ""

        result.records = read_log(log.root)

    return result


def _build(job, drafter, reviewer, log, workspace, nerdc_root, result) -> None:
    subject_key = (job.get("brief") or {}).get("subject_key") or MATHEMATICS

    if subject_key != MATHEMATICS:
        _build_general(job, subject_key, drafter, reviewer, log, workspace, result)
        return

    # A copy of Tinsel's bundles, so the new topic can be checked by the same
    # loader the seed uses, with its prerequisites in place.
    root = workspace / "bundles"
    shutil.copytree(nerdc_root, root)
    try:
        bundle = class_bundle(job["class_level"], root)
    except GeneratedTopicError as exc:
        raise JobProblem(str(exc)) from exc

    loaded = load_curricula([bundle])
    subject = next(
        s for s in loaded.curriculum.subjects if s.class_level == job["class_level"]
    )
    known = {c.concept_id: c.name for c in loaded.curriculum.concepts}
    source = {
        "owner": "a school (its own scheme of work)",
        "licence": "school's own",
        "training_allowed": bool(job.get("training_allowed")),
        "job_id": job["job_id"],
    }
    run_id = log.start_run(
        command="worker",
        bundle=bundle.name,
        runner=drafter.name,
        model=drafter.model,
        prompt_version=PROMPT_VERSION,
        source=source,
    )
    outline = outline_topic(
        drafter, log, run_id, job, subject_id=subject.subject_id, known=known
    )
    text = scheme_text(job)
    names = {**known, **{c["id"]: c["name"] for c in outline["concepts"]}}
    results: dict[str, ConceptResult] = {}
    from_teacher = teacher_lessons(job, outline["concepts"])

    for concept in outline["concepts"]:
        fixed = from_teacher.get(concept["id"], [])
        brief = ConceptBrief(
            concept_id=concept["id"],
            name=concept["name"],
            description=concept["description"],
            class_level=job["class_level"],
            subject=subject.name,
            topic=outline["topic"]["name"],
            alignment=outline["topic"]["alignment"],
            prerequisites=tuple(names.get(p, p) for p in concept["prerequisites"]),
            source_text=concept_source(job, fixed),
        )
        # The teacher's lessons are kept as they are; only the worked
        # examples and questions (and lessons for concepts the note doesn't
        # cover) are written.
        results[concept["id"]] = generate_concept(
            drafter,
            log,
            run_id,
            brief,
            targets=replace(DEFAULT_TARGETS, lessons=len(fixed))
            if fixed
            else DEFAULT_TARGETS,
            start=ConceptResult(concept["id"], lessons=list(fixed)) if fixed else None,
        )

    data = {
        "topic": outline["topic"],
        "concepts": [
            {
                **concept,
                "lessons": results[concept["id"]].lessons,
                "examples": results[concept["id"]].examples,
                "questions": results[concept["id"]].questions,
            }
            for concept in outline["concepts"]
        ],
    }
    path = bundle / "topics" / f"99-{outline['topic']['id']}.toml"
    path.write_text(dump_topic(data), encoding="utf-8")
    check_bundle(bundle, "the drafted topic")

    # Second model: wording, on-topic, fairness. Maths is re-checked in code.
    reviewed, _ = review_topic(
        reviewer,
        drafter,
        log,
        bundle=bundle,
        generated=path,
        source_text=text,
        source=source,
        out_dir=workspace / "reviewed",
        # The reviewer never touches lessons; with a teacher's note a concept
        # may have a single lesson, which must not start a top-up for more.
        targets=replace(DEFAULT_TARGETS, lessons=0)
        if from_teacher
        else DEFAULT_TARGETS,
    )

    if drafter.unreachable or reviewer.unreachable:
        return

    path.write_text(reviewed.read_text(encoding="utf-8"), encoding="utf-8")
    check_bundle(bundle, "the reviewed topic")

    with path.open("rb") as handle:
        final = tomllib.load(handle)

    result.topic_toml = path.read_text(encoding="utf-8")
    result.concepts = len(final["concepts"])
    result.examples = sum(len(c.get("examples", [])) for c in final["concepts"])
    result.questions = sum(len(c.get("questions", [])) for c in final["concepts"])


def _build_general(job, subject_key, drafter, reviewer, log, workspace, result):
    """A topic for a subject whose answers cannot be computed: drafted and
    checked by ``tools.generate.general`` (grounded multiple choice and
    true/false questions, a fact and fairness review, a blind answer check)."""

    from .general import (
        GENERAL_PROMPT_VERSION,
        GENERAL_REVIEW_VERSION,
        general_profile,
        write_general_concept,
    )

    try:
        bundle = subject_bundle(
            workspace / "bundles", job["class_level"], subject_key, job["subject"]
        )
    except GeneratedTopicError as exc:
        raise JobProblem(str(exc)) from exc

    subject = f"{CLASS_NAMES.get(job['class_level'], job['class_level'])} " + str(
        job["subject"]
    )
    source = {
        "owner": "a school (its own scheme of work)",
        "licence": "school's own",
        "training_allowed": bool(job.get("training_allowed")),
        "job_id": job["job_id"],
    }
    run_id = log.start_run(
        command="worker",
        bundle=bundle.name,
        runner=drafter.name,
        model=drafter.model,
        prompt_version=f"{GENERAL_PROMPT_VERSION}+{GENERAL_REVIEW_VERSION}",
        source=source,
    )
    outline = outline_topic(
        drafter,
        log,
        run_id,
        job,
        subject_id=subject_id(job["class_level"], subject_key),
        known={},
        guidance=GENERAL_OUTLINE_GUIDANCE,
    )
    names = {c["id"]: c["name"] for c in outline["concepts"]}
    profile = general_profile(str(job["subject"]), subject_key)
    concepts = []
    from_teacher = teacher_lessons(job, outline["concepts"])

    for concept in outline["concepts"]:
        fixed = from_teacher.get(concept["id"], [])
        brief = ConceptBrief(
            concept_id=concept["id"],
            name=concept["name"],
            description=concept["description"],
            class_level=job["class_level"],
            subject=subject,
            topic=outline["topic"]["name"],
            alignment=outline["topic"]["alignment"],
            prerequisites=tuple(names.get(p, p) for p in concept["prerequisites"]),
            # The teacher's lessons reach the prompt as the concept's lessons.
            source_text=scheme_text(job),
        )
        siblings = tuple(
            f"{c['name']} ({c['description']})"
            for c in outline["concepts"]
            if c["id"] != concept["id"]
        )
        written, _ = write_general_concept(
            drafter,
            reviewer,
            log,
            run_id,
            brief,
            profile,
            siblings=siblings,
            fixed_lessons=fixed,
        )
        concepts.append(
            {
                **concept,
                "lessons": written.lessons,
                "examples": written.examples,
                "questions": written.questions,
            }
        )

    path = bundle / "topics" / f"99-{outline['topic']['id']}.toml"
    path.write_text(
        dump_topic({"topic": outline["topic"], "concepts": concepts}), encoding="utf-8"
    )
    check_bundle(bundle, "the written topic")
    result.topic_toml = path.read_text(encoding="utf-8")
    result.concepts = len(concepts)
    result.examples = sum(len(c["examples"]) for c in concepts)
    result.questions = sum(len(c["questions"]) for c in concepts)


def check_bundle(bundle: Path, what: str) -> None:
    try:
        load_curricula([bundle])
    except (CurriculumFileError, ValueError) as exc:
        raise JobProblem(f"{what} failed Tinsel's checks: {str(exc)[:300]}") from exc


def read_log(root: Path) -> list[dict]:
    """Every record the log holds, tagged with its file."""

    records = []

    for name in FILES:
        path = root / name

        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    records.append({"file": name, "record": json.loads(line)})

    return records


# --------------------------------------------------------------------------
# A run


@dataclass
class RunSummary:
    claimed: int = 0
    done: int = 0
    failed: int = 0
    handed_back: int = 0
    stopped: str = ""


def run(
    client: WorkerClient,
    drafter: ModelRunner,
    reviewer: ModelRunner,
    *,
    max_jobs: int = 2,
    say=print,
) -> RunSummary:
    """Work through up to ``max_jobs`` queued topics. Prints counts only."""

    summary = RunSummary()

    while summary.claimed < max_jobs:
        job = client.claim()

        if job is None:
            summary.stopped = "nothing waiting"
            break

        summary.claimed += 1
        say(f"Job {summary.claimed}: started")

        result = build_topic(job, drafter, reviewer)

        if result.unreachable:
            client.fail(
                job["job_id"],
                f"Model unreachable: {result.unreachable}",
                result.records,
                retry=True,
            )
            summary.handed_back += 1
            summary.stopped = "models unreachable or the daily allowance is used up"
            say(f"Job {summary.claimed}: handed back (models unreachable)")
            break

        if result.problem:
            client.fail(job["job_id"], result.problem, result.records, retry=False)
            summary.failed += 1
            say(f"Job {summary.claimed}: failed Tinsel's checks")
            continue

        reply = client.complete(job["job_id"], result.topic_toml, result.records)

        if (reply or {}).get("status") == "done":
            summary.done += 1
            say(
                f"Job {summary.claimed}: done ({result.concepts} concepts, "
                f"{result.examples} worked examples, {result.questions} questions)"
            )
        else:
            summary.failed += 1
            say(f"Job {summary.claimed}: refused by the server's checks")

    return summary


def run_until(
    client: WorkerClient,
    drafter: ModelRunner,
    reviewer: ModelRunner,
    *,
    until: datetime.datetime,
    idle_minutes: float = 15.0,
    say=print,
    now=lambda: datetime.datetime.now().astimezone(),
    sleep=time.sleep,
) -> RunSummary:
    """Keep writing topics until ``until`` (local time), for a PC that works
    overnight. When nothing is waiting, the models cannot be reached or the
    server does not answer, wait ``idle_minutes`` and try again. A new topic
    is never started after ``until``; one already started is finished, so a
    run can end a little later than ``until``."""

    total = RunSummary()

    while now() < until:
        try:
            summary = run(client, drafter, reviewer, max_jobs=1, say=say)
        except (OSError, RuntimeError, ValueError) as exc:
            # The server is down or the network dropped: no job was lost
            # (an unanswered claim goes back to the queue by itself).
            say(f"The server could not be reached ({type(exc).__name__}); waiting")
            summary = RunSummary(stopped="server unreachable")

        total.claimed += summary.claimed
        total.done += summary.done
        total.failed += summary.failed
        total.handed_back += summary.handed_back

        if summary.claimed and not summary.handed_back:
            continue  # straight on to the next topic

        # Nothing waiting, models unreachable or the server down: rest.
        rest = min(idle_minutes * 60, max(0.0, (until - now()).total_seconds()))

        if rest <= 0:
            break

        say(f"Waiting {rest / 60:.0f} minutes ({summary.stopped or 'idle'})")
        sleep(rest)

    total.stopped = "reached the stop time"
    return total
