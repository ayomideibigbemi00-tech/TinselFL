"""Model runners: one small interface, several places to run the same model.

The generator never talks to a provider directly. It asks a ``ModelRunner``
for a completion, so the same open-weight model can run on Cloudflare Workers
AI, on a local Ollama process, or anywhere else later, without changing the
pipeline. ``FallbackRunner`` tries runners in order, so one runner going down
only means the next one is used.

Only the standard library is used, so the tool runs on any machine with
Python and no extra installs.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

# Gemma 4 26B-A4B, Apache 2.0. The same weights are published for local use,
# so Tinsel never depends on one provider to keep running it. (Qwen3 30B-A3B
# was the first choice; Cloudflare retired it on 2026-11-20, which is exactly
# why the runner and model are settings, not code.)
DEFAULT_CLOUDFLARE_MODEL = "@cf/google/gemma-4-26b-a4b-it"
DEFAULT_OLLAMA_MODEL = "gemma4:26b"
# Thinking aloud spends the output budget before any JSON is written, and
# Tinsel's own checks do the verifying, so it is switched off by default.
DEFAULT_CLOUDFLARE_OPTIONS: dict = {"chat_template_kwargs": {"enable_thinking": False}}
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
# Ollama's own default context (a few thousand tokens) would cut off our
# prompts and long replies; 16k holds a concept's prompt and reply. Set
# OLLAMA_NUM_CTX to change it (more needs more RAM).
DEFAULT_OLLAMA_CONTEXT = 16384

# Cloudflare bills Workers AI in "neurons". Per million (input, output) tokens,
# from https://developers.cloudflare.com/workers-ai/platform/pricing/
# (checked 2026-12-11). Used only to report quota use; unknown models report 0.
NEURONS_PER_MILLION_TOKENS: dict[str, tuple[int, int]] = {
    "@cf/qwen/qwen3-30b-a3b-fp8": (4_625, 30_475),  # retired 2026-11-20
    "@cf/google/gemma-4-26b-a4b-it": (9_091, 27_273),
    "@cf/openai/gpt-oss-120b": (31_818, 68_182),
    # Candidates compared in December 2026 (catalog prices x 90,909).
    "@cf/openai/gpt-oss-20b": (18_182, 27_273),
    "@cf/zai-org/glm-4.7-flash": (5_500, 36_364),
    "@cf/qwen/qwen3.8-27b": (40_909, 290_909),
    "@cf/mistralai/mistral-small-3.1-24b-instruct": (31_909, 50_455),
}
FREE_NEURONS_PER_DAY = 10_000


class RunnerError(RuntimeError):
    """A runner could not produce a completion."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0

    def __add__(self, other: Usage) -> Usage:
        return Usage(
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
        )


@dataclass(frozen=True)
class Completion:
    text: str
    runner: str
    model: str
    usage: Usage = field(default_factory=Usage)
    seconds: float = 0.0
    # Neurons the provider reported, when it reports them (Workers AI does).
    neurons: float | None = None


class ModelRunner(Protocol):
    name: str
    model: str

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        """Return the model's reply to one system + user message."""


def estimate_neurons(model: str, usage: Usage) -> float:
    """Neurons from the published price list, for runs whose provider did
    not report them."""

    rates = NEURONS_PER_MILLION_TOKENS.get(model)

    if rates is None:
        return 0.0

    return (usage.input_tokens * rates[0] + usage.output_tokens * rates[1]) / 1e6


# Posts JSON and returns the decoded JSON reply. Swapped out in tests.
Transport = Callable[[str, dict, dict[str, str], float], dict]


RETRY_DELAYS = (5.0, 20.0)  # seconds before the 2nd and 3rd attempt


def _where(url: str) -> str:
    """The host and model of a URL, without the account ID in its path."""

    parts = urllib.parse.urlsplit(url)
    model = parts.path.split("/ai/run/")[-1] if "/ai/run/" in parts.path else ""
    return f"{parts.netloc} {model}".strip()


