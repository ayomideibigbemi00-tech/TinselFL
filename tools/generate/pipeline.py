"""Draft, verify and assemble content for one concept or one topic."""

from __future__ import annotations

import shutil
import tempfile
import tomllib
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from tinsel_edu.curriculum_files import CurriculumFileError, load_curriculum
from tools.curriculum.qlib import prompt_key
from tools.curriculum.tomlio import dump_topic

from .datalog import GenerationLog
from .parse import ParseError, extract_json
from .prompts import SYSTEM, ConceptBrief, concept_prompt
from .runners import ModelRunner, RunnerError, Usage, estimate_neurons
from .verify import (
    Verdict,
    question_key,
    verify_example,
    verify_lesson,
    verify_question,
)

SOURCE_LIMIT = 4000  # characters of source curriculum text sent per concept


@dataclass(frozen=True)
class Targets:
    lessons: int = 2
    examples: int = 10
    questions: int = 18  # stored per concept; the standard asks for 15 to 20
    extra: int = 3  # asked for on top of a shortfall, to cover rejections


DEFAULT_TARGETS = Targets()


@dataclass(frozen=True)
class Profile:
    """How one kind of subject is drafted and checked: the prompts, and the
    code that decides which drafts are kept. Maths computes its answers;
    other subjects use ``tools.generate.general``."""

    system: str
    prompt: Callable[..., str]
    verify_lesson: Callable[[dict], Verdict]
    verify_example: Callable[[dict], Verdict]
    # (draft, keys of questions already kept, the concept's lessons)
    verify_question: Callable[[dict, set[str], list[dict]], Verdict]


def _maths_prompt(brief, *, existing_lessons=None, **kwargs) -> str:
    return concept_prompt(brief, **kwargs)


MATHS = Profile(
    system=SYSTEM,
    prompt=_maths_prompt,
    verify_lesson=verify_lesson,
    verify_example=verify_example,
    verify_question=lambda draft, seen, lessons: verify_question(draft, seen),
)


@dataclass
class ConceptResult:
    concept_id: str
    lessons: list[dict] = field(default_factory=list)
    examples: list[dict] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)
    drafted: Counter = field(default_factory=Counter)
    rejected: Counter = field(default_factory=Counter)
    failed_checks: Counter = field(default_factory=Counter)
    parse_failures: int = 0
    rounds: int = 0
    usage: Usage = field(default_factory=Usage)
    seconds: float = 0.0
    neurons: float = 0.0
    model: str = ""

    def complete(self, targets: Targets) -> bool:
        return (
            len(self.lessons) >= targets.lessons
            and len(self.examples) >= targets.examples
            and len(self.questions) >= targets.questions
        )


def _items(reply: dict, key: str) -> list[dict]:
    value = reply.get(key)
    return (
        [item for item in value if isinstance(item, dict)]
        if isinstance(value, list)
        else []
    )


def _drop_repeated_examples(verdicts: list[Verdict], kept: list[dict]) -> None:
    """Two worked examples with the same opening question are one too many."""

    seen = {prompt_key(e["body"].splitlines()[0]) for e in kept}

    for verdict in verdicts:
        if verdict.kind != "example" or not verdict.kept:
            continue

        key = prompt_key(verdict.stored["body"].splitlines()[0])

        if key in seen:
            verdict.stored = None
            verdict.fail("duplicate", "another worked example asks the same question")
        else:
            seen.add(key)
            verdict.passed("duplicate")


