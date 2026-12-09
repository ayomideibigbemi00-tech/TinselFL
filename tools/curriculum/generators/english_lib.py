"""Helpers for subjects whose answers come from curated banks, not arithmetic.

A bank is a list of ``Item``s written by hand, each with its own difficulty
and a short explanation. ``bank`` turns a concept's bank into 10 worked
examples and 16 questions: it picks items spread across the difficulty range,
keeps examples and questions apart, and orders both lists from easiest to
hardest. Multiple-choice items list their options inside worked examples too,
so an example never refers to options the learner cannot see.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from ..qlib import Extra, prompt_key, worked

EXAMPLES = 10
QUESTIONS = 16


CAP = 0.97


@dataclass(frozen=True)
class Item:
    difficulty: float
    prompt: str
    answer: str
    why: Sequence[str]
    wrong: Sequence[str] = ()  # distractors; empty means short answer
    title: str | None = None
    truth: bool | None = None  # set for true/false items instead of answer

    def key(self) -> str:
        return (
            prompt_key(self.prompt) + "|" + ",".join(sorted([self.answer, *self.wrong]))
        )


def mc(
    difficulty: float,
    prompt: str,
    answer: str,
    wrong: Sequence[str],
    *why: str,
    title: str | None = None,
) -> Item:
    wrong = [w for w in dict.fromkeys(wrong) if w != answer]
    if len(wrong) < 3:
        raise ValueError(f"needs three distinct wrong options: {prompt}")
    return Item(
        round(min(difficulty, CAP), 2), prompt, answer, why, tuple(wrong[:3]), title
    )


def short(
    difficulty: float, prompt: str, answer: str, *why: str, title: str | None = None
) -> Item:
    return Item(round(min(difficulty, CAP), 2), prompt, answer, why, (), title)


def tf(
    difficulty: float, prompt: str, truth: bool, *why: str, title: str | None = None
) -> Item:
    return Item(
        round(min(difficulty, CAP), 2),
        prompt,
        "True" if truth else "False",
        why,
        (),
        title,
        truth,
    )


def _choose(rng: random.Random, items: Sequence[Item], count: int) -> list[Item]:
    """``count`` items spread evenly over the bank's difficulty range: sort by
    difficulty, cut into ``count`` equal slices and take one item at random
    from each slice."""

    ordered = sorted(items, key=lambda item: (item.difficulty, item.prompt))
    chosen = []

    for index in range(count):
        low = index * len(ordered) // count
        high = (index + 1) * len(ordered) // count
        chosen.append(ordered[rng.randrange(low, high)])

    return chosen


def bank(
    make: Callable[[], Iterable[Item]], title: str
) -> Callable[[random.Random], Extra]:
    def generate(rng: random.Random) -> Extra:
        items = list(make())
        keys = [item.key() for item in items]

        if len(set(keys)) != len(keys):
            raise ValueError(f"{title}: the bank repeats an item")
        if len(items) < EXAMPLES + QUESTIONS:
            raise ValueError(
                f"{title}: the bank has {len(items)} items; it needs {EXAMPLES + QUESTIONS}"
            )

        picked = _choose(rng, items, EXAMPLES + QUESTIONS)
        # every third pick becomes a worked example, from the easy end up,
        # until there are enough; the rest become questions
        examples = picked[::3][:EXAMPLES]
        taken = {id(item) for item in examples}
        rest = [item for item in picked if id(item) not in taken]
        examples += rest[: EXAMPLES - len(examples)]
        taken = {id(item) for item in examples}
        questions = [item for item in picked if id(item) not in taken]

        extra = Extra()

        for item in sorted(examples, key=lambda item: item.difficulty):
            prompt = item.prompt
            if item.wrong:
                options = [item.answer, *item.wrong]
                rng.shuffle(options)
                prompt = f"{prompt} Options: {'; '.join(options)}."
            extra.example(
                item.title or title,
                worked(prompt, item.why, item.answer),
                item.difficulty,
            )

        for item in sorted(questions, key=lambda item: item.difficulty):
            if item.truth is not None:
                extra.truth(item.prompt, item.truth, item.difficulty)
            elif item.wrong:
                extra.choice(item.prompt, item.answer, item.wrong, item.difficulty, rng)
            else:
                extra.short(item.prompt, item.answer, item.difficulty)

        return extra

    return generate
