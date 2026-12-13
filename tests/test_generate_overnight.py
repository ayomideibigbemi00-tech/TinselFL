"""The worker's overnight mode (a PC left on), with a fake clock."""

import datetime

from test_generate_worker import JOB, FakeServer, Scripted

from tools.generate.__main__ import stop_time
from tools.generate.runners import OllamaRunner
from tools.generate.worker import run_until

LAGOS = datetime.timezone(datetime.timedelta(hours=1))


class Clock:
    def __init__(self, start: datetime.datetime):
        self.time = start
        self.sleeps: list[float] = []

    def now(self) -> datetime.datetime:
        return self.time

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.time += datetime.timedelta(seconds=seconds)


def at(hour: int, minute: int = 0, day: int = 13) -> datetime.datetime:
    return datetime.datetime(2026, 12, day, hour, minute, tzinfo=LAGOS)


def test_the_stop_time_is_the_next_time_the_clock_shows_it():
    assert stop_time("06:30", at(23)) == at(6, 30, day=14)
    assert stop_time("23:30", at(23)) == at(23, 30)
    assert stop_time("6:05", at(1)) == at(6, 5)


def test_a_bad_stop_time_is_refused():
    for text in ("6.30", "25:00", "soon", ""):
        try:
            stop_time(text, at(23))
        except ValueError as exc:
            assert "06:30" in str(exc)
        else:
            raise AssertionError(text)


def test_it_waits_when_nothing_is_queued_and_stops_on_time():
    clock = Clock(at(23))
    server = FakeServer([])

    summary = run_until(
        server,
        Scripted(),
        Scripted(),
        until=at(0, 30, day=14),
        idle_minutes=15,
        say=lambda _: None,
        now=clock.now,
        sleep=clock.sleep,
    )

    assert clock.sleeps == [900.0] * 6
    assert clock.time == at(0, 30, day=14)
    assert summary.claimed == 0
    assert summary.stopped == "reached the stop time"


def test_offline_models_hand_the_job_back_and_rest():
    clock = Clock(at(23))
    server = FakeServer([JOB])

    summary = run_until(
        server,
        Scripted(),  # no replies: the model is offline
        Scripted(),
        until=at(23, 20),
        idle_minutes=15,
        say=lambda _: None,
        now=clock.now,
        sleep=clock.sleep,
    )

    assert summary.handed_back == 1
    assert server.calls == [("fail", JOB["job_id"], True, 1)]
    assert clock.sleeps == [900.0, 300.0]


def test_a_server_that_does_not_answer_is_waited_for():
    clock = Clock(at(23))

    class Down(FakeServer):
        def claim(self):
            raise OSError("connection refused")

    messages = []
    summary = run_until(
        Down([]),
        Scripted(),
        Scripted(),
        until=at(23, 30),
        idle_minutes=15,
        say=messages.append,
        now=clock.now,
        sleep=clock.sleep,
    )

    assert summary.claimed == 0
    assert clock.sleeps == [900.0, 900.0]
    assert "could not be reached (OSError)" in messages[0]


def test_ollama_asks_for_a_context_long_enough(monkeypatch):
    sent = {}

    def transport(url, payload, headers, timeout):
        sent.update(payload)
        return {"message": {"content": "ok"}, "eval_count": 1}

    OllamaRunner(transport=transport).complete("s", "p", max_tokens=100)
    assert sent["options"] == {"num_predict": 100, "num_ctx": 16384}

    OllamaRunner(transport=transport).complete("s", "p" * 3000, max_tokens=16384)
    assert sent["options"] == {"num_predict": 16384 - 1000, "num_ctx": 16384}

    monkeypatch.setenv("OLLAMA_NUM_CTX", "32768")
    assert OllamaRunner.from_environment().context == 32768
    monkeypatch.setenv("OLLAMA_NUM_CTX", "lots")
    assert OllamaRunner.from_environment().context == 16384