def generate_concept(
    runner: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    *,
    targets: Targets = DEFAULT_TARGETS,
    avoid: list[str] | None = None,
    max_rounds: int = 3,
    max_tokens: int = 16384,
    start: ConceptResult | None = None,
    profile: Profile = MATHS,
) -> ConceptResult:
    """Ask the model for a concept's content, keep only what passes every
    check, and ask again for any shortfall, up to ``max_rounds`` times.
    ``start`` tops up content a concept already has."""

    result = start or ConceptResult(brief.concept_id)
    seen = {question_key(prompt) for prompt in avoid or []}
    seen |= {question_key(q["prompt"], q.get("options", ())) for q in result.questions}
    feedback: list[str] = []

    for round_number in range(1, max_rounds + 1):
        need_lessons = max(0, targets.lessons - len(result.lessons))
        need_examples = max(0, targets.examples - len(result.examples))
        need_questions = max(0, targets.questions - len(result.questions))

        if not (need_lessons or need_examples or need_questions):
            break

        prompt = profile.prompt(
            brief,
            lessons=need_lessons,
            examples=need_examples + targets.extra if need_examples else 0,
            questions=need_questions + targets.extra if need_questions else 0,
            avoid=(avoid or []) + [q["prompt"] for q in result.questions],
            feedback=feedback,
            existing_lessons=result.lessons,
        )
        completion = runner.complete(profile.system, prompt, max_tokens=max_tokens)
        # Saved before it is even parsed, so no draft is ever lost.
        draft_id = log.record_draft(
            run_id,
            concept_id=brief.concept_id,
            round_number=round_number,
            system=profile.system,
            prompt=prompt,
            completion=completion,
        )
        result.rounds = round_number
        result.usage = result.usage + completion.usage
        result.seconds += completion.seconds
        result.model = completion.model
        result.neurons += (
            completion.neurons
            if completion.neurons is not None
            else estimate_neurons(completion.model, completion.usage)
        )

        try:
            reply = extract_json(completion.text)
        except ParseError as exc:
            result.parse_failures += 1
            feedback.append(f"the reply was not valid JSON ({exc})")
            log.record_verdicts(
                draft_id, concept_id=brief.concept_id, verdicts=[], parse_error=str(exc)
            )
            continue

        verdicts: list[Verdict] = [
            profile.verify_lesson(d) for d in _items(reply, "lessons")[:need_lessons]
        ]
        # Questions may quote the lessons, including the ones just written.
        lessons = result.lessons + [v.stored for v in verdicts if v.kept]
        # Only the kinds that were asked for, so a top-up never pushes out
        # content the concept already has.
        if need_examples:
            verdicts += [profile.verify_example(d) for d in _items(reply, "examples")]
            _drop_repeated_examples(verdicts, result.examples)

        if need_questions:
            verdicts += [
                profile.verify_question(d, seen, lessons)
                for d in _items(reply, "questions")
            ]
        log.record_verdicts(
            draft_id,
            concept_id=brief.concept_id,
            verdicts=[verdict.as_log() for verdict in verdicts],
        )

        for verdict in verdicts:
            result.drafted[verdict.kind] += 1

            if verdict.kept:
                {
                    "lesson": result.lessons,
                    "example": result.examples,
                    "question": result.questions,
                }[verdict.kind].append(verdict.stored)
                continue

            result.rejected[verdict.kind] += 1

            for check, ok in verdict.checks.items():
                if not ok:
                    result.failed_checks[check] += 1

            feedback.extend(r for r in verdict.reasons if r not in feedback)

    result.examples = sorted(result.examples, key=lambda e: e["difficulty"])[
        : targets.examples
    ]
    result.questions = sorted(result.questions, key=lambda q: q["difficulty"])[
        : targets.questions
    ]
    return result


# ---------------------------------------------------------------------------
# Topics inside an existing bundle


@dataclass(frozen=True)
class TopicFile:
    path: Path
    data: dict


def find_topic(bundle: Path, topic_id: str) -> TopicFile:
    for path in sorted((bundle / "topics").glob("*.toml")):
        with path.open("rb") as handle:
            data = tomllib.load(handle)

        if data.get("topic", {}).get("id") == topic_id:
            return TopicFile(path, data)

    raise CurriculumFileError(f"No topic {topic_id!r} in {bundle}")


