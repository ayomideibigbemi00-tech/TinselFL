"""The content worker, with scripted models and a fake server."""

import json
import re
import tomllib

from tinsel_edu.content_jobs import id_prefix
from tools.generate.__main__ import models_from_spec
from tools.generate.datalog import GenerationLog
from tools.generate.runners import Completion, FallbackRunner, RunnerError
from tools.generate.worker import (
    JobProblem,
    build_topic,
    outline_topic,
    run,
    scheme_text,
    teacher_lessons,
)

JOB = {
    "job_id": "demo_school.job_0123456789abcdef",
    "class_level": "jss1",
    "subject": "Mathematics",
    "term": 1,
    "title": "Estimation in the market",
    "brief": {
        "details": ["Rounding prices", "Estimating totals"],
        "other_topics": ["Whole numbers", "Fractions"],
    },
    "training_allowed": True,
}

OUTLINE = {
    "topics": [
        {
            "id": "jss1_mathematics_topic_estimation",
            "name": "Estimation",
            "description": "Rounding and estimating.",
            "concepts": [
                {
                    "id": "jss1_rounding_prices",
                    "name": "Rounding prices",
                    "prerequisites": ["jss1_large_numbers"],
                },
                {
                    "id": "jss1_estimating_totals",
                    "name": "Estimating totals",
                    "prerequisites": ["jss1_rounding_prices"],
                },
            ],
        }
    ]
}


class Scripted:
    """A model that gives fixed replies, then raises when it runs out."""

    name = "scripted"
    model = "scripted-1"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    def complete(self, system, prompt, *, max_tokens):
        self.prompts.append(prompt)

        if not self.replies:
            raise RunnerError("offline")

        return Completion(self.replies.pop(0), self.name, self.model)


class FakeServer:
    def __init__(self, jobs):
        self.jobs = list(jobs)
        self.calls = []

    def claim(self):
        return self.jobs.pop(0) if self.jobs else None

    def complete(self, job_id, topic_toml, records):
        self.calls.append(("complete", job_id))
        return {"status": "done"}

    def fail(self, job_id, reason, records, *, retry):
        self.calls.append(("fail", job_id, retry, len(records)))


def test_the_models_see_the_topic_and_what_it_is_not():
    text = scheme_text(JOB)

    assert "Class: JSS1" in text
    assert "Term: first term" in text
    assert "- Rounding prices" in text
    assert "NOT part of this topic): Whole numbers; Fractions" in text


def test_outline_ids_are_made_unique_to_the_job(tmp_path):
    runner = Scripted(json.dumps(OUTLINE))
    log = GenerationLog(tmp_path)
    known = {"jss1_large_numbers": "Large numbers"}

    topic = outline_topic(
        runner, log, "run_1", JOB, subject_id="jss1_mathematics", known=known
    )

    prefix = id_prefix("jss1", JOB["job_id"])
    assert topic["topic"]["id"] == prefix + "topic"
    assert topic["topic"]["name"] == "Estimation in the market"
    assert [c["id"] for c in topic["concepts"]] == [
        prefix + "rounding_prices",
        prefix + "estimating_totals",
    ]
    assert topic["concepts"][0]["prerequisites"] == ["jss1_large_numbers"]
    assert topic["concepts"][1]["prerequisites"] == [prefix + "rounding_prices"]
    assert (tmp_path / "drafts.jsonl").exists()


def test_a_bad_outline_is_a_content_problem(tmp_path):
    bad = {"topics": [{"name": "x", "concepts": [{"id": "Bad Id", "name": "x"}]}]}

    try:
        outline_topic(
            Scripted(json.dumps(bad)),
            GenerationLog(tmp_path),
            "run_1",
            JOB,
            subject_id="jss1_mathematics",
            known={},
        )
    except JobProblem as exc:
        assert "failed its checks" in str(exc)
    else:
        raise AssertionError("expected a JobProblem")


