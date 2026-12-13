"""The second-model review of generated content, without calling a model."""

from __future__ import annotations

import json
import urllib.error
from dataclasses import dataclass, field
from pathlib import Path

from tools.generate import runners
from tools.generate.datalog import GenerationLog
from tools.generate.pipeline import ConceptResult, Targets, generate_topic
from tools.generate.review import (
    ReviewResult,
    apply_review,
    form_hint,
    house_form,
    review_prompt,
    review_topic,
)
from tools.generate.runners import Completion, RunnerError, Usage

ROOT = Path(__file__).resolve().parents[1]
JSS1 = ROOT / "curricula" / "nerdc" / "jss1-mathematics"


@dataclass
class ScriptedRunner:
    replies: list[str]
    name: str = "scripted"
    model: str = "scripted-model"
    prompts: list[str] = field(default_factory=list)

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        self.prompts.append(prompt)

        if not self.replies:
            raise RunnerError("no more replies")

        return Completion(self.replies.pop(0), self.name, self.model, Usage(10, 20))


def short(prompt: str, answer: str, check: str, difficulty: float = 0.3) -> dict:
    return {
        "prompt": prompt,
        "type": "short_answer",
        "answer": answer,
        "check": check,
        "difficulty": difficulty,
        "generated": True,
    }


def example(question: str, answer: str) -> dict:
    return {
        "title": question,
        "body": f"{question}\nWork it out.\nAnswer: {answer}",
        "difficulty": 0.2,
        "generated": True,
    }


def concept() -> ConceptResult:
    return ConceptResult(
        "c",
        examples=[example("Reduce 4/8.", "1/2"), example("Reduce 6/9.", "2/3")],
        questions=[
            short("Reduce 5/10 to its lowest terms.", "1/2", "5/10"),
            short("Reduce 2/5 to a fraction as a decimal.", "0.4", "2/5"),
            short("Which is larger: 2/3 or 2/5?", "2/3", "2/3"),
            short("Convert 5/2 to a mixed number.", "2 1/2", "5/2"),
            short("Change 3/4 to a percentage.", "75", "3/4 * 100"),
        ],
    )


def reply(*items: dict) -> dict:
    return {"items": list(items)}


# ---------------------------------------------------------------------------
# Applying decisions


def test_keep_drop_and_reword() -> None:
    result, outcome = concept(), ReviewResult()
    records = apply_review(
        result,
        reply(
            {"id": "E1", "decision": "keep"},
            {"id": "E2", "decision": "drop", "issues": ["repeat"]},
            {"id": "Q1", "decision": "keep"},
            {
                "id": "Q2",
                "decision": "fix",
                "issues": ["wording"],
                "prompt": "Convert 2/5 to a decimal. Answer: 0.4",
            },
            {"id": "Q3", "decision": "drop", "issues": ["off_topic"]},
            {"id": "Q4", "decision": "keep"},
            {"id": "Q5", "decision": "keep"},
        ),
        outcome,
    )

    assert [e["title"] for e in result.examples] == ["Reduce 4/8."]
    prompts = [q["prompt"] for q in result.questions]
    # The answer the reviewer wrote into its rewrite is cut off.
    assert "Convert 2/5 to a decimal." in prompts
    assert "Which is larger: 2/3 or 2/5?" not in prompts
    assert outcome.decisions == {"keep": 4, "fix": 1, "drop": 2}
    assert outcome.issues["off_topic"] == 1
    assert outcome.dropped == ["Which is larger: 2/3 or 2/5?"]
    # The reworded question keeps its answer and check.
    fixed = next(q for q in result.questions if q["prompt"].startswith("Convert 2/5"))
    assert (fixed["answer"], fixed["check"]) == ("0.4", "2/5")
    # The log keeps the before/after pair as training data.
    reworded = next(r for r in records if r["draft"]["decision"] == "fix")
    assert reworded["draft"]["before"]["prompt"].startswith("Reduce 2/5")
    assert reworded["draft"]["item"]["prompt"] == "Convert 2/5 to a decimal."


def test_a_rewrite_that_changes_a_number_drops_the_question() -> None:
    result, outcome = concept(), ReviewResult()
    apply_review(
        result,
        reply(
            {
                "id": "Q4",
                "decision": "fix",
                "prompt": "Convert 5/2 to a mixed number, e.g. 2 1/2.",
            }
        ),
        outcome,
    )

    assert "Convert 5/2 to a mixed number." not in [
        q["prompt"] for q in result.questions
    ]
    assert any("rewrite failed" in change for change in outcome.changes)


