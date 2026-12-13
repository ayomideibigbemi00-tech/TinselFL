"""Compare drafting models on the same concepts, with the same checks and
the same reviewer, so a model choice rests on evidence.

With one round per concept the numbers show how much of a model's first
draft is usable; with three (as the real pipeline runs) they show what it
costs to finish a concept. Output for each model is written
beside the report for a person to read; nothing goes into ``curricula/``.
"""

from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from tools.curriculum.tomlio import dump_topic

from .datalog import GenerationLog
from .pipeline import (
    DEFAULT_TARGETS,
    ConceptResult,
    Targets,
    assemble_topic,
    concept_briefs,
    find_topic,
    generate_concept,
)
from .review import review_concept
from .runners import CloudflareRunner, ModelRunner, RunnerError

# Settings that make each candidate answer directly (no long hidden
# reasoning eating the output budget). Unknown models get none.
MODEL_OPTIONS: dict[str, dict] = {
    "@cf/google/gemma-4-26b-a4b-it": {
        "chat_template_kwargs": {"enable_thinking": False}
    },
    "@cf/openai/gpt-oss-20b": {"reasoning_effort": "low"},
    "@cf/openai/gpt-oss-120b": {"reasoning_effort": "low"},
    "@cf/qwen/qwen3.8-27b": {"reasoning_effort": "low"},
    "@cf/zai-org/glm-4.7-flash": {"chat_template_kwargs": {"enable_thinking": False}},
}


def cloudflare_candidate(model: str) -> CloudflareRunner:
    runner = CloudflareRunner.from_environment(model)
    runner.options = dict(MODEL_OPTIONS.get(model, {}))
    runner.name = f"cloudflare:{model.rsplit('/', 1)[-1]}"
    return runner


@dataclass
class ModelScore:
    model: str
    concepts: int = 0
    drafted: Counter = field(default_factory=Counter)
    passed: Counter = field(default_factory=Counter)
    failed_checks: Counter = field(default_factory=Counter)
    review: Counter = field(default_factory=Counter)
    issues: Counter = field(default_factory=Counter)
    usable: Counter = field(default_factory=Counter)
    parse_failures: int = 0
    neurons: float = 0.0
    seconds: float = 0.0
    errors: list[str] = field(default_factory=list)

    @property
    def check_rate(self) -> float:
        drafted = self.drafted["example"] + self.drafted["question"]
        passed = self.passed["example"] + self.passed["question"]
        return passed / drafted if drafted else 0.0

    @property
    def usable_items(self) -> int:
        return self.usable["examples"] + self.usable["questions"]


def compare_models(
    candidates: list[ModelRunner],
    judge: ModelRunner,
    log: GenerationLog,
    *,
    bundle: Path,
    topic_id: str,
    concept_ids: list[str],
    source_text: str,
    source: dict,
    out_dir: Path,
    targets: Targets = DEFAULT_TARGETS,
    rounds: int = 1,
) -> tuple[list[ModelScore], str]:
    topic = find_topic(bundle, topic_id)
    briefs = concept_briefs(bundle, topic, source_text, concept_ids)
    siblings_of = {
        c["id"]: tuple(
            f"{o['name']} ({o.get('description', '')})"
            for o in topic.data["concepts"]
            if o["id"] != c["id"]
        )
        for c in topic.data["concepts"]
    }
    scores = []

    for runner in candidates:
        score = ModelScore(runner.model)
        scores.append(score)
        run_id = log.start_run(
            command=f"compare {topic_id}",
            bundle=bundle.name,
            runner=runner.name,
            model=runner.model,
            prompt_version="compare",
            source=source,
        )
        results: dict[str, ConceptResult] = {}

        for brief in briefs:
            try:
                result = generate_concept(
                    runner, log, run_id, brief, targets=targets, max_rounds=rounds
                )
            except RunnerError as exc:
                score.errors.append(f"{brief.concept_id}: {exc}")
                continue

            score.concepts += 1
            score.drafted.update(result.drafted)
            score.passed.update(
                {
                    kind: result.drafted[kind] - result.rejected[kind]
                    for kind in result.drafted
                }
            )
            score.failed_checks.update(result.failed_checks)
            score.parse_failures += result.parse_failures
            score.neurons += result.neurons
            score.seconds += result.seconds
            results[brief.concept_id] = result

            reviewed = copy.deepcopy(result)

            try:
                outcome = review_concept(
                    judge,
                    log,
                    run_id,
                    brief,
                    reviewed,
                    siblings=siblings_of.get(brief.concept_id, ()),
                )
            except RunnerError as exc:
                score.errors.append(f"review of {brief.concept_id}: {exc}")
                continue

            score.review.update(outcome.decisions)
            score.issues.update(outcome.issues)
            score.usable.update(
                examples=len(reviewed.examples), questions=len(reviewed.questions)
            )
            results[brief.concept_id] = reviewed

        folder = out_dir / runner.model.rsplit("/", 1)[-1]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / topic.path.name).write_text(
            dump_topic(assemble_topic(topic, results)), encoding="utf-8"
        )

    report = compare_report(scores, judge.model, topic_id, concept_ids, targets, rounds)
    (out_dir / "comparison.md").write_text(report, encoding="utf-8")
    return scores, report


def compare_report(
    scores: list[ModelScore],
    judge: str,
    topic_id: str,
    concept_ids: list[str],
    targets: Targets,
    rounds: int = 1,
) -> str:
    lines = [
        "# Model comparison",
        "",
        (
            f"Topic `{topic_id}`, concepts: {', '.join(concept_ids)}. Up to "
            f"{rounds} round(s) each, asking for {targets.examples} examples and "
            f"{targets.questions} questions per concept (+{targets.extra} spare). "
            f"Reviewer: `{judge}`."
        ),
        "",
        (
            "| Model | Passed code checks | Reviewer kept / reworded / dropped "
            "| Usable examples | Usable questions | Neurons | Usable items per "
            "100 neurons | Seconds | Errors |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for s in scores:
        per = 100 * s.usable_items / s.neurons if s.neurons else 0.0
        lines.append(
            f"| {s.model} | {s.check_rate:.0%} "
            f"| {s.review['keep']} / {s.review['fix']} / {s.review['drop']} "
            f"| {s.usable['examples']} | {s.usable['questions']} "
            f"| {s.neurons:.0f} | {per:.1f} | {s.seconds:.0f} "
            f"| {len(s.errors) + s.parse_failures} |"
        )

    lines.append("")

    for s in scores:
        lines.append(f"## {s.model}")
        lines.append("")
        lines.append(
            "- Failed checks: "
            + (
                ", ".join(f"{k} {v}" for k, v in s.failed_checks.most_common())
                or "none"
            )
        )
        lines.append(
            "- Reviewer issues: "
            + (", ".join(f"{k} {v}" for k, v in s.issues.most_common()) or "none")
        )
        lines += [f"- Error: {e}" for e in s.errors]

        if s.parse_failures:
            lines.append(f"- Replies that were not valid JSON: {s.parse_failures}")

        lines.append("")

    return "\n".join(lines)
