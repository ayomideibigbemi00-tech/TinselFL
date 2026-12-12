"""The content generator: runners, parsing, verifiers, the training-data log
and the topic pipeline, all without calling a real model."""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tools.generate.datalog import GenerationLog
from tools.generate.outline import check_outline
from tools.generate.parse import ParseError, extract_json
from tools.generate.pipeline import Targets, generate_topic
from tools.generate.runners import (
    CloudflareRunner,
    Completion,
    FallbackRunner,
    OllamaRunner,
    RunnerError,
    Usage,
    estimate_neurons,
)
from tools.generate.verify import (
    false_sums,
    verify_example,
    verify_lesson,
    verify_question,
)

ROOT = Path(__file__).resolve().parents[1]
JSS1 = ROOT / "curricula" / "nerdc" / "jss1-mathematics"


@dataclass
class ScriptedRunner:
    """Returns prepared replies in order, recording every prompt."""

    replies: list[str]
    name: str = "scripted"
    model: str = "@cf/qwen/qwen3-30b-a3b-fp8"
    prompts: list[str] = field(default_factory=list)

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        self.prompts.append(prompt)

        if not self.replies:
            raise RunnerError("no more replies")

        return Completion(self.replies.pop(0), self.name, self.model, Usage(100, 200))


# ---------------------------------------------------------------------------
# Runners


def test_cloudflare_runner_reads_both_reply_formats() -> None:
    calls = []

    def transport(url, body, headers, timeout):
        calls.append((url, body, headers))
        return {
            "success": True,
            "result": {
                "response": "hi",
                "usage": {"prompt_tokens": 5, "completion_tokens": 7},
            },
        }

    runner = CloudflareRunner("acct", "secret", transport=transport)
    reply = runner.complete("sys", "user", max_tokens=50)
    assert reply.text == "hi"
    assert reply.usage == Usage(5, 7)
    url, body, headers = calls[0]
    assert url.endswith("/accounts/acct/ai/run/@cf/google/gemma-4-26b-a4b-it")
    assert body["chat_template_kwargs"] == {"enable_thinking": False}
    assert body["max_tokens"] == 50
    assert headers["Authorization"] == "Bearer secret"

    def chat_format(url, body, headers, timeout):
        return {
            "success": True,
            "result": {"choices": [{"message": {"content": "hello"}}]},
        }

    runner = CloudflareRunner("acct", "secret", transport=chat_format)
    assert runner.complete("s", "u", max_tokens=5).text == "hello"


def test_cloudflare_runner_needs_its_settings(monkeypatch) -> None:
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)

    with pytest.raises(RunnerError, match="CLOUDFLARE_ACCOUNT_ID"):
        CloudflareRunner.from_environment()


def test_cloudflare_runner_reports_refusals() -> None:
    def refused(url, body, headers, timeout):
        return {"success": False, "errors": [{"code": 5035}]}

    with pytest.raises(RunnerError, match="refused"):
        CloudflareRunner("a", "b", transport=refused).complete("s", "u", max_tokens=5)


def test_ollama_runner_and_fallback() -> None:
    def down(url, body, headers, timeout):
        raise RunnerError("connection refused")

    def local(url, body, headers, timeout):
        assert url == "http://localhost:11434/api/chat"
        assert body["stream"] is False
        return {"message": {"content": "ok"}, "prompt_eval_count": 3, "eval_count": 4}

    runner = FallbackRunner(
        [CloudflareRunner("a", "b", transport=down), OllamaRunner(transport=local)]
    )
    reply = runner.complete("s", "u", max_tokens=5)
    assert (reply.text, reply.runner, reply.usage) == ("ok", "ollama", Usage(3, 4))

    with pytest.raises(RunnerError, match="Every runner failed"):
        FallbackRunner([OllamaRunner(transport=down)]).complete("s", "u", max_tokens=5)