def http_post_json(
    url: str,
    body: dict,
    headers: dict[str, str],
    timeout: float,
    delays: tuple[float, ...] = RETRY_DELAYS,
) -> dict:
    """POST JSON and return the JSON reply. A dropped connection, a time-out,
    HTTP 429 or a 5xx answer is retried after each of ``delays``."""

    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    where = _where(url)

    for attempt in range(len(delays) + 1):
        last = attempt == len(delays)

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            if not last and (exc.code == 429 or exc.code >= 500):
                time.sleep(delays[attempt])
                continue

            detail = exc.read().decode(errors="replace")[:500]
            raise RunnerError(f"{where} answered HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if not last:
                time.sleep(delays[attempt])
                continue

            raise RunnerError(f"Could not reach {where}: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise RunnerError(f"{where} did not answer with JSON") from exc

    raise AssertionError("unreachable")


def _messages(system: str, prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]


@dataclass
class CloudflareRunner:
    """Workers AI over its REST API. Needs an account ID and an API token
    with Workers AI permission (free plan: 10,000 neurons a day, no card)."""

    account_id: str
    api_token: str
    model: str = DEFAULT_CLOUDFLARE_MODEL
    timeout: float = 600.0
    transport: Transport = http_post_json
    options: dict = field(default_factory=lambda: dict(DEFAULT_CLOUDFLARE_OPTIONS))
    name: str = "cloudflare"

    @classmethod
    def from_environment(cls, model: str | None = None) -> CloudflareRunner:
        account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()

        if not account_id or not api_token:
            raise RunnerError(
                "Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN to use "
                "Cloudflare Workers AI"
            )

        return cls(account_id, api_token, model or DEFAULT_CLOUDFLARE_MODEL)

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.account_id}/ai/run/{self.model}"
        )
        started = time.monotonic()
        reply = self.transport(
            url,
            {
                "messages": _messages(system, prompt),
                "max_tokens": max_tokens,
                **self.options,
            },
            {"Authorization": f"Bearer {self.api_token}"},
            self.timeout,
        )

        if not reply.get("success", False):
            raise RunnerError(f"Workers AI refused the request: {reply.get('errors')}")

        result = reply.get("result") or {}
        text = result.get("response")
        finish = ""

        # Newer models answer in the OpenAI chat format instead.
        if text is None and result.get("choices"):
            choice = result["choices"][0]
            text = (choice.get("message") or {}).get("content")
            finish = choice.get("finish_reason") or ""

        if not isinstance(text, str) or not text.strip():
            hint = " (the output limit ran out first)" if finish == "length" else ""
            raise RunnerError(f"Workers AI returned an empty reply{hint}")

        usage = result.get("usage") or {}
        neurons = usage.get("neurons")
        return Completion(
            text=text,
            runner=self.name,
            model=self.model,
            usage=Usage(
                int(usage.get("prompt_tokens", 0)),
                int(usage.get("completion_tokens", 0)),
            ),
            seconds=time.monotonic() - started,
            neurons=float(neurons) if isinstance(neurons, int | float) else None,
        )


@dataclass
class OllamaRunner:
    """A model running on this machine (or one on the local network) through
    Ollama. Same open weights, no account and no internet needed once the
    model is downloaded."""

    model: str = DEFAULT_OLLAMA_MODEL
    host: str = DEFAULT_OLLAMA_HOST
    # A PC without a big GPU writes a few tokens a second, so a long reply
    # can take most of an hour.
    timeout: float = 3600.0
    transport: Transport = http_post_json
    name: str = "ollama"
    # False for most models; gpt-oss only takes a level ("low" is its least).
    think: bool | str = False
    context: int = DEFAULT_OLLAMA_CONTEXT

    @classmethod
    def from_environment(cls, model: str | None = None) -> OllamaRunner:
        host = os.environ.get("OLLAMA_HOST", DEFAULT_OLLAMA_HOST).strip()

        if not host.startswith(("http://", "https://")):
            host = f"http://{host}"

        context = os.environ.get("OLLAMA_NUM_CTX", "").strip()

        return cls(
            model or DEFAULT_OLLAMA_MODEL,
            host.rstrip("/"),
            context=int(context) if context.isdigit() else DEFAULT_OLLAMA_CONTEXT,
        )

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        started = time.monotonic()
        # The reply must fit in the context after the prompt (about 3
        # characters a token), or Ollama would drop the prompt's start.
        room = self.context - (len(system) + len(prompt)) // 3
        reply = self.transport(
            f"{self.host}/api/chat",
            {
                "model": self.model,
                "messages": _messages(system, prompt),
                "stream": False,
                "think": self.think,
                "options": {
                    "num_predict": min(max_tokens, max(1024, room)),
                    "num_ctx": self.context,
                },
            },
            {},
            self.timeout,
        )
        text = (reply.get("message") or {}).get("content")

        if not isinstance(text, str) or not text.strip():
            raise RunnerError("Ollama returned an empty reply")

        return Completion(
            text=text,
            runner=self.name,
            model=self.model,
            usage=Usage(
                int(reply.get("prompt_eval_count", 0)),
                int(reply.get("eval_count", 0)),
            ),
            seconds=time.monotonic() - started,
        )


@dataclass
class FallbackRunner:
    """Try each runner in turn; the first that answers wins."""

    runners: Sequence[ModelRunner]
    name: str = "fallback"

    @property
    def model(self) -> str:
        return " | ".join(runner.model for runner in self.runners)

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        failures = []

        for runner in self.runners:
            try:
                return runner.complete(system, prompt, max_tokens=max_tokens)
            except RunnerError as exc:
                failures.append(f"{runner.name}: {exc}")

        raise RunnerError("Every runner failed. " + " / ".join(failures))


def runner_from_name(name: str, model: str | None = None) -> ModelRunner:
    """``cloudflare``, ``ollama`` or ``auto`` (Cloudflare when its settings are
    present, then the local Ollama copy)."""

    if name == "cloudflare":
        return CloudflareRunner.from_environment(model)

    if name == "ollama":
        return OllamaRunner.from_environment(model)

    if name == "auto":
        runners: list[ModelRunner] = []

        try:
            runners.append(CloudflareRunner.from_environment())
        except RunnerError:
            pass

        runners.append(OllamaRunner.from_environment())
        return FallbackRunner(runners)

    raise RunnerError(f"Unknown runner {name!r}; use cloudflare, ollama or auto")