def concept_briefs(
    bundle: Path, topic: TopicFile, source_text: str, concept_ids: list[str] | None
) -> list[ConceptBrief]:
    loaded = load_curriculum(bundle)
    names = {c.concept_id: c.name for c in loaded.curriculum.concepts}
    topic_table = topic.data["topic"]
    subject = next(
        s for s in loaded.curriculum.subjects if s.subject_id == topic_table["subject"]
    )
    briefs = []

    for concept in topic.data.get("concepts", []):
        if concept_ids and concept["id"] not in concept_ids:
            continue

        briefs.append(
            ConceptBrief(
                concept_id=concept["id"],
                name=concept["name"],
                description=concept.get("description", ""),
                class_level=subject.class_level,
                subject=subject.name,
                topic=topic_table["name"],
                alignment=concept.get("alignment", topic_table.get("alignment", "")),
                prerequisites=tuple(
                    names.get(p, p) for p in concept.get("prerequisites", [])
                ),
                source_text=source_text[:SOURCE_LIMIT],
            )
        )

    if concept_ids:
        missing = set(concept_ids) - {b.concept_id for b in briefs}

        if missing:
            raise CurriculumFileError(f"Not in this topic: {sorted(missing)}")

    return briefs


def assemble_topic(topic: TopicFile, results: dict[str, ConceptResult]) -> dict:
    """The topic with generated content in place of the concepts that were
    generated. Other concepts are copied unchanged."""

    concepts = []

    for concept in topic.data.get("concepts", []):
        result = results.get(concept["id"])

        if result is None:
            concepts.append(concept)
            continue

        scalars = {
            k: v
            for k, v in concept.items()
            if k not in ("lessons", "examples", "questions")
        }
        concepts.append(
            {
                **scalars,
                "lessons": result.lessons,
                "examples": result.examples,
                "questions": result.questions,
            }
        )

    return {"topic": topic.data["topic"], "concepts": concepts}


def validate_in_bundle(bundle: Path, topic: TopicFile, text: str) -> str | None:
    """Load the whole bundle with the generated topic swapped in, using the
    same loader the seed uses (standards, references, answer checks).
    Returns the error, or None when it loads."""

    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)

        # Copy the bundle and its siblings so ``requires`` still resolves.
        for sibling in bundle.parent.iterdir():
            if (sibling / "curriculum.toml").exists():
                shutil.copytree(sibling, root / sibling.name)

        (root / bundle.name / "topics" / topic.path.name).write_text(
            text, encoding="utf-8"
        )

        try:
            load_curriculum(root / bundle.name)
        except (CurriculumFileError, ValueError) as exc:
            return str(exc)

    return None


def generate_topic(
    runner: ModelRunner,
    log: GenerationLog,
    *,
    bundle: Path,
    topic_id: str,
    source_text: str,
    source: dict,
    out_dir: Path,
    concept_ids: list[str] | None = None,
    targets: Targets = DEFAULT_TARGETS,
    max_rounds: int = 3,
) -> tuple[Path, str]:
    """Generate a topic into ``out_dir`` (never into ``curricula/``) and
    write a report beside it. Returns the topic file path and the report."""

    from .prompts import PROMPT_VERSION
    from .report import topic_report

    topic = find_topic(bundle, topic_id)
    briefs = concept_briefs(bundle, topic, source_text, concept_ids)
    run_id = log.start_run(
        command=f"topic {topic_id}",
        bundle=bundle.name,
        runner=runner.name,
        model=runner.model,
        prompt_version=PROMPT_VERSION,
        source=source,
    )
    results: dict[str, ConceptResult] = {}
    failure = None

    for brief in briefs:
        try:
            results[brief.concept_id] = generate_concept(
                runner, log, run_id, brief, targets=targets, max_rounds=max_rounds
            )
        except RunnerError as exc:
            failure = f"Stopped at {brief.concept_id}: {exc}"
            break

    text = dump_topic(assemble_topic(topic, results))
    target = out_dir / bundle.name / "topics" / topic.path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    error = failure or validate_in_bundle(bundle, topic, text)
    report = topic_report(
        topic=topic,
        results=results,
        targets=targets,
        run_id=run_id,
        error=error,
        neurons=sum(r.neurons for r in results.values()),
    )
    target.with_suffix(".report.md").write_text(report, encoding="utf-8")
    return target, report