def test_answer_forms_are_written_by_code() -> None:
    result, outcome = concept(), ReviewResult()
    apply_review(
        result,
        reply(
            {"id": "Q1", "decision": "fix", "form": "lowest_terms"},
            {"id": "Q3", "decision": "fix", "form": "fraction"},
            {"id": "Q4", "decision": "fix", "form": "mixed_number"},
            {"id": "Q5", "decision": "fix", "form": "mixed_number"},
        ),
        outcome,
    )
    prompts = [q["prompt"] for q in result.questions]

    # Already clear: the prompt says "lowest terms", or shows the answer.
    assert "Reduce 5/10 to its lowest terms." in prompts
    assert "Which is larger: 2/3 or 2/5?" in prompts
    assert (
        "Convert 5/2 to a mixed number. Write it with a space, for example 2 1/3."
        in prompts
    )
    # A form that does not fit the answer is refused, and the question goes.
    assert "Change 3/4 to a percentage." not in prompts
    assert outcome.decisions["keep"] >= 2


def test_form_hint_never_shows_the_answer() -> None:
    assert "2 1/3" not in form_hint("mixed_number", "2 1/3")
    assert form_hint("number_only", "2/3") is None
    assert form_hint("lowest_terms", "0.5") is None


def test_house_forms() -> None:
    assert house_form(short("Convert 5/2 to a mixed number.", "2 1/2", "")) == (
        "mixed_number"
    )
    assert house_form(short("Change 3/4 to a percentage.", "75", "")) == ("number_only")
    assert (
        house_form(short("Change 3/4 to a percentage. Give the number only.", "75", ""))
        is None
    )
    assert (
        house_form(
            short("Write 7/2 as a mixed number, for example 2 1/3.", "3 1/2", "")
        )
        is None
    )


def test_examples_are_never_rewritten_and_missing_decisions_keep() -> None:
    result, outcome = concept(), ReviewResult()
    apply_review(result, reply({"id": "E1", "decision": "fix", "prompt": "x"}), outcome)

    assert [e["title"] for e in result.examples] == ["Reduce 6/9."]
    assert len(result.questions) == 5
    assert outcome.unreviewed == 6


def test_review_prompt_names_the_other_concepts() -> None:
    from tools.generate.prompts import ConceptBrief

    brief = ConceptBrief("c", "Equivalent fractions", "Equal fractions.", "jss1",
                         "Mathematics", "Fractions", "")  # fmt: skip
    text = review_prompt(brief, concept(), ("Comparing fractions (order them)",))

    assert "Other concepts of the topic: Comparing fractions" in text
    assert "Q5 (short_answer): Change 3/4 to a percentage. [correct answer: 75]" in text
    assert "E1 (worked example): Reduce 4/8. Work it out. Answer: 1/2" in text


# ---------------------------------------------------------------------------
# A whole topic


def _draft_reply(start: int) -> str:
    examples = [
        {"title": f"Example {n}", "body": f"Find ?/{4 * n} = 1/4.\n"
         f"4 × {n} = {4 * n}, so the top is {n}.\nAnswer: {n}",
         "answer": str(n), "check": f"{4 * n} / 4", "difficulty": round(n / 60, 2)}
        for n in range(start, start + 12)
    ]  # fmt: skip
    questions = [
        {"prompt": f"Fill the gap: 1/2 = ?/{2 * n}.", "type": "short_answer",
         "answer": str(n), "check": f"{2 * n} / 2", "difficulty": round(n / 60, 2)}
        for n in range(start, start + 20)
    ]  # fmt: skip
    lessons = [
        {"title": "Same amount", "body": "1/2 and 2/4 are the same amount."},
        {"title": "Lowest terms", "body": "Divide top and bottom by the HCF."},
    ]
    return json.dumps(
        {"lessons": lessons, "examples": examples, "questions": questions}
    )


