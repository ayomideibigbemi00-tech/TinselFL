"""Turn a scheme of work into topics, concepts and prerequisites.

The model proposes the outline; this code checks it: IDs are well formed and
unique, every prerequisite exists (in earlier classes or in the outline
itself), and prerequisites have no cycles. Only a valid outline is written.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from tinsel_edu.curriculum_files import load_curricula
from tools.curriculum.tomlio import dump_topic

from .datalog import GenerationLog
from .parse import ParseError, extract_json
from .prompts import OUTLINE_SYSTEM, PROMPT_VERSION, outline_prompt
from .runners import ModelRunner

_ID = re.compile(r"^[a-z][a-z0-9_]{2,63}$")


@dataclass
class OutlineCheck:
    topics: list[dict] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def check_outline(reply: dict, known: set[str], subject_id: str) -> OutlineCheck:
    result = OutlineCheck()
    topics = reply.get("topics")

    if not isinstance(topics, list) or not topics:
        result.problems.append("the outline has no topics")
        return result

    ids: set[str] = set()
    graph: dict[str, list[str]] = {}

    for topic in topics:
        concepts = topic.get("concepts") if isinstance(topic, dict) else None

        if not isinstance(concepts, list) or not concepts or not topic.get("name"):
            result.problems.append(f"topic {topic!r:.60} has no name or concepts")
            continue

        for concept in concepts:
            cid = concept.get("id", "") if isinstance(concept, dict) else ""

            if not _ID.match(cid) or not concept.get("name"):
                result.problems.append(f"bad concept {concept!r:.60}")
            elif cid in ids:
                result.problems.append(f"concept id {cid} is used twice")
            elif cid in known:
                result.problems.append(f"concept id {cid} already exists")
            else:
                ids.add(cid)
                prerequisites = concept.get("prerequisites") or []
                graph[cid] = [p for p in prerequisites if isinstance(p, str)]

        result.topics.append(topic)

    for cid, prerequisites in graph.items():
        for prerequisite in prerequisites:
            if prerequisite not in ids and prerequisite not in known:
                result.problems.append(f"{cid} needs unknown {prerequisite}")

    if _has_cycle(graph):
        result.problems.append("the prerequisites form a cycle")

    for position, topic in enumerate(result.topics, start=1):
        topic_id = topic.get("id", "")

        if not _ID.match(topic_id):
            topic["id"] = f"{subject_id}_topic_{position}"

    return result


def _has_cycle(graph: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        if state.get(node) == 1:
            return True

        if state.get(node) == 2 or node not in graph:
            return False

        state[node] = 1

        if any(visit(next_node) for next_node in graph[node]):
            return True

        state[node] = 2
        return False

    return any(visit(node) for node in graph)


def generate_outline(
    runner: ModelRunner,
    log: GenerationLog,
    *,
    source_text: str,
    source: dict,
    subject_id: str,
    requires: list[Path],
    out_dir: Path,
    max_tokens: int = 8192,
) -> tuple[list[Path], list[str]]:
    """Write one outline topic file per topic into ``out_dir``. Returns the
    files written and any problems (no files are written if there are any)."""

    known: dict[str, str] = {}

    if requires:
        loaded = load_curricula(requires)
        known = {c.concept_id: c.name for c in loaded.curriculum.concepts}

    run_id = log.start_run(
        command="outline",
        bundle=subject_id,
        runner=runner.name,
        model=runner.model,
        prompt_version=PROMPT_VERSION,
        source=source,
    )
    prompt = outline_prompt(source_text, subject_id, known)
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
        return [], [str(exc)]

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
        return [], checked.problems

    written = []
    out_dir.mkdir(parents=True, exist_ok=True)

    for position, topic in enumerate(checked.topics, start=1):
        data = {
            "topic": {
                "id": topic["id"],
                "name": topic["name"],
                "subject": subject_id,
                "description": topic.get("description", ""),
                "alignment": topic.get("alignment", ""),
            },
            "concepts": [
                {
                    "id": c["id"],
                    "name": c["name"],
                    "description": c.get("description", ""),
                    "prerequisites": list(c.get("prerequisites") or []),
                }
                for c in topic["concepts"]
            ],
        }
        path = out_dir / f"{position:02d}-{topic['id']}.toml"
        path.write_text(dump_topic(data), encoding="utf-8")
        written.append(path)

    return written, []
