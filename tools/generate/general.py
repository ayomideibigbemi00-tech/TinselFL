"""Content for subjects whose answers code cannot work out (English,
Science, Social Studies, ...).

Maths answers are computed in ``verify.py``. Here nothing can be computed,
so trust comes from four other places instead:

1. **Answer formats code can grade.** Only multiple choice and true/false,
   because the grader matches answers exactly and a typed sentence or word
   would mark right learners wrong.
2. **Grounding.** Every question quotes the lesson sentence it tests, and
   code checks the quote is really in one of the concept's lessons. Learners
   are only tested on what they were taught, and the lessons become the one
   thing that needs fact-checking.
3. **A blind answer check** (``blind_check``). A second model, from another
   family, answers every question from the lessons without seeing the key.
   A question it answers differently, or cannot answer, is dropped.
4. **A fact and fairness review** (``review_general``) of lessons, worked
   examples and questions by the same second model: factual errors, opinion
   stated as fact, insensitivity, off-topic, wording, level, repeats. It
   can only keep, reword (questions) or drop; a dropped lesson takes the
   questions that quote it with it, and the concept is topped up.

Every draft, verdict and decision goes to the training-data log.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections import Counter
from dataclasses import dataclass, field, replace

from .datalog import GenerationLog
from .parse import ParseError, extract_json
from .pipeline import (
    DEFAULT_TARGETS,
    ConceptResult,
    Profile,
    Targets,
    generate_concept,
)
from .prompts import ConceptBrief
from .review import _ANSWER_TAIL
from .runners import ModelRunner
from .verify import (
    REGULAR_SENTENCE_WORDS,
    Verdict,
    _answer_line,
    _check_prose,
    _difficulty,
    _text,
    long_sentences,
    question_key,
    verify_lesson,
)

GENERAL_PROMPT_VERSION = "g3-2026-12-13"
GENERAL_REVIEW_VERSION = "gr2-2026-12-13"
GENERAL_TYPES = ("multiple_choice", "true_false")
OPTIONS = 4
MIN_SOURCE_WORDS = 4
# True/false questions are easy to guess, so at most this share of a concept.
MAX_TRUE_FALSE_SHARE = 0.4
BANNED_OPTIONS = re.compile(
    r"^(all|none|both|neither) (of )?(the )?(above|these|options)\b"
    r"|^none\.?$"
    r"|^(a|b|c|d) and (a|b|c|d)$",
    re.IGNORECASE,
)
# Rude words a model may put in as a distractor (a live trial offered 'piss'
# beside 'piece'). Whole words only, so 'scrap', 'cockerel' or the Bible's
# 'Shittim' pass.
UNSUITABLE = re.compile(
    r"\b(piss(es|ed|ing)?|shit(s|ty)?|fuck\w*|bitch(es|y)?|bastards?|crap(py)?"
    r"|arse(s|hole|holes)?|assholes?|wank(er|ers|ing)?|sluts?|bollocks|twats?)\b",
    re.IGNORECASE,
)

# What each subject's writer must watch for, by subject key (see
# tinsel_edu.scheme_import.labels). Subjects not listed get only the general
# rules.
SUBJECT_NOTES = {
    "english_language": (
        "Use standard British English spelling, as Nigerian schools do. "
        "Grammar terms must be the ones Nigerian schools use (noun, pronoun, "
        "verb, adjective, adverb, preposition, conjunction, interjection). "
        "Example sentences must be correct English unless the question asks "
        "the learner to find the mistake. Write speech sounds with IPA symbols "
        "between slashes, such as /iː/."
    ),
    "intermediate_science": (
        "State only established science taught at this level. Use SI units "
        "with their symbols. No experiments with fire, acids, electricity "
        "from the mains or anything unsafe for a child at home."
    ),
    "social_and_citizenship_studies": (
        "Describe Nigerian institutions, laws and values as they are, "
        "without party politics. Present every ethnic group, region and "
        "religion with equal respect."
    ),
    "history": (
        "Only state dates, names and events you are certain of. If you are "
        "not sure of an exact year, write about the event without the year. "
        "Present every ethnic group and region with equal respect."
    ),
    "christian_religious_studies": (
        "Teach what the Bible passages say and what Christians believe, "
        "describing it respectfully. Give Bible references for stories. "
        "Never mock or compare other faiths."
    ),
    "islamic_religious_studies": (
        "Teach what the Qur'an and Hadith say and what Muslims believe, "
        "describing it respectfully. Give Surah references for passages. "
        "Never mock or compare other faiths."
    ),
    "french": (
        "French text must be correct, with its accents. Explain in English; "
        "every French word or sentence a question uses must appear in a lesson."
    ),
    "physical_and_health_education": (
        "Health facts must match current WHO and Nigerian Ministry of Health "
        "guidance. No medical advice beyond basic first aid and hygiene."
    ),
}

GENERAL_SYSTEM = """You write teaching material for Tinsel, a learning app \
for Nigerian secondary school students. Subject: {subject}. Many learners \
struggle and read English as a second language.

