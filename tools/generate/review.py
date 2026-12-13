"""A second, independent model reviews generated content.

The drafting model's checks prove that answers are right; they cannot tell
whether a question is on topic, clearly worded or fair. A second open-weight
model (by default gpt-oss-120b, Apache 2.0, a different family from the
drafter, so it does not share the drafter's blind spots) reviews each
question and worked example and says keep, fix or drop.

The reviewer is never trusted with maths. A "fix" may only reword a
question's prompt: the rewrite must contain exactly the same numbers, keeps
the same options and answer, and must pass every check in ``verify.py``
again. Anything else it wants changed is dropped instead. Worked examples
can only be kept or dropped. Every decision is logged as a quality label.
"""

from __future__ import annotations

import re
import tomllib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from tools.curriculum.tomlio import dump_topic

from .datalog import GenerationLog
from .parse import ParseError, extract_json
from .pipeline import (
    DEFAULT_TARGETS,
    ConceptResult,
    Targets,
    TopicFile,
    assemble_topic,
    concept_briefs,
    find_topic,
    generate_concept,
    validate_in_bundle,
)
from .prompts import ConceptBrief
from .runners import (
    CloudflareRunner,
    FallbackRunner,
    ModelRunner,
    OllamaRunner,
    RunnerError,
)
from .verify import _NUMBERS, question_key, verify_question

REVIEW_VERSION = "r4-2026-12-12"
EXAMPLE_LIMIT = 500  # characters of each worked example shown to the reviewer
ISSUES = ("off_topic", "wording", "ambiguous", "answer_form", "level", "repeat")

REVIEW_SYSTEM = """You are a strict, experienced Nigerian secondary school \
maths teacher reviewing practice material for Tinsel, a learning app. Learners \
are in the class named below; many struggle with maths and read English as a \
second language. A computer has already checked that every answer is correct. \
Your job is everything else. A teacher would rather lose a question than \
confuse a struggling learner, so do not wave items through.

Check every item against these rules:
1. off_topic: it must practise THIS concept. The other concepts of the topic \
are listed; an item that mainly practises one of them, or another topic \
entirely, is off topic even if it is good maths.
2. wording: clear, grammatical, one question, no contradictions (e.g. "convert \
to a fraction ... as a decimal"). A worked example must state its question \
before the working.
3. ambiguous: exactly one reasonable answer; a multiple choice question has \
exactly one right option.
4. answer_form: only for short answer questions. The learner must be able \
to tell what to type, because the answer is marked by matching the stored \
answer: a percentage answer stored as a number needs "give the number only"; \
a mixed number answer needs the mixed number format; a fraction answer where \
a decimal would also be reasonable needs "give a fraction". Do NOT flag a \
question whose form is already clear, such as "reduce ... to its lowest \
terms" or "which is larger: 2/3 or 3/5?" (the learner types one of the two). \
True/false and multiple choice questions never have this issue.
5. level: right for the class and the concept.
6. repeat: almost the same as another item in the list.
Tinsel's definitions (these are not mistakes): an improper fraction has a top \
equal to or greater than its bottom, so 5/5 is improper and not proper.

For each item decide:
- "keep": passes every rule.
- "fix": a question (Q item) whose only problem is wording or answer form. \
For wording, give the full reworded question in "prompt": keep every number \
exactly as it is, keep the same answer and options, never write the answer \
or a worked value in it. For answer form, give "form" instead (or as well): \
one of number_only, fraction, lowest_terms, mixed_number. The app adds the \
standard instruction for that form itself, so do not write one.
- "drop": anything else that breaks a rule, and any worked example (E item) \
that breaks one.

Give a decision for EVERY item, in order. Reply with one JSON object only:
{"items": [{"id": "E1", "decision": "keep|fix|drop", "issues": [], \
"note": "short reason if not keep", "prompt": "for a reworded fix", \
"form": "for an answer form fix"}]}"""


@dataclass
class ReviewResult:
    decisions: Counter = field(default_factory=Counter)
    issues: Counter = field(default_factory=Counter)
    changes: list[str] = field(default_factory=list)
    unreviewed: int = 0
    neurons: float = 0.0
    dropped: list[str] = field(default_factory=list)
    topped_up: dict[str, int] = field(default_factory=dict)

    def add(self, other: ReviewResult) -> None:
        self.decisions.update(other.decisions)
        self.issues.update(other.issues)
        self.changes += other.changes
        self.unreviewed += other.unreviewed
        self.neurons += other.neurons
        self.dropped += other.dropped


