"""Pull the JSON object out of a model's reply."""

from __future__ import annotations

import json
import re

_THINKING = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


class ParseError(ValueError):
    """The reply holds no usable JSON object."""


def extract_json(text: str) -> dict:
    """Return the first JSON object in ``text``.

    Reasoning models such as Qwen3 may think aloud in ``<think>`` tags, and
    many models wrap JSON in a code fence; both are tolerated.
    """

    cleaned = _THINKING.sub("", text).strip()
    fenced = _FENCE.search(cleaned)

    if fenced:
        cleaned = fenced.group(1).strip()

    start = cleaned.find("{")

    if start == -1:
        raise ParseError("The reply has no JSON object")

    try:
        value, _ = json.JSONDecoder().raw_decode(cleaned[start:])
    except json.JSONDecodeError as exc:
        raise ParseError(f"The reply's JSON is malformed: {exc.msg}") from exc

    if not isinstance(value, dict):
        raise ParseError("The reply's JSON is not an object")

    return value