Style:
- Simple English. Short sentences, under 20 words each.
- One idea per sentence. Explain every step.
- Nigerian everyday settings: naira (₦), markets, school, family, local foods \
and names.
- Write every piece of text in your own words. Never copy from textbooks.
- Facts must be accurate and right for the class. Never invent facts, \
quotations, dates or statistics. Leave out anything you are unsure of.
{notes}
Two versions of each lesson and worked example:
- "body" is the Simplified version: very plain, slow, for learners who struggle.
- "regular" is the Regular version: shorter and more compact, for confident \
learners.

Lessons teach everything the questions test. Worked examples show a learner \
answering a question step by step; the body starts with the question and \
ends with "Answer: ..." on its own line. The steps reason about the subject \
itself (what the word does in the sentence, why the sound is long); never \
write "look at the lesson" or "the lesson says".

Plain text only: no HTML, no Markdown. To point at a word, put it in quotes.

Question rules (a second reviewer answers every question without seeing your \
answer, and any disagreement throws the question away):
- Only "multiple_choice" (exactly 4 options) or "true_false" (answer "True" \
or "False"). A true_false question is a statement, never a question: \
"'I' is a pronoun.", not "Is 'I' a pronoun?".
- Exactly one option is right. The answer is copied exactly from the options. \
No "all of the above", "none of the above" or "both A and B".
- Wrong options must be believable, about the same length as the answer.
- Never put the answer's words in the question.
- "source": copy, word for word, the one sentence from your lessons that the \
question tests. Every question must be answerable from the lessons.
- "explanation": one or two short sentences on why the answer is right, \
shown to a learner who gets it wrong.
- At most a third of the questions may be true/false; mix True and False.
- Never ask for opinions, lists or an order as the answer.

