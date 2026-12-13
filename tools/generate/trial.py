"""Write one topic of a scheme of work on this machine, without the server:
the same steps the worker runs, for trying prompts and measuring cost.

    python -m tools.generate scheme-topic \\
        --scheme curricula/schemes/jss1/english-studies.txt --topic 1

The topic file and a report go to ``build/generated/schemes/``; every draft
is added to the training-data log. Nothing is written to ``curricula/`` or
any database.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from tinsel_edu.scheme_import import read_scheme
from tinsel_edu.scheme_import.labels import subject_key

from .datalog import GenerationLog
from .runners import ModelRunner, Usage, estimate_neurons
from .worker import JobResult, build_topic


def job_from_scheme(path: Path, number: int) -> dict:
    """The worker's job for the ``number``-th topic (from 1) of a scheme
    file, with the same brief the server would send."""

    _, split = read_scheme(path.read_bytes(), path.name)
    topics = [
        (section, topic) for section in split.sections for topic in section.topics
    ]

    if not 1 <= number <= len(topics):
        raise ValueError(
            f"{path.name} has {len(topics)} topics; pick 1 to {len(topics)}"
        )

    section, topic = topics[number - 1]
    return {
        "job_id": f"trial.job_{path.stem.replace('-', '')[:8]}{number:08d}",
        "class_level": section.class_level,
        "subject": section.subject,
        "term": section.term,
        "title": topic.title,
        "brief": {
            "subject_key": subject_key(section.subject) if section.subject else "",
            "details": list(topic.details),
            "weeks": list(topic.weeks),
            "other_topics": [t.title for t in section.topics if t is not topic],
        },
        "training_allowed": True,
    }


def _step(system: str) -> str:
    if "scheme of work" in system:
        return "outline"

    if "Answer each question" in system:
        return "blind check"

    if "reviewing" in system:
        return "review"

    return "drafting"


def trial_report(job: dict, result: JobResult) -> str:
    """Counts, cost per step and what the checks dropped."""

    neurons: Counter = Counter()
    calls: Counter = Counter()
    seconds: Counter = Counter()
    failed: Counter = Counter()
    blind = Counter()

    for entry in result.records:
        record = entry["record"]

        if entry["file"] == "drafts.jsonl":
            step = _step(record["system"])
            usage = Usage(**record["usage"])
            neurons[step] += estimate_neurons(record["model"], usage)
            calls[step] += 1
            seconds[step] += record["seconds"]
        elif entry["file"] == "verdicts.jsonl":
            for item in record.get("items") or []:
                if item.get("kind") == "blind":
                    blind["agreed" if item["kept"] else "disagreed"] += 1
                elif not item.get("kept"):
                    for check, ok in (item.get("checks") or {}).items():
                        if not ok:
                            failed[f"{item.get('kind')}: {check}"] += 1

    status = (
        f"Not written: {result.unreachable}"
        if result.unreachable
        else f"Refused: {result.problem}"
        if result.problem
        else "Written and accepted by Tinsel's checks."
    )
    lines = [
        f"# {job['class_level'].upper()} {job['subject']}: {job['title']}",
        "",
        status,
        "",
        (
            f"Concepts {result.concepts}, worked examples {result.examples}, "
            f"questions {result.questions}."
        ),
        "",
        "| Step | Calls | Neurons (estimated) | Seconds |",
        "| --- | --- | --- | --- |",
    ]

    for step in ("outline", "drafting", "review", "blind check"):
        lines.append(
            f"| {step} | {calls[step]} | {neurons[step]:.0f} | {seconds[step]:.0f} |"
        )

    lines += [
        (
            f"| total | {sum(calls.values())} | {sum(neurons.values()):.0f} "
            f"| {sum(seconds.values()):.0f} |"
        ),
        "",
        (
            f"Blind answer check: {blind['agreed']} agreed, "
            f"{blind['disagreed']} disagreed (dropped)."
        ),
        "",
        "Drafts refused, by check: "
        + (", ".join(f"{k} {v}" for k, v in failed.most_common()) or "none"),
        "",
    ]
    return "\n".join(lines)


def run_trial(
    scheme: Path,
    number: int,
    drafter: ModelRunner,
    reviewer: ModelRunner,
    log: GenerationLog,
    out_dir: Path,
) -> tuple[Path, str]:
    job = job_from_scheme(scheme, number)
    result = build_topic(job, drafter, reviewer)

    # Keep every draft for Tinsel's own model, as the server would.
    log.add_records(result.records)

    target = out_dir / f"{scheme.parent.name}-{scheme.stem}-{number:02d}.toml"
    target.parent.mkdir(parents=True, exist_ok=True)

    if result.topic_toml:
        target.write_text(result.topic_toml, encoding="utf-8")

    report = trial_report(job, result)
    target.with_suffix(".report.md").write_text(report, encoding="utf-8")
    return target, report