DEFAULT_REVIEW_MODEL = "@cf/openai/gpt-oss-120b"  # Apache 2.0
DEFAULT_OLLAMA_REVIEW_MODEL = "gpt-oss:20b"  # same model tested on Workers AI
REVIEW_OPTIONS = {"reasoning_effort": "medium"}


def reviewer_from_name(name: str, model: str | None = None) -> ModelRunner:
    """The reviewer: a different open-weight family from the drafter."""

    def cloudflare() -> ModelRunner:
        runner = CloudflareRunner.from_environment(model or DEFAULT_REVIEW_MODEL)
        runner.options = dict(REVIEW_OPTIONS)
        runner.name = "cloudflare-review"
        return runner

    def ollama() -> ModelRunner:
        runner = OllamaRunner.from_environment(model or DEFAULT_OLLAMA_REVIEW_MODEL)

        if "gpt-oss" in runner.model:
            runner.think = "low"

        return runner

    if name == "cloudflare":
        return cloudflare()

    if name == "ollama":
        return ollama()

    if name == "auto":
        runners: list[ModelRunner] = []

        try:
            runners.append(cloudflare())
        except RunnerError:
            pass

        runners.append(ollama())
        return FallbackRunner(runners)

    raise RunnerError(f"Unknown runner {name!r}; use cloudflare, ollama or auto")


def review_prompt(
    brief: ConceptBrief, result: ConceptResult, siblings: tuple[str, ...] = ()
) -> str:
    lines = [
        f"Class: {brief.class_level.upper()}. Topic: {brief.topic}.",
        f"THIS concept: {brief.name}. {brief.description}",
    ]

    if siblings:
        lines.append("Other concepts of the topic: " + "; ".join(siblings) + ".")

    lines += ["", "Items:"]

    for number, example in enumerate(result.examples, start=1):
        body = " ".join(example["body"].split())
        lines.append(f"E{number} (worked example): {body[:EXAMPLE_LIMIT]}")

    for number, question in enumerate(result.questions, start=1):
        text = f"Q{number} ({question['type']}): {question['prompt']}"

        if question.get("options"):
            text += f" Options: {', '.join(question['options'])}."

        lines.append(f"{text} [correct answer: {question['answer']}]")

    return "\n".join(lines)


def _numbers(text: str) -> list[str]:
    return sorted(_NUMBERS.findall(text.replace(",", "")))


def apply_review(result: ConceptResult, reply: dict, outcome: ReviewResult) -> list:
    """Apply the reviewer's decisions to ``result`` in place. Returns the
    per-item log records."""

    decisions = {}
    items = reply.get("items") if isinstance(reply, dict) else None

    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            decisions[item["id"].strip().upper()] = item

    records = []
    examples, questions = [], []

    def decide(item_id: str) -> tuple[dict | None, str]:
        item = decisions.get(item_id)
        decision = str((item or {}).get("decision", "")).strip().lower()

        if decision not in ("keep", "fix", "drop"):
            outcome.unreviewed += 1
            return item, "keep"

        return item, decision

    for number, example in enumerate(result.examples, start=1):
        item, decision = decide(f"E{number}")

        # Worked examples are never rewritten: one that needs fixing goes.
        if decision == "fix":
            decision = "drop"

        records.append(_record(f"E{number}", example, item, decision))

        if decision == "keep":
            examples.append(example)
        else:
            outcome.changes.append(
                f"dropped example{_why(item)}: {_opening(example['body'])}"
            )

    others = {question_key(q["prompt"], q.get("options", ())) for q in result.questions}

    for number, question in enumerate(result.questions, start=1):
        item, decision = decide(f"Q{number}")
        before = None

        if decision == "fix":
            fixed = _fix(question, item or {}, others)

            if fixed is None:
                decision = "drop"
                outcome.changes.append(
                    f"dropped{_why(item)} (its rewrite failed the checks): "
                    f"{question['prompt']}"
                )
            elif fixed is question:
                decision = "keep"
            else:
                outcome.changes.append(
                    f"reworded{_why(item)}: {question['prompt']} -> {fixed['prompt']}"
                )
                before, question = question, fixed
        elif decision == "drop":
            outcome.changes.append(f"dropped{_why(item)}: {question['prompt']}")

        records.append(_record(f"Q{number}", question, item, decision, before))

        if decision == "drop":
            outcome.dropped.append(question["prompt"])
        else:
            questions.append(question)

    for record in records:
        outcome.decisions[record["draft"]["decision"]] += 1
        outcome.issues.update(record["reasons"])

    result.examples, result.questions = examples, questions
    return records