Reply with one JSON object only. No other text."""

_SHAPE = {
    "lessons": [{"title": "...", "body": "...", "regular": "..."}],
    "examples": [
        {
            "title": "...",
            "body": "Question, numbered steps, then 'Answer: ...'",
            "regular": "...",
            "answer": "...",
            "difficulty": 0.1,
        }
    ],
    "questions": [
        {
            "prompt": "...",
            "type": "multiple_choice | true_false",
            "options": ["only for multiple_choice: 4 options"],
            "answer": "...",
            "source": "the lesson sentence it tests, word for word",
            "explanation": "...",
            "difficulty": 0.1,
        }
    ],
}


def general_system(subject: str, subject_key: str) -> str:
    notes = SUBJECT_NOTES.get(subject_key, "")
    return GENERAL_SYSTEM.format(subject=subject, notes=f"- {notes}\n" if notes else "")


def general_prompt(
    brief: ConceptBrief,
    *,
    lessons: int,
    examples: int,
    questions: int,
    avoid: list[str] | None = None,
    feedback: list[str] | None = None,
    existing_lessons: list[dict] | None = None,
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

    if existing_lessons:
        # A top-up writes questions for lessons that already exist, so their
        # sources must quote these.
        lines += ["", "The concept's lessons so far (questions may quote these):"]
        lines += [f"- {lesson['body'].strip()}" for lesson in existing_lessons]

    wanted = []

    if lessons:
        wanted.append(f"{lessons} lessons")

    if examples:
        wanted.append(f"{examples} worked examples")

    if questions:
        wanted.append(f"{questions} questions")

    lines += [
        "",
        "Write " + ", ".join(wanted) + f" about {brief.name} only.",
        (
            "A school's weekly topic often joins several strands, and its "
            "title may name a different one (a speech sound when this concept "
            "is grammar). Leave the other strands out completely."
        ),
        (
            "Order worked examples and questions from easiest to hardest. "
            "Difficulty runs from 0.05 (very easy) to 0.95 (hardest), rising."
        ),
        "Mostly multiple_choice; at most a third true_false.",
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


# ---------------------------------------------------------------------------
# Code checks


def words(text: str) -> str:
    """Lower case words and digits only, single spaced: the form quotes and
    answers are compared in, so punctuation and line breaks do not matter."""

    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def lesson_text(lessons: list[dict]) -> str:
    return " ".join(
        words(lesson.get("body", "")) + " " + words(lesson.get("regular", ""))
        for lesson in lessons
    )


def grounded(source: str, lessons: list[dict]) -> bool:
    quote = words(source)
    return len(quote.split()) >= MIN_SOURCE_WORDS and quote in lesson_text(lessons)


def _contains(text: str, phrase: str) -> bool:
    phrase = words(phrase)
    return bool(phrase) and f" {phrase} " in f" {words(text)} "


def shuffled(options: list[str], prompt: str) -> list[str]:
    """Options in an order fixed by the prompt, so the right answer is not
    always where the model put it (models favour the first place)."""

    seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
    order = list(options)
    random.Random(seed).shuffle(order)
    return order


# HTML tags and Markdown bold. Underscores are left alone: "______" is a
# fill-in-the-blank gap.
_MARKUP = re.compile(r"</?[a-zA-Z][^>]*>|\*\*")
_LESSON_TALK = re.compile(r"\b(the|this|our) lesson\b", re.IGNORECASE)


def _check_plain(verdict: Verdict, *texts: str) -> None:
    """The app shows text as it is, so HTML or Markdown would show as code,
    and it is read by children, so no rude words."""

    if any(_MARKUP.search(text) for text in texts):
        verdict.fail("format", "plain text only: no HTML or Markdown")
    else:
        verdict.passed("format")

    # Children read every option, wrong ones included.
    if any(UNSUITABLE.search(text) for text in texts):
        verdict.fail("unsuitable", "no rude words, not even as a wrong option")
    else:
        verdict.passed("unsuitable")


def verify_general_lesson(draft: dict) -> Verdict:
    verdict = verify_lesson(draft)
    _check_plain(verdict, _text(draft.get("body")), _text(draft.get("regular")))

    if verdict.reasons:
        verdict.stored = None

    return verdict


def verify_general_example(draft: dict) -> Verdict:
    verdict = Verdict("example", draft)
    title, body, regular = (
        _text(draft.get("title")),
        _text(draft.get("body")),
        _text(draft.get("regular")),
    )
    answer = _text(draft.get("answer")) or _answer_line(body).rstrip(".")
    difficulty = _difficulty(draft.get("difficulty"))

    if not title or not body or not answer or difficulty is None:
        verdict.fail(
            "schema",
            "a worked example needs a title, body, answer and a difficulty 0 to 1",
        )
        return verdict

    if re.match(r"(?i)\s*(step\b|\d+[.)])", body):
        verdict.fail("schema", "a worked example must open with its question")
        return verdict

    verdict.passed("schema")

    if not _contains(_answer_line(body), answer):
        verdict.fail("answer", "the body does not end with 'Answer: <answer>'")
    else:
        verdict.passed("answer")

    if _LESSON_TALK.search(body) or _LESSON_TALK.search(regular):
        verdict.fail(
            "example_style",
            "a worked example reasons about the subject; it never points to "
            "'the lesson'",
        )
    else:
        verdict.passed("example_style")

    _check_plain(verdict, title, body, regular)
    _check_prose(verdict, body, regular)

    if not verdict.reasons:
        verdict.stored = {"title": title, "body": body + "\n"}

        if regular:
            verdict.stored["regular"] = regular + "\n"

        verdict.stored["difficulty"] = round(difficulty, 2)
        verdict.stored["generated"] = True

    return verdict


def verify_general_question(
    draft: dict, seen: set[str], lessons: list[dict]
) -> Verdict:
    """Check one drafted question against the concept's ``lessons``.
    ``seen`` holds the keys of questions the concept already has; a kept
    question's key is added to it."""

    verdict = Verdict("question", draft)
    prompt = _text(draft.get("prompt"))
    kind = draft.get("type")
    answer = draft.get("answer")
    answer = ("True" if answer else "False") if isinstance(answer, bool) else answer
    answer = _text(answer)
    difficulty = _difficulty(draft.get("difficulty"))
    source = _text(draft.get("source"))
    explanation = _text(draft.get("explanation"))
    raw_options = draft.get("options") or []
    options = [_text(o) for o in raw_options] if isinstance(raw_options, list) else []

    if not prompt or kind not in GENERAL_TYPES or not answer or difficulty is None:
        verdict.fail(
            "schema",
            "a question needs a prompt, a type (multiple_choice or true_false), "
            "an answer and a difficulty 0 to 1",
        )
        return verdict

    verdict.passed("schema")

    if kind == "true_false":
        if answer.casefold() not in ("true", "false"):
            verdict.fail("answer", "a true/false answer must be True or False")
        elif prompt.rstrip().endswith("?"):
            verdict.fail(
                "schema", "a true/false question must be a statement, not a question"
            )
        else:
            answer = answer.capitalize()
            verdict.passed("answer")
    else:
        _check_general_choice(verdict, prompt, answer, options)
        # The model may differ in case from its own option: use the option.
        answer = next((o for o in options if o.casefold() == answer.casefold()), answer)

    _check_plain(verdict, prompt, explanation, *options)

    if not source:
        verdict.fail("grounded", "a question needs the lesson sentence it tests")
    elif not grounded(source, lessons):
        verdict.fail(
            "grounded",
            "its source is not a sentence from the lessons; copy the sentence "
            "word for word",
        )
    else:
        verdict.passed("grounded")

    if explanation and long_sentences(explanation, REGULAR_SENTENCE_WORDS):
        verdict.fail("reading_level", "the explanation's sentences are too long")
    else:
        verdict.passed("reading_level")

    key = question_key(prompt, options if kind == "multiple_choice" else ())

    if key in seen:
        verdict.fail("duplicate", "the concept already has this question")
    else:
        verdict.passed("duplicate")

    if not verdict.reasons:
        seen.add(key)
        stored: dict = {"prompt": prompt, "type": kind}

        if kind == "multiple_choice":
            stored["options"] = shuffled(options, prompt)

        stored["answer"] = answer

        if explanation:
            stored["working"] = explanation + "\n"

        stored["source"] = source
        stored["difficulty"] = round(difficulty, 2)
        stored["generated"] = True
        verdict.stored = stored

    return verdict


