"""Add generated worked examples and questions to curriculum bundles.

Hand-written items stay as they are. Generated items carry
``generated = true`` and are replaced on every run, so running this again
gives the same files. Every concept ends up with its worked examples and its
questions sorted from easiest to hardest.

    python -m tools.curriculum.expand curricula/nerdc/jss1-mathematics
    python -m tools.curriculum.expand --check curricula/nerdc/jss1-mathematics
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import random
import sys
import tomllib
from pathlib import Path

from tinsel_edu.notation import powers_as_superscripts

from .qlib import Extra, prompt_key
from .tomlio import dump_topic

MIN_EXAMPLES = 10
MIN_QUESTIONS = 15


def generators_for(bundle: Path) -> dict:
    module_name = bundle.name.replace("-", "_")
    module = importlib.import_module(f"tools.curriculum.generators.{module_name}")
    return module.GENERATORS


def _rank_handwritten(examples: list[dict]) -> None:
    """Give hand-written examples (which come first in a lesson) low,
    rising difficulties if they have none yet."""

    for position, example in enumerate(examples):
        example.setdefault("difficulty", round(0.1 + 0.05 * position, 2))


def _question_key(item: dict) -> str:
    """Two questions are the same if their prompts match, and (for multiple
    choice) their options match too: 'Which of these is prime?' may be asked
    again with different numbers."""

    options = ",".join(sorted(item.get("options", [])))
    return prompt_key(item["prompt"]) + "|" + options


def _repeats(extra: Extra, questions: list[dict]) -> str | None:
    known = {_question_key(item) for item in questions}

    for item in extra.questions:
        key = _question_key(item)

        if key in known:
            return item["prompt"]

        known.add(key)

    return None


def _generate(concept_id: str, generator, seed: str, questions: list[dict]) -> Extra:
    """Run a generator, steering it away from the hand-written prompts. Older
    generators can't take a list to avoid, so on a clash they are run again
    with the next seed (still deterministic)."""

    handwritten = [item["prompt"] for item in questions]
    takes_avoid = "avoid" in inspect.signature(generator).parameters

    for attempt in range(20):
        rng = random.Random(seed if attempt == 0 else f"{seed}#{attempt}")
        extra: Extra = (
            generator(rng, avoid=handwritten) if takes_avoid else generator(rng)
        )
        repeated = _repeats(extra, questions)

        if repeated is None:
            return extra

    raise ValueError(f"{concept_id}: repeated prompt {repeated!r}")


def expand_concept(concept: dict, generator, seed: str) -> None:
    examples = [
        item for item in concept.get("examples", []) if not item.get("generated")
    ]
    questions = [
        item for item in concept.get("questions", []) if not item.get("generated")
    ]
    _rank_handwritten(examples)

    extra = _generate(concept["id"], generator, seed, questions)

    examples = sorted(examples + extra.examples, key=lambda item: item["difficulty"])
    questions = sorted(questions + extra.questions, key=lambda item: item["difficulty"])

    if len(examples) < MIN_EXAMPLES or len(questions) < MIN_QUESTIONS:
        raise ValueError(
            f"{concept['id']}: {len(examples)} examples and {len(questions)} "
            f"questions; need {MIN_EXAMPLES} and {MIN_QUESTIONS}"
        )

    concept["examples"] = examples
    concept["questions"] = questions


def expand_bundle(bundle: Path, *, check: bool) -> list[Path]:
    generators = generators_for(bundle)
    changed: list[Path] = []
    seen: set[str] = set()

    for path in sorted((bundle / "topics").glob("*.toml")):
        original = path.read_text(encoding="utf-8")
        data = tomllib.loads(original)

        for concept in data.get("concepts", []):
            concept_id = concept["id"]
            seen.add(concept_id)

            if concept_id not in generators:
                examples = [
                    item
                    for item in concept.get("examples", [])
                    if not item.get("generated")
                ]
                questions = [
                    item
                    for item in concept.get("questions", [])
                    if not item.get("generated")
                ]
                if len(examples) >= MIN_EXAMPLES and len(questions) >= MIN_QUESTIONS:
                    _rank_handwritten(examples)
                    concept["examples"] = sorted(
                        examples, key=lambda item: item["difficulty"]
                    )
                    concept["questions"] = sorted(
                        questions, key=lambda item: item["difficulty"]
                    )
                    continue
                raise ValueError(f"No generator for {concept_id}")

            expand_concept(concept, generators[concept_id], concept_id)

        # Powers are written as superscripts everywhere (2³, not 2^3), the
        # way the rest of the content writes them.
        output = powers_as_superscripts(dump_topic(data))

        if output != original:
            changed.append(path)

            if not check:
                path.write_text(output, encoding="utf-8")

    unused = set(generators) - seen

    if unused:
        raise ValueError(f"Generators for unknown concepts: {sorted(unused)}")

    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bundles", nargs="+", type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if any file would change, instead of writing",
    )
    args = parser.parse_args(argv)
    changed = []

    for bundle in args.bundles:
        changed += expand_bundle(bundle, check=args.check)

    for path in changed:
        print(("would change " if args.check else "wrote ") + str(path))

    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
