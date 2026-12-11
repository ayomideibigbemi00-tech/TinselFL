"""A short Markdown report of a generation run, for people to read."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from .runners import FREE_NEURONS_PER_DAY

if TYPE_CHECKING:
    from .pipeline import ConceptResult, Targets, TopicFile


def _sample(items: list[dict], count: int = 3) -> list[str]:
    return [f"- {item['prompt']} (answer: {item['answer']})" for item in items[:count]]


def topic_report(
    *,
    topic: TopicFile,
    results: dict[str, ConceptResult],
    targets: Targets,
    run_id: str,
    error: str | None,
    neurons: float,
) -> str:
    name = topic.data["topic"]["name"]
    lines = [f"# Generated: {name}", "", f"Run `{run_id}`.", ""]

    if error:
        lines += [f"**Not usable yet:** {error}", ""]
    else:
        lines += ["The generated topic loads with every curriculum check passing.", ""]

    usage_in = sum(r.usage.input_tokens for r in results.values())
    usage_out = sum(r.usage.output_tokens for r in results.values())
    seconds = sum(r.seconds for r in results.values())
    lines += [
        (
            f"Tokens: {usage_in:,} in, {usage_out:,} out. "
            f"Model time: {seconds / 60:.1f} min. "
            f"Estimated Workers AI neurons: {neurons:,.0f} "
            f"(free allowance {FREE_NEURONS_PER_DAY:,} a day)."
        ),
        "",
        (
            "| Concept | Rounds | Lessons | Examples | Questions | Rejected | "
            "Failed checks | Complete |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    failed: Counter = Counter()

    for concept_id, r in results.items():
        failed += r.failed_checks
        checks = ", ".join(f"{k} {v}" for k, v in r.failed_checks.most_common())
        lines.append(
            f"| `{concept_id}` | {r.rounds} | {len(r.lessons)} | "
            f"{len(r.examples)} | {len(r.questions)} | "
            f"{sum(r.rejected.values())} of {sum(r.drafted.values())}"
            f"{f', {r.parse_failures} bad replies' if r.parse_failures else ''} | "
            f"{checks or 'none'} | {'yes' if r.complete(targets) else 'no'} |"
        )

    lines += ["", "## Side by side: first questions per concept", ""]
    existing = {c["id"]: c for c in topic.data.get("concepts", [])}

    for concept_id, r in results.items():
        before = existing.get(concept_id, {}).get("questions", [])
        lines += [f"### `{concept_id}`", "", "Current:", *_sample(before)]
        lines += ["", "Generated:", *_sample(r.questions), ""]

    return "\n".join(lines) + "\n"