def _check_general_choice(
    verdict: Verdict, prompt: str, answer: str, options: list[str]
) -> None:
    if len(options) != OPTIONS or not all(options):
        verdict.fail("options", f"a multiple choice question needs {OPTIONS} options")
        return

    if len({words(o) for o in options}) != len(options):
        verdict.fail("options", "two options are the same")
        return

    if [o.casefold() for o in options].count(answer.casefold()) != 1:
        verdict.fail("options", "the answer is not exactly one of the options")
        return

    banned = [o for o in options if BANNED_OPTIONS.search(o.strip())]

    if banned:
        verdict.fail("options", f"options such as {banned[0]!r} are not allowed")
        return

    others = [o for o in options if o.casefold() != answer.casefold()]

    # The question gives the answer away when it contains the answer's words
    # but no other option's ("Which word is a noun: 'The boy ran'?" names
    # every option, so it is fine).
    if _contains(prompt, answer) and not any(_contains(prompt, o) for o in others):
        verdict.fail("giveaway", "the question contains the answer")
        return

    # A much longer right option is a well-known giveaway.
    if len(answer) > 30 and len(answer) > 2 * max(len(o) for o in others):
        verdict.fail("giveaway", "the right option is much longer than the others")
        return

    verdict.passed("options")
    verdict.passed("giveaway")
    verdict.passed("answer")


def balance_true_false(result: ConceptResult, targets: Targets) -> int:
    """Keep true/false questions to ``MAX_TRUE_FALSE_SHARE`` of the target,
    dropping the extra ones (the most common answer first, so True and False
    stay mixed). Returns how many were dropped."""

    limit = int(targets.questions * MAX_TRUE_FALSE_SHARE)
    true_false = [q for q in result.questions if q["type"] == "true_false"]
    extra = len(true_false) - limit

    if extra <= 0:
        return 0

    drop: list[int] = []
    counts = Counter(q["answer"] for q in true_false)

    for _ in range(extra):
        common = counts.most_common(1)[0][0]
        victim = next(
            q
            for q in reversed(true_false)
            if q["answer"] == common and id(q) not in drop
        )
        drop.append(id(victim))
        counts[common] -= 1

    result.questions = [q for q in result.questions if id(q) not in drop]
    return extra


def general_profile(subject: str, subject_key: str) -> Profile:
    return Profile(
        system=general_system(subject, subject_key),
        prompt=general_prompt,
        verify_lesson=verify_general_lesson,
        verify_example=verify_general_example,
        verify_question=verify_general_question,
    )


# ---------------------------------------------------------------------------
# Blind answer check

BLIND_SYSTEM = """You are an expert Nigerian secondary school teacher. Answer \
each question using the lessons below and your own knowledge of the \
subject. Answer every question, in order. If a question has no single right \
answer, or the lessons say something you know to be wrong, answer "unsure" \
for it. Reply with one JSON object only: \
{"answers": [{"id": "Q1", "answer": "B"}]}, where the answer is the option's \
letter, or True or False, or unsure."""

LETTERS = "ABCDE"