def test_neuron_estimate_uses_the_price_list() -> None:
    usage = Usage(1_000_000, 1_000_000)
    assert estimate_neurons("@cf/qwen/qwen3-30b-a3b-fp8", usage) == 4_625 + 30_475
    assert estimate_neurons("unknown", usage) == 0


# ---------------------------------------------------------------------------
# Parsing


def test_extract_json_tolerates_thinking_and_fences() -> None:
    text = '<think>{"no": 1}</think>Here:\n```json\n{"a": [1, 2]}\n```'
    assert extract_json(text) == {"a": [1, 2]}
    assert extract_json('noise {"b": 2} trailing') == {"b": 2}

    for bad in ("no json here", '{"a": ', "[1, 2]"):
        with pytest.raises(ParseError):
            extract_json(bad)


# ---------------------------------------------------------------------------
# Verifiers


def test_false_sums_finds_only_wrong_simple_sums() -> None:
    text = (
        "36 ÷ 12 = 3. Then 48 ÷ 12 = 4. So 3/4 = 6/8 and 3/4 = 0.75. "
        "2 + 3 × 4 = 14 is fine. 1,200 + 300 = 1,500. 7 × 8 = 54."
    )
    assert false_sums(text) == ["7 × 8 = 54"]
    assert false_sums("5 ÷ 0 = 0") == ["5 ÷ 0 = 0"]


def question(**fields) -> dict:
    return {"prompt": "What is 6 × 7?", "type": "short_answer", "answer": "42",
            "check": "6 * 7", "difficulty": 0.3} | fields  # fmt: skip


@pytest.mark.parametrize(
    ("fields", "check"),
    [
        ({"answer": "41"}, "answer"),
        ({"check": ""}, "answer"),
        ({"check": "import os"}, "answer"),
        ({"answer": "6/8", "check": "3/4"}, "answer"),
        ({"answer": "forty-two", "check": ""}, "answer"),
        ({"check": "42"}, "answer"),  # repeats the answer, proves nothing
        ({"check": "6 * 7 + 0 * 5"}, "answer"),  # 5 is not in the question
        ({"difficulty": 1.5}, "schema"),
        ({"type": "essay"}, "schema"),
    ],
)
def test_bad_short_answers_are_rejected(fields: dict, check: str) -> None:
    verdict = verify_question(question(**fields), set())
    assert not verdict.kept
    assert verdict.checks[check] is False


def test_good_short_answer_is_kept_with_its_check() -> None:
    seen: set[str] = set()
    verdict = verify_question(question(), seen)
    assert verdict.kept
    assert verdict.stored == {
        "prompt": "What is 6 × 7?",
        "type": "short_answer",
        "answer": "42",
        "check": "6 * 7",
        "difficulty": 0.3,
        "generated": True,
    }
    again = verify_question(question(prompt="what is 6 x 7"), seen)
    assert again.kept  # "x" is not "×", so not a duplicate
    duplicate = verify_question(question(prompt="WHAT is 6 × 7 ?"), seen)
    assert not duplicate.kept and duplicate.checks["duplicate"] is False


def test_multiple_choice_rules() -> None:
    base = {"prompt": "Which equals 2/3?", "type": "multiple_choice",
            "options": ["4/6", "3/4", "1/2", "2/5"], "answer": "4/6",
            "check": "2/3", "difficulty": 0.2}  # fmt: skip
    assert verify_question(base, set()).kept  # lowest terms is for typed answers

    two_right = base | {"options": ["4/6", "6/9", "1/2", "2/5"]}
    assert verify_question(two_right, set()).checks["options"] is False

    not_listed = base | {"answer": "8/12"}
    assert verify_question(not_listed, set()).checks["options"] is False

    worded = base | {"options": ["yes", "no", "maybe"], "answer": "yes"}
    assert not verify_question(worded, set()).kept

    wrong = base | {"check": "3/4"}
    assert verify_question(wrong, set()).checks["answer"] is False