def test_review_topic_drops_tops_up_and_logs(tmp_path: Path) -> None:
    log = GenerationLog(tmp_path / "log")
    generated, _ = generate_topic(
        ScriptedRunner([_draft_reply(1)]),
        log,
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="Fractions.",
        source={"training_allowed": "unknown"},
        out_dir=tmp_path / "gen",
        targets=Targets(),
    )

    reviewer = ScriptedRunner(
        [
            json.dumps(reply({"id": "E1", "decision": "drop", "issues": ["wording"]},
                             {"id": "Q1", "decision": "drop", "issues": ["off_topic"]},
                             {"id": "Q2", "decision": "drop", "issues": ["repeat"]})),
            json.dumps(reply()),  # the top-up: everything kept
        ]
    )  # fmt: skip
    drafter = ScriptedRunner([_draft_reply(40)])
    target, report = review_topic(
        reviewer,
        drafter,
        log,
        bundle=JSS1,
        generated=generated,
        source_text="Fractions.",
        source={"training_allowed": "unknown"},
        out_dir=tmp_path / "reviewed",
    )

    assert "Usable." in report, report
    # 25 kept + 3 dropped at first; the 3 replacements were reviewed and kept.
    assert "| jss1_equivalent_fractions | 28 | 0 | 3 | 1 ex, 2 Q | 10/10 | 18/18 |" in (
        report
    )
    assert "Fill the gap: 1/2 = ?/2." not in target.read_text()
    assert target.with_suffix(".review.md").exists()
    # The reviewer saw the other concepts, the drafter was told what was dropped.
    assert "Comparing and ordering fractions" in reviewer.prompts[0]
    assert "Fill the gap: 1/2 = ?/2." in drafter.prompts[0]

    verdicts = [
        json.loads(line)
        for line in (tmp_path / "log" / "verdicts.jsonl").read_text().splitlines()
    ]
    reviews = [i for v in verdicts for i in v["items"] if i["kind"] == "review"]
    assert sum(not i["kept"] for i in reviews) == 3
    assert {"off_topic", "repeat", "wording"} <= {
        r for i in reviews for r in i["reasons"]
    }


# ---------------------------------------------------------------------------
# Retries


def test_dropped_connections_are_retried(monkeypatch) -> None:
    calls = []

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"ok": true}'

    def urlopen(request, timeout):
        calls.append(request.full_url)

        if len(calls) < 3:
            raise urllib.error.URLError(ConnectionResetError(104, "reset"))

        return Reply()

    monkeypatch.setattr(runners.urllib.request, "urlopen", urlopen)
    url = "https://api.cloudflare.com/client/v4/accounts/SECRET/ai/run/@cf/m"

    assert runners.http_post_json(url, {}, {}, 5, delays=(0, 0)) == {"ok": True}
    assert len(calls) == 3

    calls.clear()
    monkeypatch.setattr(
        runners.urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(OSError("down")),
    )

    try:
        runners.http_post_json(url, {}, {}, 5, delays=(0,))
    except RunnerError as exc:
        # The account ID never goes into an error (or a report).
        assert "SECRET" not in str(exc) and "@cf/m" in str(exc)
    else:
        raise AssertionError("expected a RunnerError")


def test_review_topic_only_reviews_the_concepts_asked_for(tmp_path: Path) -> None:
    log = GenerationLog(tmp_path / "log")
    generated, _ = generate_topic(
        ScriptedRunner([_draft_reply(1)]),
        log,
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="Fractions.",
        source={},
        out_dir=tmp_path / "gen",
    )
    reviewer = ScriptedRunner([])
    # Hand-written concepts copied from the bundle are never reviewed.
    _, report = review_topic(
        reviewer,
        None,
        log,
        bundle=JSS1,
        generated=generated,
        source_text="Fractions.",
        source={},
        out_dir=tmp_path / "reviewed",
        concept_ids=["jss1_comparing_fractions"],
    )

    assert reviewer.prompts == []
    assert "Usable." in report


def test_compare_models_scores_each_candidate(tmp_path: Path) -> None:
    from tools.generate.compare import compare_models

    good = ScriptedRunner([_draft_reply(1)], model="@cf/test/good")
    broken = ScriptedRunner([], model="@cf/test/broken")
    judge = ScriptedRunner(
        [json.dumps(reply({"id": "Q1", "decision": "drop", "issues": ["off_topic"]}))]
    )
    scores, report = compare_models(
        [good, broken],
        judge,
        GenerationLog(tmp_path / "log"),
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="Fractions.",
        source={},
        out_dir=tmp_path / "compare",
    )

    first, second = scores
    assert first.concepts == 1 and first.check_rate == 1.0
    assert first.review["drop"] == 1 and first.issues["off_topic"] == 1
    assert first.usable["questions"] == 17 and first.usable["examples"] == 10
    assert second.concepts == 0 and second.errors
    assert "| @cf/test/good | 100% | 27 / 0 / 1 | 10 | 17 |" in report
    assert (tmp_path / "compare" / "good" / "03-fractions.toml").exists()
    assert (tmp_path / "compare" / "comparison.md").exists()


def test_offline_reviewer_asks_gpt_oss_for_low_thinking(monkeypatch) -> None:
    from tools.generate.review import reviewer_from_name

    sent = []

    def transport(url, body, headers, timeout):
        sent.append(body)
        return {"message": {"content": "{}"}, "prompt_eval_count": 1, "eval_count": 1}

    runner = reviewer_from_name("ollama")
    runner.transport = transport
    runner.complete("s", "p", max_tokens=10)

    assert runner.model == "gpt-oss:20b"
    assert sent[0]["think"] == "low"