def blind_prompt(brief: ConceptBrief, lessons: list[dict], questions: list) -> str:
    lines = [
        f"Class: {brief.class_level.upper()}. Subject: {brief.subject}.",
        f"Concept: {brief.name}.",
        "",
        "Lessons:",
    ]
    lines += [f"- {_both(lesson)}" for lesson in lessons]
    lines += ["", "Questions:"]

    for number, question in enumerate(questions, start=1):
        if question["type"] == "true_false":
            lines.append(f"Q{number} (True or False): {question['prompt']}")
        else:
            choices = " ".join(
                f"{LETTERS[i]}) {option}"
                for i, option in enumerate(question["options"])
            )
            lines.append(f"Q{number}: {question['prompt']} {choices}")

    return "\n".join(lines)


def _both(item: dict) -> str:
    """Both versions of a lesson or worked example on one line: learners
    see one or the other, so both are checked."""

    body = " ".join(item["body"].split())
    regular = " ".join(item.get("regular", "").split())
    return f"{body} || Regular version: {regular}" if regular else body


def blind_answer(question: dict, given: object) -> str | None:
    """The option (or True/False) a blind answer names, or None."""

    text = str(given).strip().strip(".)").strip()

    if question["type"] == "true_false":
        return text.capitalize() if text.casefold() in ("true", "false") else None

    options = question["options"]

    if len(text) == 1 and text.upper() in LETTERS[: len(options)]:
        return options[LETTERS.index(text.upper())]

    # Some replies give the option's text instead of its letter.
    match = [o for o in options if words(o) == words(text)]
    return match[0] if len(match) == 1 else None


@dataclass
class BlindResult:
    agreed: int = 0
    disagreed: list[str] = field(default_factory=list)
    unanswered: int = 0
    neurons: float = 0.0


def blind_check(
    runner: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    lessons: list[dict],
    questions: list[dict],
    *,
    max_tokens: int = 8192,
) -> tuple[list[dict], BlindResult]:
    """The questions a second model answered the same way, without seeing the
    answers. A question it answers differently, as unsure, or not at all is
    dropped. If its reply cannot be read, every question is dropped: an
    unchecked question is never kept."""

    outcome = BlindResult()

    if not questions:
        return [], outcome

    prompt = blind_prompt(brief, lessons, questions)
    completion = runner.complete(BLIND_SYSTEM, prompt, max_tokens=max_tokens)
    draft_id = log.record_draft(
        run_id,
        concept_id=brief.concept_id,
        round_number=0,
        system=BLIND_SYSTEM,
        prompt=prompt,
        completion=completion,
    )
    outcome.neurons = completion.neurons or 0.0

    try:
        reply = extract_json(completion.text)
    except ParseError as exc:
        log.record_verdicts(
            draft_id, concept_id=brief.concept_id, verdicts=[], parse_error=str(exc)
        )
        outcome.unanswered = len(questions)
        outcome.disagreed = [q["prompt"] for q in questions]
        return [], outcome

    answers = {}
    items = reply.get("answers") if isinstance(reply, dict) else None

    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            answers[item["id"].strip().upper()] = item.get("answer")

    kept, records = [], []

    for number, question in enumerate(questions, start=1):
        given = answers.get(f"Q{number}")
        named = blind_answer(question, given) if given is not None else None
        agrees = named is not None and named == question["answer"]

        if given is None or named is None:
            outcome.unanswered += 1

        if agrees:
            outcome.agreed += 1
            kept.append(question)
        else:
            outcome.disagreed.append(question["prompt"])

        records.append(
            {
                "kind": "blind",
                "kept": agrees,
                "checks": {"blind_answer": agrees},
                "reasons": [] if agrees else [f"blind answer {given!r}"],
                "draft": {"id": f"Q{number}", "item": question, "given": given},
            }
        )

    log.record_verdicts(draft_id, concept_id=brief.concept_id, verdicts=records)
    return kept, outcome


# ---------------------------------------------------------------------------
# Fact and fairness review

GENERAL_ISSUES = (
    "factual",
    "sensitivity",
    "off_topic",
    "wording",
    "ambiguous",
    "level",
    "repeat",
)