def _issues(item: dict | None) -> list[str]:
    raw = (item or {}).get("issues") or []

    if not isinstance(raw, list):
        return []

    found = []

    for label in raw:
        text = str(label).strip().lower().replace(" ", "_")
        match = next((i for i in ISSUES if text.startswith(i)), None)

        if match and match not in found:
            found.append(match)

    return found


def _why(item: dict | None) -> str:
    issues = ", ".join(_issues(item))
    note = str((item or {}).get("note") or "").strip()
    text = "; ".join(part for part in (issues, note) if part)
    return f" ({text})" if text else ""


def _opening(body: str) -> str:
    text = " ".join(body.split())
    return text if len(text) <= 90 else text[:87] + "..."


_ANSWER_TAIL = re.compile(r"\s*\[?(?:correct )?answer:.*$", re.IGNORECASE | re.DOTALL)


_FRACTION = re.compile(r"\d+/\d+")
_MIXED = re.compile(r"\d+ \d+/\d+")
_PLAIN = re.compile(r"-?\d+(?:\.\d+)?")
MIXED_SAMPLES = ("2 1/3", "3 1/4")
TOP_UP_ROUNDS = 2


def form_hint(form: str, answer: str) -> str | None:
    """The house wording for an answer form, or None when the form does not
    fit the stored answer. Written by code, so it can never leak the answer."""

    if form == "number_only" and _PLAIN.fullmatch(answer):
        return "Give the number only."

    if form == "fraction" and _FRACTION.fullmatch(answer):
        return "Give your answer as a fraction."

    if form == "lowest_terms" and _FRACTION.fullmatch(answer):
        return "Give the fraction in its lowest terms."

    if form == "mixed_number" and _MIXED.fullmatch(answer):
        sample = next(m for m in MIXED_SAMPLES if m != answer)
        return f"Write it with a space, for example {sample}."

    return None


_ALREADY_CLEAR = {
    "number_only": ("number only",),
    "fraction": ("fraction", "lowest terms", "simplest form"),
    "lowest_terms": ("lowest terms", "simplest form"),
    "mixed_number": ("for example", "e.g."),
}


def _form_clear(prompt: str, form: str, answer: str) -> bool:
    """Whether the prompt already says how to give the answer. A fraction
    answer that the prompt itself shows (as in "which is larger: 2/3 or
    3/5?") is clear: the learner types one of the fractions given."""

    text = prompt.lower()

    if form in ("fraction", "lowest_terms") and re.search(
        rf"(?<![\d/.]){re.escape(answer)}(?![\d/])", prompt
    ):
        return True

    return any(phrase in text for phrase in _ALREADY_CLEAR.get(form, ()))


def house_form(question: dict) -> str | None:
    """The answer form a short answer question must state but does not:
    mixed numbers need the format, percentages asked as numbers need "the
    number only". Code applies these to every question, so they do not
    depend on the reviewer noticing."""

    if question["type"] != "short_answer":
        return None

    prompt, answer = question["prompt"], question["answer"]

    if _MIXED.fullmatch(answer) and not _form_clear(prompt, "mixed_number", answer):
        return "mixed_number"

    if (
        _PLAIN.fullmatch(answer)
        and "percent" in prompt.lower()
        and not _form_clear(prompt, "number_only", answer)
    ):
        return "number_only"

    return None


def apply_house_forms(result: ConceptResult, outcome: ReviewResult) -> None:
    others = {question_key(q["prompt"], q.get("options", ())) for q in result.questions}
    questions = []

    for question in result.questions:
        form = house_form(question)
        fixed = _fix(question, {"form": form}, others) if form else question

        if fixed is not None and fixed is not question:
            outcome.changes.append(
                f"answer form added ({form}): {question['prompt']} -> {fixed['prompt']}"
            )
            outcome.decisions["house_form"] += 1
            question = fixed

        questions.append(question)

    result.questions = questions