def test_offline_models_hand_the_job_back_with_the_drafts():
    # The outline works, then the model goes away mid-draft.
    result = build_topic(JOB, Scripted(json.dumps(OUTLINE)), Scripted())

    assert result.unreachable == "offline"
    assert result.topic_toml == ""
    assert any(r["file"] == "drafts.jsonl" for r in result.records)


def test_a_run_stops_when_the_models_are_offline():
    server = FakeServer([JOB, {**JOB, "job_id": "demo_school.job_2"}])

    summary = run(server, Scripted(), Scripted(), max_jobs=5, say=lambda _: None)

    assert summary.handed_back == 1 and summary.claimed == 1
    assert server.calls == [("fail", JOB["job_id"], True, 1)]
    assert "unreachable" in summary.stopped


def test_a_run_moves_on_after_a_content_problem():
    server = FakeServer([JOB])

    summary = run(
        server, Scripted("not json"), Scripted(), max_jobs=5, say=lambda _: None
    )

    assert summary.failed == 1
    assert server.calls[0][:3] == ("fail", JOB["job_id"], False)
    assert summary.stopped == "nothing waiting"


def test_model_lists_are_tried_in_order(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "b")

    runner = models_from_spec("cloudflare:@cf/one, ollama:gemma4:26b")

    assert isinstance(runner, FallbackRunner)
    assert [r.model for r in runner.runners] == ["@cf/one", "gemma4:26b"]
    assert models_from_spec("ollama").model == "gemma4:26b"


# ---------------------------------------------------------------------------
# A teacher's lesson note (Mathematics)

NOTE_JOB = {
    **JOB,
    "brief": {
        **JOB["brief"],
        "note": {
            "note_id": "note_1",
            "title": "Estimation",
            "paragraphs": [
                (
                    "Rounding prices\nTo round a price to the nearest hundred "
                    "naira, look at the tens digit."
                ),
                (
                    "Estimating totals\nTo estimate a total, round every price "
                    "first, then add the rounded prices."
                ),
            ],
        },
    },
}


def maths_reply() -> str:
    from tests.test_generate import _good_reply

    return _good_reply()


def keep_everything(prompt: str) -> str:
    ids = re.findall(r"^([EQ]\d+)\b", prompt, re.MULTILINE)
    return json.dumps({"items": [{"id": i, "decision": "keep"} for i in ids]})


class FnModel(Scripted):
    def __init__(self, reply):
        super().__init__()
        self.reply = reply

    def complete(self, system, prompt, *, max_tokens):
        self.prompts.append(prompt)
        return Completion(self.reply(system, prompt), self.name, self.model)


def test_a_maths_note_is_the_lesson_and_the_rest_is_written():
    drafter = FnModel(
        lambda system, prompt: (
            json.dumps(OUTLINE) if "scheme of work" in system else maths_reply()
        )
    )
    reviewer = FnModel(lambda system, prompt: keep_everything(prompt))

    result = build_topic(NOTE_JOB, drafter, reviewer)

    assert result.problem == "" and result.unreachable == "", result.problem
    data = tomllib.loads(result.topic_toml)
    first, second = data["concepts"]
    assert [lesson["title"] for lesson in first["lessons"]] == [
        "Your teacher's notes: Rounding prices"
    ]
    assert "tens digit" in first["lessons"][0]["body"]
    assert "rounded prices" in second["lessons"][0]["body"]
    assert len(first["examples"]) == 10 and len(first["questions"]) >= 15
    outline, *drafts = drafter.prompts
    assert "The teacher's lesson note for this topic" in outline
    assert all("lessons" not in p.split("Write ", 1)[1].split("\n")[0] for p in drafts)
    assert "The teacher's lesson for this concept" in drafts[0]


def test_only_concepts_the_note_covers_take_its_words():
    lessons = teacher_lessons(
        {"brief": {"note": {"paragraphs": ["Rounding to the nearest ten."]}}},
        [
            {"id": "a", "name": "Rounding", "description": "nearest ten"},
            {"id": "b", "name": "Totals", "description": "adding"},
        ],
    )

    assert list(lessons) == ["a"]
    assert teacher_lessons(JOB, [{"id": "a", "name": "x"}]) == {}