GENERAL_REVIEW_SYSTEM = """You are a strict, experienced Nigerian secondary \
school {subject} teacher reviewing material for Tinsel, a learning app. \
Learners are in the class named below; many struggle and read English as a \
second language. A teacher would rather lose an item than teach something \
wrong, so do not wave items through.

Check every item against these rules:
1. factual: every statement is correct and current for Nigeria. Invented \
facts, dates, quotations or statistics are factual errors. So is opinion \
stated as fact.
2. sensitivity: respectful to every religion, ethnic group, region, gender \
and disability; nothing unsafe for a child to try.
3. off_topic: it must teach or practise THIS concept. The topic's other \
concepts are listed; an item that mainly practises one of them is off topic.
4. wording: clear, grammatical, one question, no contradictions.
5. ambiguous: exactly one right answer; a multiple choice question has \
exactly one right option, and true/false statements are clearly true or \
clearly false.
6. level: right for the class and the concept.
7. repeat: almost the same as another item.

For each item decide:
- "keep": passes every rule.
- "fix": only for a question (Q item) whose only problem is wording. Give the \
full reworded question in "prompt": same meaning, same answer and options, \
and never the answer itself.
- "drop": anything else that breaks a rule. Lessons (L items) and worked \
examples (E items) are never fixed: drop them instead.

Give a decision for EVERY item, in order. Reply with one JSON object only:
{{"items": [{{"id": "L1", "decision": "keep|fix|drop", "issues": [], \
"note": "short reason if not keep", "prompt": "for a reworded fix"}}]}}"""

ITEM_LIMIT = 1800  # characters of a lesson or worked example shown


@dataclass
class GeneralReview:
    decisions: Counter = field(default_factory=Counter)
    issues: Counter = field(default_factory=Counter)
    changes: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    unreviewed: int = 0
    neurons: float = 0.0
    blind: BlindResult = field(default_factory=BlindResult)
    ungrounded: int = 0
    true_false_dropped: int = 0
    topped_up: Counter = field(default_factory=Counter)


def general_review_prompt(
    brief: ConceptBrief, result: ConceptResult, siblings: tuple[str, ...] = ()
) -> str:
    lines = [
        f"Class: {brief.class_level.upper()}. Subject: {brief.subject}.",
        f"THIS concept: {brief.name}. {brief.description}",
        (
            f'(It is part of the school\'s week "{brief.topic}", which may '
            "join several strands. Judge every item against THIS concept "
            "only, never against the week's title.)"
        ),
    ]

    if siblings:
        lines.append("Other concepts of the topic: " + "; ".join(siblings) + ".")

    lines += ["", "Items:"]

    for number, lesson in enumerate(result.lessons, start=1):
        lines.append(f"L{number} (lesson): {_both(lesson)[:ITEM_LIMIT]}")

    for number, example in enumerate(result.examples, start=1):
        lines.append(f"E{number} (worked example): {_both(example)[:ITEM_LIMIT]}")

    for number, question in enumerate(result.questions, start=1):
        text = f"Q{number} ({question['type']}): {question['prompt']}"

        if question.get("options"):
            text += f" Options: {', '.join(question['options'])}."

        lines.append(f"{text} [correct answer: {question['answer']}]")

    return "\n".join(lines)


def _general_issues(item: dict | None) -> list[str]:
    raw = (item or {}).get("issues") or []
    found = []

    for label in raw if isinstance(raw, list) else []:
        text = str(label).strip().lower().replace(" ", "_")
        match = next((i for i in GENERAL_ISSUES if text.startswith(i)), None)

        if match and match not in found:
            found.append(match)

    return found


def _why(item: dict | None) -> str:
    text = "; ".join(
        part
        for part in (
            ", ".join(_general_issues(item)),
            str((item or {}).get("note") or "").strip(),
        )
        if part
    )
    return f" ({text})" if text else ""


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= 90 else text[:87] + "..."


