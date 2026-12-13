"""Write topic files back out in the same layout the authors use."""

from __future__ import annotations

import json

SEPARATOR = "# " + "-" * 75

TOPIC_KEYS = ("id", "name", "subject", "description", "alignment")
CONCEPT_KEYS = ("id", "name", "description", "alignment", "prerequisites")
LESSON_KEYS = ("title", "body", "regular")
EXAMPLE_KEYS = ("title", "body", "regular", "difficulty", "generated")
QUESTION_KEYS = (
    "prompt",
    "type",
    "options",
    "answer",
    "check",
    "working",
    "working_regular",
    # The lesson sentence a generated question tests (other subjects than
    # Maths); the loader ignores it.
    "source",
    "difficulty",
    "generated",
)


def _string(value: str) -> str:
    if "\n" in value:
        escaped = value.replace("\\", "\\\\").replace('"""', '""\\"')
        return f'"""\n{escaped}"""'
    return json.dumps(value, ensure_ascii=False)


def _value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_value(item) for item in value) + "]"
    raise TypeError(f"Can't write {value!r}")


def _table(header: str, data: dict, keys: tuple[str, ...]) -> list[str]:
    unknown = set(data) - set(keys)

    if unknown:
        raise ValueError(f"Unexpected keys {sorted(unknown)} in {header}")

    lines = [header]

    for key in keys:
        if key in data:
            lines.append(f"{key} = {_value(data[key])}")

    return lines


def dump_topic(data: dict) -> str:
    lines = _table("[topic]", data["topic"], TOPIC_KEYS)

    for concept in data.get("concepts", []):
        scalar = {
            key: value
            for key, value in concept.items()
            if key not in ("lessons", "examples", "questions")
        }
        lines += ["", SEPARATOR, ""]
        lines += _table("[[concepts]]", scalar, CONCEPT_KEYS)

        for name, keys in (
            ("lessons", LESSON_KEYS),
            ("examples", EXAMPLE_KEYS),
            ("questions", QUESTION_KEYS),
        ):
            for item in concept.get(name, []):
                lines.append("")
                lines += _table(f"[[concepts.{name}]]", item, keys)

    return "\n".join(lines) + "\n"