def test_true_false_needs_a_checkable_claim() -> None:
    base = {"prompt": "3/4 = 0.75. True or false?", "type": "true_false",
            "answer": "True", "check": "3/4 == 0.75", "difficulty": 0.1}  # fmt: skip
    kept = verify_question(base, set())
    assert kept.kept and "check" not in kept.stored
    assert not verify_question(base | {"answer": "False"}, set()).kept
    assert not verify_question(base | {"check": "3/4"}, set()).kept


def test_examples_and_lessons() -> None:
    example = {"title": "Lowest terms", "body": "Reduce 36/48.\n"
               "36 ÷ 12 = 3 and 48 ÷ 12 = 4.\nAnswer: 3/4", "answer": "3/4", "check": "36/48",
               "difficulty": 0.2}  # fmt: skip
    verdict = verify_example(example)
    assert verdict.kept and verdict.stored["generated"] is True
    assert "answer" not in verdict.stored and "check" not in verdict.stored

    assert not verify_example(example | {"check": "36/40"}).kept
    assert not verify_example(example | {"check": "3/4"}).kept  # not worked out
    assert not verify_example(
        example | {"body": "Reduce 36/48. 36 ÷ 12 = 4.\nAnswer: 3/4"}
    ).kept
    assert not verify_example(example | {"body": "No answer stated."}).kept
    states_it_early = "Reduce 36/48.\nAnswer: 3/4 is wrong. Answer: 4/5"
    assert not verify_example(example | {"body": states_it_early}).kept

    lesson = {"title": "Halves", "body": "Cut an orange in two. Each part is 1/2."}
    assert verify_lesson(lesson).kept
    long = " ".join(["word"] * 30) + "."
    assert verify_lesson(lesson | {"body": long}).checks["reading_level"] is False


# ---------------------------------------------------------------------------
# Training-data log


def test_log_keeps_everything_and_exports(tmp_path: Path) -> None:
    log = GenerationLog(tmp_path / "log")
    run_id = log.start_run(
        command="test", bundle="b", runner="r", model="m", prompt_version="v",
        source={"training_allowed": "unknown"},
    )  # fmt: skip
    draft_id = log.record_draft(
        run_id, concept_id="c", round_number=1, system="s", prompt="p",
        completion=Completion("raw reply", "r", "m", Usage(1, 2)),
    )  # fmt: skip
    log.record_verdicts(draft_id, concept_id="c", verdicts=[], parse_error="bad")

    drafts = (tmp_path / "log" / "drafts.jsonl").read_text().splitlines()
    assert json.loads(drafts[0])["reply"] == "raw reply"

    manifest = log.export(tmp_path / "backup.zip")
    assert manifest["files"]["runs.jsonl"]["lines"] == 1

    with zipfile.ZipFile(tmp_path / "backup.zip") as archive:
        assert set(archive.namelist()) == {
            "runs.jsonl", "drafts.jsonl", "verdicts.jsonl", "manifest.json",
        }  # fmt: skip


# ---------------------------------------------------------------------------
# The topic pipeline, end to end with a scripted model


def _good_reply(start: int = 2) -> str:
    lessons = [
        {"title": "Same amount", "body": "1/2 and 2/4 are the same amount.",
         "regular": "Equivalent fractions name the same amount."},
        {"title": "Lowest terms", "body": "Divide top and bottom by the HCF."},
    ]  # fmt: skip
    examples = [
        {"title": f"Example {n}", "body": f"Find ?/{4 * n} = 1/4.\n"
         f"4 × {n} = {4 * n}, so the top is {n}.\nAnswer: {n}",
         "answer": str(n), "check": f"{4 * n} / 4", "difficulty": round(n / 20, 2)}
        for n in range(1, 13)
    ]  # fmt: skip
    questions = [
        {"prompt": f"Fill the gap: 1/2 = ?/{2 * n}.", "type": "short_answer",
         "answer": str(n), "check": f"{2 * n} / 2",
         "difficulty": round(0.05 + 0.04 * (n - start), 2)}
        for n in range(start, start + 20)
    ]  # fmt: skip
    questions[0]["answer"] = "999"  # one wrong answer, which must be dropped
    return json.dumps(
        {"lessons": lessons, "examples": examples, "questions": questions}
    )