def apply_general_review(
    result: ConceptResult, reply: dict, outcome: GeneralReview, lessons: list[dict]
) -> list[dict]:
    """Apply the reviewer's decisions to ``result`` in place. ``lessons`` are
    the lessons questions may quote (the concept's kept ones plus any new
    ones under review). Returns the per-item log records. An item with no
    decision counts as unreviewed and is kept: the blind check still tests
    every question."""

    decisions = {}
    items = reply.get("items") if isinstance(reply, dict) else None

    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            decisions[item["id"].strip().upper()] = item

    records: list[dict] = []

    def decide(item_id: str) -> tuple[dict | None, str]:
        item = decisions.get(item_id)
        decision = str((item or {}).get("decision", "")).strip().lower()

        if decision not in ("keep", "fix", "drop"):
            outcome.unreviewed += 1
            return item, "keep"

        return item, decision

    def record(item_id, thing, item, decision, before=None):
        issues = _general_issues(item)
        records.append(
            {
                "kind": "review",
                "kept": decision != "drop",
                "checks": {issue: False for issue in issues},
                "reasons": issues,
                "draft": {
                    "id": item_id,
                    "item": thing,
                    "before": before,
                    "decision": decision,
                    "review": item,
                },
            }
        )

    kept_lessons = []

    for number, lesson in enumerate(result.lessons, start=1):
        item, decision = decide(f"L{number}")
        decision = "drop" if decision == "fix" else decision
        record(f"L{number}", lesson, item, decision)

        if decision == "keep":
            kept_lessons.append(lesson)
        else:
            outcome.changes.append(
                f"dropped lesson{_why(item)}: {_short(lesson['title'])}"
            )

    examples = []

    for number, example in enumerate(result.examples, start=1):
        item, decision = decide(f"E{number}")
        decision = "drop" if decision == "fix" else decision
        record(f"E{number}", example, item, decision)

        if decision == "keep":
            examples.append(example)
        else:
            outcome.changes.append(
                f"dropped example{_why(item)}: {_short(example['body'])}"
            )

    dropped_lessons = [
        lesson for lesson in result.lessons if lesson not in kept_lessons
    ]
    remaining = [lesson for lesson in lessons if lesson not in dropped_lessons]
    others = {question_key(q["prompt"], q.get("options", ())) for q in result.questions}
    questions = []

    for number, question in enumerate(result.questions, start=1):
        item, decision = decide(f"Q{number}")
        before = None

        if decision == "fix":
            fixed = _reword(question, (item or {}).get("prompt"), others, remaining)

            if fixed is None:
                decision = "drop"
                outcome.changes.append(
                    f"dropped{_why(item)} (its rewrite failed the checks): "
                    f"{question['prompt']}"
                )
            else:
                outcome.changes.append(
                    f"reworded{_why(item)}: {question['prompt']} -> {fixed['prompt']}"
                )
                before, question = question, fixed
        elif decision == "drop":
            outcome.changes.append(f"dropped{_why(item)}: {question['prompt']}")

        # A question whose lesson was just dropped quotes nothing any more.
        if decision != "drop" and not grounded(question.get("source", ""), remaining):
            decision = "drop"
            outcome.ungrounded += 1
            outcome.changes.append(
                f"dropped (its lesson was dropped): {question['prompt']}"
            )

        record(f"Q{number}", question, item, decision, before)

        if decision == "drop":
            outcome.dropped.append(question["prompt"])
        else:
            questions.append(question)

    for entry in records:
        outcome.decisions[entry["draft"]["decision"]] += 1
        outcome.issues.update(entry["reasons"])

    result.lessons, result.examples, result.questions = (
        kept_lessons,
        examples,
        questions,
    )
    return records


def _reword(
    question: dict, prompt: object, others: set[str], lessons: list[dict]
) -> dict | None:
    """The question with the reviewer's rewording, or None when there is no
    usable rewording or the result fails a check. The answer, options and
    source stay as they were; the blind check later tests the new wording."""

    if not isinstance(prompt, str) or not prompt.strip():
        return None

    prompt = _ANSWER_TAIL.sub("", prompt).strip()

    if not prompt or prompt == question["prompt"]:
        return None

    seen = others - {question_key(question["prompt"], question.get("options", ()))}
    draft = {
        "prompt": prompt,
        "type": question["type"],
        "options": question.get("options", []),
        "answer": question["answer"],
        "source": question.get("source", ""),
        "explanation": question.get("working", "").strip(),
        "difficulty": question["difficulty"],
    }
    verdict = verify_general_question(draft, seen, lessons)

    if verdict.stored is None:
        return None

    stored = dict(verdict.stored)

    if "options" in stored:
        # The options keep the order the learner would have seen.
        stored["options"] = list(question["options"])

    return stored


def review_general(
    reviewer: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    result: ConceptResult,
    *,
    lessons: list[dict] | None = None,
    siblings: tuple[str, ...] = (),
    subject_key: str = "",
    max_tokens: int = 16384,
) -> GeneralReview:
    """Review ``result`` in place, then blind-check its questions. ``lessons``
    are lessons kept earlier that the questions may also quote."""

    outcome = GeneralReview()
    system = GENERAL_REVIEW_SYSTEM.format(subject=brief.subject)
    prompt = general_review_prompt(brief, result, siblings)
    completion = reviewer.complete(system, prompt, max_tokens=max_tokens)
    draft_id = log.record_draft(
        run_id,
        concept_id=brief.concept_id,
        round_number=0,
        system=system,
        prompt=prompt,
        completion=completion,
    )
    outcome.neurons = completion.neurons or 0.0
    quotable = (lessons or []) + result.lessons

    try:
        reply = extract_json(completion.text)
    except ParseError as exc:
        # Unreviewed content is never kept: a later top-up redrafts it.
        log.record_verdicts(
            draft_id, concept_id=brief.concept_id, verdicts=[], parse_error=str(exc)
        )
        outcome.unreviewed = (
            len(result.lessons) + len(result.examples) + len(result.questions)
        )
        outcome.dropped = [q["prompt"] for q in result.questions]
        result.lessons, result.examples, result.questions = [], [], []
        return outcome

    records = apply_general_review(result, reply, outcome, quotable)
    log.record_verdicts(draft_id, concept_id=brief.concept_id, verdicts=records)
    kept_lessons = (lessons or []) + result.lessons
    result.questions, outcome.blind = blind_check(
        reviewer, log, run_id, brief, kept_lessons, result.questions
    )
    outcome.neurons += outcome.blind.neurons
    outcome.dropped += outcome.blind.disagreed
    return outcome


