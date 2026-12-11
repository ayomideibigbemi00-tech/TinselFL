"""Prompts for drafting curriculum content. Versioned, because every draft in
the training-data log records which prompt produced it."""

from __future__ import annotations

import json
from dataclasses import dataclass

PROMPT_VERSION = "m1-2026-12-11"

SYSTEM = """You write maths teaching material for Tinsel, a learning app for \
Nigerian secondary school students. Many learners struggle with maths and \
read English as a second language.

Style:
- Simple English. Short sentences, under 20 words each.
- One idea per sentence. Explain every step; never skip a step.
- Nigerian everyday settings: naira (₦), markets, school, family, local foods \
and names.
- Write every piece of text in your own words.

Two versions of each lesson and worked example:
- "body" is the Simplified version: very plain, slow, for learners who struggle.
- "regular" is the Regular version: shorter and more compact, for confident \
learners.

Maths rules (your answers are checked by a computer, and wrong items are thrown \
away):
- Every numeric answer needs "check": an arithmetic expression that computes \
the answer. Use only numbers, + - * / ** and brackets. Example: answer "3/4", \
check "36/48".
- Write answers as plain numbers: 12, -3, 0.25, or a fraction like 3/4 in \
lowest terms. No units, no words, no commas in the answer.
- short_answer questions must have a numeric answer.
- multiple_choice questions have 4 options. Exactly one option is correct. \
The answer must be copied exactly from the options and must be a number.
- true_false questions have answer "True" or "False" and a check of the form \
"expression == expression", e.g. "3/4 == 0.75".
- Every sum you write in text as "a op b = c" must be correct.

Reply with one JSON object only. No other text."""


@dataclass(frozen=True)
class ConceptBrief:
    concept_id: str
    name: str
    description: str
    class_level: str
    subject: str
    topic: str
    alignment: str
    prerequisites: tuple[str, ...] = ()
    source_text: str = ""


_SHAPE = {
    "lessons": [{"title": "...", "body": "...", "regular": "..."}],
    "examples": [
        {
            "title": "...",
            "body": "Question, numbered steps, then 'Answer: ...'",
            "regular": "...",
            "answer": "number",
            "check": "expression",
            "difficulty": 0.1,
        }
    ],
    "questions": [
        {
            "prompt": "...",
            "type": "short_answer | multiple_choice | true_false",
            "options": ["only for multiple_choice"],
            "answer": "...",
            "check": "...",
            "difficulty": 0.1,
        }
    ],
}


def concept_prompt(
    brief: ConceptBrief,
    *,
    lessons: int,
    examples: int,
    questions: int,
    avoid: list[str] | None = None,
    feedback: list[str] | None = None,
) -> str:
    lines = [
        f"Class: {brief.class_level.upper()}. Subject: {brief.subject}.",
        f"Topic: {brief.topic}. Curriculum alignment: {brief.alignment}.",
        f"Concept: {brief.name}. {brief.description}",
    ]

    if brief.prerequisites:
        lines.append(
            "Learners have already studied: " + "; ".join(brief.prerequisites) + "."
        )

    if brief.source_text:
        lines += ["", "What the school's curriculum says:", brief.source_text]

    wanted = []

    if lessons:
        wanted.append(f"{lessons} lessons")

    if examples:
        wanted.append(f"{examples} worked examples")

    if questions:
        wanted.append(f"{questions} questions")

    lines += [
        "",
        "Write " + ", ".join(wanted) + " for this concept only.",
        (
            "Order worked examples and questions from easiest to hardest. "
            "Difficulty runs from 0.05 (very easy) to 0.95 (hardest), rising."
        ),
        "Mix question types, mostly short_answer and multiple_choice.",
    ]

    if avoid:
        lines += ["", "Do not repeat these existing questions:"]
        lines += [f"- {prompt}" for prompt in avoid[:40]]

    if feedback:
        lines += ["", "Earlier drafts were rejected for these reasons. Avoid them:"]
        lines += [f"- {reason}" for reason in feedback[:20]]

    lines += [
        "",
        "Use exactly this JSON shape (leave out any list you were not asked for):",
        json.dumps(_SHAPE, ensure_ascii=False, indent=1),
    ]
    return "\n".join(lines)


OUTLINE_SYSTEM = """You turn a school's scheme of work into a list of \
concepts for Tinsel, a learning app. A concept is one teachable idea that a \
learner can master in one or two lessons. Reply with one JSON object only."""


def outline_prompt(source_text: str, subject_id: str, known: dict[str, str]) -> str:
    """Ask for topics and concepts, with prerequisites drawn from concepts
    already known (earlier classes) or proposed in the same reply."""

    known_lines = [f"- {cid}: {name}" for cid, name in list(known.items())[:200]]
    shape = {
        "topics": [
            {
                "id": f"{subject_id}_topic_slug",
                "name": "...",
                "description": "...",
                "alignment": "Class · Theme · Scheme topic",
                "concepts": [
                    {
                        "id": "class_concept_slug",
                        "name": "...",
                        "description": "...",
                        "prerequisites": ["concept ids"],
                    }
                ],
            }
        ]
    }
    return "\n".join(
        [
            "Scheme of work:",
            source_text,
            "",
            "Concepts that already exist and may be used as prerequisites:",
            *(known_lines or ["(none)"]),
            "",
            (
                "Split the scheme into topics and concepts. IDs are lowercase "
                "with underscores and start with the class, e.g. jss1_. "
                "Prerequisites must be IDs from the list above or IDs you "
                "define. No cycles."
            ),
            "",
            "Use exactly this JSON shape:",
            json.dumps(shape, indent=1),
        ]
    )