def test_generate_topic_end_to_end(tmp_path: Path) -> None:
    original = (JSS1 / "topics" / "03-fractions.toml").read_bytes()
    runner = ScriptedRunner([f"<think>plan</think>{_good_reply()}"])
    log = GenerationLog(tmp_path / "log")
    target, report = generate_topic(
        runner,
        log,
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="Fractions: equivalent fractions; lowest terms.",
        source={"training_allowed": "unknown"},
        out_dir=tmp_path / "out",
        targets=Targets(),
    )

    assert "loads with every curriculum check passing" in report, report
    assert target.parent == tmp_path / "out" / "jss1-mathematics" / "topics"
    text = target.read_text()
    assert 'answer = "999"' not in text
    assert "Equivalent fractions name the same amount." in text
    assert target.with_suffix(".report.md").exists()
    # Learners' content in curricula/ is never touched.
    assert (JSS1 / "topics" / "03-fractions.toml").read_bytes() == original

    verdicts = [
        json.loads(line)
        for line in (tmp_path / "log" / "verdicts.jsonl").read_text().splitlines()
    ]
    rejected = [i for v in verdicts for i in v["items"] if not i["kept"]]
    assert len(rejected) == 1 and rejected[0]["checks"]["answer"] is False


def test_generate_topic_asks_again_for_a_shortfall(tmp_path: Path) -> None:
    short = json.loads(_good_reply())
    short["questions"] = short["questions"][:5]
    runner = ScriptedRunner(["not json", json.dumps(short), _good_reply(start=40)])
    _, report = generate_topic(
        runner,
        GenerationLog(tmp_path / "log"),
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="",
        source={},
        out_dir=tmp_path / "out",
    )
    assert len(runner.prompts) == 3
    assert "rejected for these reasons" in runner.prompts[1]
    assert "Write 18 questions" not in runner.prompts[2]  # only the shortfall
    assert "loads with every curriculum check passing" in report, report


def test_repeated_worked_examples_are_dropped(tmp_path: Path) -> None:
    reply = json.loads(_good_reply())
    reply["examples"][1] = dict(reply["examples"][0], title="Again")
    runner = ScriptedRunner([json.dumps(reply), _good_reply()])
    generate_topic(
        runner,
        GenerationLog(tmp_path / "log"),
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="",
        source={},
        out_dir=tmp_path / "out",
    )
    verdicts = [
        json.loads(line)
        for line in (tmp_path / "log" / "verdicts.jsonl").read_text().splitlines()
    ]
    reasons = [r for v in verdicts for i in v["items"] for r in i["reasons"]]
    assert "another worked example asks the same question" in reasons


def test_generate_topic_reports_an_unfinished_concept(tmp_path: Path) -> None:
    runner = ScriptedRunner(["not json"] * 3)
    _, report = generate_topic(
        runner,
        GenerationLog(tmp_path / "log"),
        bundle=JSS1,
        topic_id="jss1_fractions",
        concept_ids=["jss1_equivalent_fractions"],
        source_text="",
        source={},
        out_dir=tmp_path / "out",
    )
    assert "Not usable yet" in report


# ---------------------------------------------------------------------------
# Outlines


def test_check_outline_catches_unknown_prerequisites_and_cycles() -> None:
    reply = {
        "topics": [
            {
                "id": "jss1_fractions",
                "name": "Fractions",
                "concepts": [
                    {"id": "jss1_a", "name": "A", "prerequisites": ["jss1_b"]},
                    {"id": "jss1_b", "name": "B", "prerequisites": ["jss1_a"]},
                    {"id": "jss1_c", "name": "C", "prerequisites": ["nowhere"]},
                ],
            }
        ]
    }
    problems = check_outline(reply, {"jss1_hcf"}, "jss1_mathematics").problems
    assert "the prerequisites form a cycle" in problems
    assert "jss1_c needs unknown nowhere" in problems

    reply["topics"][0]["concepts"] = [
        {"id": "jss1_a", "name": "A", "prerequisites": ["jss1_hcf"]},
        {"id": "jss1_b", "name": "B", "prerequisites": ["jss1_a"]},
    ]
    assert check_outline(reply, {"jss1_hcf"}, "jss1_mathematics").problems == []