TOP_UP_ROUNDS = 2


def write_general_concept(
    drafter: ModelRunner,
    reviewer: ModelRunner,
    log: GenerationLog,
    run_id: str,
    brief: ConceptBrief,
    profile: Profile,
    *,
    siblings: tuple[str, ...] = (),
    targets: Targets = DEFAULT_TARGETS,
    fixed_lessons: list[dict] | None = None,
) -> tuple[ConceptResult, GeneralReview]:
    """Draft, check, review and blind-check one concept, topping up what the
    review and blind check drop (up to ``TOP_UP_ROUNDS`` times).

    ``fixed_lessons`` (a teacher's lesson note) are the concept's lessons as
    they are: no lessons are written, and the reviewer sees them only as
    what the questions may quote, so it can never reword or drop them."""

    if fixed_lessons:
        targets = replace(targets, lessons=len(fixed_lessons))
        result = generate_concept(
            drafter,
            log,
            run_id,
            brief,
            targets=targets,
            profile=profile,
            start=ConceptResult(brief.concept_id, lessons=list(fixed_lessons)),
        )
        written = ConceptResult(
            brief.concept_id, examples=result.examples, questions=result.questions
        )
        outcome = review_general(
            reviewer,
            log,
            run_id,
            brief,
            written,
            lessons=result.lessons,
            siblings=siblings,
        )
        result.examples, result.questions = written.examples, written.questions
    else:
        result = generate_concept(
            drafter, log, run_id, brief, targets=targets, profile=profile
        )
        outcome = review_general(
            reviewer, log, run_id, brief, result, siblings=siblings
        )

    outcome.true_false_dropped += balance_true_false(result, targets)

    for _ in range(TOP_UP_ROUNDS):
        if result.complete(targets):
            break

        kept = {id(x) for x in result.lessons + result.examples + result.questions}
        old_lessons = list(result.lessons)
        generate_concept(
            drafter,
            log,
            run_id,
            brief,
            targets=targets,
            avoid=outcome.dropped,
            start=result,
            profile=profile,
        )
        fresh = ConceptResult(
            brief.concept_id,
            lessons=[x for x in result.lessons if id(x) not in kept],
            examples=[x for x in result.examples if id(x) not in kept],
            questions=[x for x in result.questions if id(x) not in kept],
        )
        result.lessons = [x for x in result.lessons if id(x) in kept]
        result.examples = [x for x in result.examples if id(x) in kept]
        result.questions = [x for x in result.questions if id(x) in kept]
        outcome.topped_up.update(
            lessons=len(fresh.lessons),
            examples=len(fresh.examples),
            questions=len(fresh.questions),
        )

        if not (fresh.lessons or fresh.examples or fresh.questions):
            break

        _merge(
            outcome,
            review_general(
                reviewer,
                log,
                run_id,
                brief,
                fresh,
                lessons=old_lessons,
                siblings=siblings,
            ),
        )
        result.lessons += fresh.lessons
        result.examples = sorted(
            result.examples + fresh.examples, key=lambda e: e["difficulty"]
        )[: targets.examples]
        result.questions = sorted(
            result.questions + fresh.questions, key=lambda q: q["difficulty"]
        )
        outcome.true_false_dropped += balance_true_false(result, targets)
        result.questions = result.questions[: targets.questions]

    return result, outcome


def _merge(outcome: GeneralReview, more: GeneralReview) -> None:
    outcome.decisions.update(more.decisions)
    outcome.issues.update(more.issues)
    outcome.changes += more.changes
    outcome.dropped += more.dropped
    outcome.unreviewed += more.unreviewed
    outcome.neurons += more.neurons
    outcome.ungrounded += more.ungrounded
    outcome.blind.agreed += more.blind.agreed
    outcome.blind.disagreed += more.blind.disagreed
    outcome.blind.unanswered += more.blind.unanswered