def _fix(question: dict, review: dict, others: set[str]) -> dict | None:
    """The question with the reviewer's rewording and/or the house answer
    form instruction, or None if the rewording changes any number, the form
    does not fit the answer, or the result fails a check."""

    prompt = question["prompt"]
    reworded = review.get("prompt")
    form = review.get("form")

    if isinstance(reworded, str) and reworded.strip():
        reworded = _ANSWER_TAIL.sub("", reworded).strip()

        if not reworded or _numbers(reworded) != _numbers(prompt):
            return None

        prompt = reworded

    if isinstance(form, str) and form.strip():
        if question["type"] != "short_answer":
            return None

        hint = form_hint(form.strip().lower(), question["answer"])

        if hint is None:
            return None

        if not _form_clear(prompt, form.strip().lower(), question["answer"]):
            prompt = prompt.rstrip()
            prompt = f"{prompt}{'' if prompt[-1] in '.?!:' else '.'} {hint}"

    if prompt == question["prompt"]:
        return question  # nothing to change: the form was already clear

    seen = others - {question_key(question["prompt"], question.get("options", ()))}
    draft = {k: v for k, v in question.items() if k != "generated"}
    verdict = verify_question(draft | {"prompt": prompt}, seen)

    if verdict.stored is None:
        return None

    # Keep anything else the question carries (such as worked steps).
    return {**question, **verdict.stored}


def _record(
    item_id: str,
    item: dict,
    review: dict | None,
    decision: str,
    before: dict | None = None,
) -> dict:
    """A quality label for the log. A reworded question keeps its earlier
    version, so before/after pairs can train Tinsel's own model."""

    issues = _issues(review)
    return {
        "kind": "review",
        "kept": decision != "drop",
        "checks": {issue: False for issue in issues},
        "reasons": issues,
        "draft": {
            "id": item_id,
            "item": item,
            "before": before,
            "decision": decision,
            "review": review,
        },
    }


def review_concept(
    runner: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    result: ConceptResult,
    *,
    siblings: tuple[str, ...] = (),
    max_tokens: int = 16384,
) -> ReviewResult:
    """Review one concept's content in place. ``siblings`` names the topic's
    other concepts, so the reviewer can tell what belongs elsewhere."""

    outcome = ReviewResult()
    prompt = review_prompt(brief, result, siblings)
    completion = runner.complete(REVIEW_SYSTEM, prompt, max_tokens=max_tokens)
    draft_id = log.record_draft(
        run_id,
        concept_id=brief.concept_id,
        round_number=0,
        system=REVIEW_SYSTEM,
        prompt=prompt,
        completion=completion,
    )
    outcome.neurons = completion.neurons or 0.0

    try:
        reply = extract_json(completion.text)
    except ParseError as exc:
        log.record_verdicts(
            draft_id, concept_id=brief.concept_id, verdicts=[], parse_error=str(exc)
        )
        outcome.unreviewed = len(result.examples) + len(result.questions)
        return outcome

    records = apply_review(result, reply, outcome)
    log.record_verdicts(draft_id, concept_id=brief.concept_id, verdicts=records)
    return outcome


def _top_up(
    drafter: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    result: ConceptResult,
    targets: Targets,
    outcome: ReviewResult,
) -> ConceptResult:
    """Draft replacements for what the review dropped. Returns only the new
    items (``result`` keeps the reviewed ones), so they can be reviewed."""

    kept = {id(item) for item in result.examples + result.questions}
    generate_concept(
        drafter,
        log,
        run_id,
        brief,
        targets=targets,
        avoid=outcome.dropped,
        start=result,
    )
    fresh = ConceptResult(
        brief.concept_id,
        examples=[e for e in result.examples if id(e) not in kept],
        questions=[q for q in result.questions if id(q) not in kept],
    )
    result.examples = [e for e in result.examples if id(e) in kept]
    result.questions = [q for q in result.questions if id(q) in kept]
    return fresh


def _result_from(concept: dict) -> ConceptResult:
    return ConceptResult(
        concept["id"],
        lessons=list(concept.get("lessons", [])),
        examples=list(concept.get("examples", [])),
        questions=list(concept.get("questions", [])),
    )