def test_claims_for_comparison_questions() -> None:
    larger = {"prompt": "Which is larger: 1/2 or 1/5?", "type": "multiple_choice",
              "options": ["1/2", "1/5", "1/9"], "answer": "1/2",
              "check": "1/2 > 1/5", "difficulty": 0.2}  # fmt: skip
    assert verify_question(larger, set()).kept
    # 2/5 > 1/5 too, so the claim does not single out the answer.
    loose = larger | {"options": ["1/2", "1/5", "2/5"]}
    assert verify_question(loose, set()).checks["options"] is False
    proper = {"prompt": "Which of these is a proper fraction?",
              "type": "multiple_choice", "options": ["5/2", "2/9", "9/4"],
              "answer": "2/9", "check": "2/9 < 1", "difficulty": 0.2}  # fmt: skip
    assert verify_question(proper, set()).kept

    tf = {"prompt": "Is 4/7 a proper fraction?", "type": "true_false",
          "answer": "True", "check": "4/7 < 1", "difficulty": 0.1}  # fmt: skip
    assert verify_question(tf, set()).kept
    assert not verify_question(tf | {"answer": "False"}, set()).kept


def test_numbers_sent_as_json_numbers_and_decimal_digits() -> None:
    q = {"prompt": "Convert 0.25 to a fraction in its simplest form.",
         "type": "short_answer", "answer": "1/4", "check": "25/100",
         "difficulty": 0.3}  # fmt: skip
    assert verify_question(q, set()).kept
    example = {"title": "Halves", "body": "Convert 1/2 to a decimal.\n"
               "1 ÷ 2 = 0.5\nAnswer: 0.5", "answer": 0.5, "check": "1/2",
               "difficulty": 0.1}  # fmt: skip
    assert verify_example(example).kept
    one_line = example | {"body": "Convert 1/2 to a decimal. Answer: 0.5"}
    assert verify_example(one_line | {"difficulty": "0.1"}).kept
    no_answer_field = {k: v for k, v in example.items() if k != "answer"}
    assert verify_example(no_answer_field).kept


def test_examples_with_claims() -> None:
    base = {"title": "Compare", "body": "Which is larger: 1/3 or 1/5?\n"
            "1/3 = 5/15 and 1/5 = 3/15.\nAnswer: 1/3", "answer": "1/3",
            "check": "1/3 > 1/5", "difficulty": 0.3}  # fmt: skip
    assert verify_example(base).kept
    assert not verify_example(base | {"check": "1/5 > 1/3"}).kept
    truth = base | {"body": "Is 1/3 larger than 1/5?\nYes.\nAnswer: True",
                    "answer": "True"}  # fmt: skip
    assert verify_example(truth).kept
    assert not verify_example(truth | {"answer": "False",
                              "body": "Is 1/3 larger than 1/5?\nAnswer: False"}).kept  # fmt: skip


def test_examples_must_open_with_their_question() -> None:
    base = {"title": "T", "body": "Reduce 4/8.\nAnswer: 1/2", "answer": "1/2",
            "check": "4/8", "difficulty": 0.1}  # fmt: skip
    assert verify_example(base).kept
    for opening in ("1. Look at 4/8.", "Step 1: Reduce 4/8."):
        assert not verify_example(base | {"body": f"{opening}\nAnswer: 1/2"}).kept


def test_false_sums_skips_continued_working() -> None:
    assert false_sums("7/4 = 7*3 / 4*3 = 21/12") == []
    assert false_sums("5 ÷ 2 = 2 remainder 1") == []
    assert false_sums("5 ÷ 2 = 2.") == ["5 ÷ 2 = 2"]