def review_topic(
    reviewer: ModelRunner,
    drafter: ModelRunner | None,
    log: GenerationLog,
    *,
    bundle: Path,
    generated: Path,
    source_text: str,
    source: dict,
    out_dir: Path,
    concept_ids: list[str] | None = None,
    targets: Targets = DEFAULT_TARGETS,
) -> tuple[Path, str]:
    """Review a generated topic file (only ``concept_ids`` when given).
    Concepts that drops leave short of ``targets`` are topped up once by ``drafter`` (when given) and the new
    items reviewed too. Writes the reviewed topic and a report into
    ``out_dir`` and returns both."""

    with generated.open("rb") as handle:
        data = tomllib.load(handle)

    topic = find_topic(bundle, data["topic"]["id"])
    # Only the concepts the model wrote: the rest are copied from the bundle.
    original = {c["id"]: c for c in topic.data.get("concepts", [])}
    generated_ids = [
        c["id"]
        for c in data["concepts"]
        if original.get(c["id"]) != c and (not concept_ids or c["id"] in concept_ids)
    ]
    # An empty list would mean "every concept" to concept_briefs.
    briefs = (
        concept_briefs(bundle, topic, source_text, generated_ids)
        if generated_ids
        else []
    )
    concepts = {c["id"]: c for c in data["concepts"]}
    run_id = log.start_run(
        command=f"review {topic.data['topic']['id']}",
        bundle=bundle.name,
        runner=reviewer.name,
        model=reviewer.model,
        prompt_version=REVIEW_VERSION,
        source=source,
    )
    results: dict[str, ConceptResult] = {}
    outcomes: dict[str, ReviewResult] = {}
    failure = None

    for brief in briefs:
        result = _result_from(concepts[brief.concept_id])
        siblings = tuple(
            f"{c['name']} ({c.get('description', '')})"
            for c in data["concepts"]
            if c["id"] != brief.concept_id
        )

        try:
            outcome = review_concept(
                reviewer, log, run_id, brief, result, siblings=siblings
            )
            added = Counter()

            for _ in range(TOP_UP_ROUNDS if drafter is not None else 0):
                if result.complete(targets):
                    break

                fresh = _top_up(drafter, log, run_id, brief, result, targets, outcome)
                added.update(
                    examples=len(fresh.examples), questions=len(fresh.questions)
                )

                if not (fresh.examples or fresh.questions):
                    break

                outcome.add(
                    review_concept(
                        reviewer, log, run_id, brief, fresh, siblings=siblings
                    )
                )
                result.examples = sorted(
                    result.examples + fresh.examples, key=lambda e: e["difficulty"]
                )
                result.questions = sorted(
                    result.questions + fresh.questions, key=lambda q: q["difficulty"]
                )

            if added:
                outcome.topped_up = dict(added)

            apply_house_forms(result, outcome)
        except RunnerError as exc:
            failure = f"Stopped at {brief.concept_id}: {exc}"
            break

        results[brief.concept_id] = result
        outcomes[brief.concept_id] = outcome

    reviewed = TopicFile(
        topic.path, {"topic": data["topic"], "concepts": data["concepts"]}
    )
    text = dump_topic(assemble_topic(reviewed, results))
    target = out_dir / bundle.name / "topics" / topic.path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    error = failure or validate_in_bundle(bundle, topic, text)
    report = review_report(results, outcomes, targets, run_id, error)
    target.with_suffix(".review.md").write_text(report, encoding="utf-8")
    return target, report


def review_report(
    results: dict[str, ConceptResult],
    outcomes: dict[str, ReviewResult],
    targets: Targets,
    run_id: str,
    error: str | None,
) -> str:
    lines = [
        "# Review report",
        "",
        f"Run `{run_id}`, review prompt `{REVIEW_VERSION}`.",
        "",
        "Usable." if error is None else f"Not usable yet: {error}",
        "",
        "| Concept | Kept | Reworded | Dropped | Topped up | Examples | Questions |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    neurons = 0.0

    for concept_id, outcome in outcomes.items():
        result = results[concept_id]
        neurons += outcome.neurons
        added = outcome.topped_up
        topped = (
            f"{added.get('examples', 0)} ex, {added.get('questions', 0)} Q"
            if "questions" in added
            else "no"
        )
        lines.append(
            f"| {concept_id} | {outcome.decisions['keep']} "
            f"| {outcome.decisions['fix']} | {outcome.decisions['drop']} | {topped} "
            f"| {len(result.examples)}/{targets.examples} "
            f"| {len(result.questions)}/{targets.questions} |"
        )

    issues = Counter()

    for outcome in outcomes.values():
        issues.update(outcome.issues)

    lines += [
        "",
        (
            f"Reviewer neurons: {neurons:.0f}. Top-up drafting neurons: "
            f"{sum(r.neurons for r in results.values()):.0f}."
        ),
        "Issues flagged: "
        + (", ".join(f"{k} {v}" for k, v in issues.most_common()) or "none"),
        "",
    ]

    for concept_id, outcome in outcomes.items():
        lines.append(f"## {concept_id}")
        lines.append("")

        if outcome.unreviewed:
            lines.append(f"- {outcome.unreviewed} items had no decision (kept).")

        lines += [f"- {change}" for change in outcome.changes] or ["- no changes"]
        lines.append("")

    return "\n".join(lines)
