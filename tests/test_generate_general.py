"""Content for subjects whose answers cannot be computed, with scripted
models (no model is called)."""

from __future__ import annotations

import json
import re
import tomllib

import pytest

from tinsel_edu.content_jobs import (
    QUEUED,
    UNSUPPORTED,
    ContentJob,
    ContentJobRepository,
    id_prefix,
)
from tinsel_edu.database import Database
from tinsel_edu.scheme_library import main as library_main
from tinsel_edu.school_content import (
    GeneratedTopicError,
    install_generated_topic,
    subject_bundle,
)
from tools.generate.datalog import GenerationLog
from tools.generate.general import (
    GeneralReview,
    apply_general_review,
    balance_true_false,
    blind_answer,
    blind_check,
    general_profile,
    general_prompt,
    grounded,
    verify_general_example,
    verify_general_question,
    write_general_concept,
)
from tools.generate.pipeline import ConceptResult, Targets
from tools.generate.prompts import ConceptBrief
from tools.generate.runners import Completion, RunnerError, Usage
from tools.generate.worker import build_topic

LESSON = {
    "title": "Nouns",
    "body": (
        "A noun is the name of a person, place or thing.\n"
        "Lagos is the name of a place, so it is a noun.\n"
        "A verb is a word that shows an action.\n"
    ),
    "regular": "Nouns name people, places and things.\n",
}
SOURCE = "A noun is the name of a person, place or thing."
BRIEF = ConceptBrief(
    concept_id="jss1_nouns",
    name="Nouns",
    description="Naming words.",
    class_level="jss1",
    subject="JSS1 English Studies",
    topic="Parts of speech",
    alignment="JSS1 English",
)


def choice(n: int, **changes) -> dict:
    return {
        "prompt": f"Which of these words names thing number {n}?",
        "type": "multiple_choice",
        "options": [f"house{n}", f"run{n}", f"quickly{n}", f"blue{n}"],
        "answer": f"house{n}",
        "source": SOURCE,
        "explanation": "A house is a thing, so its name is a noun.",
        "difficulty": round(0.05 + (n % 22) * 0.04, 2),
    } | changes


def true_false(n: int, answer: str = "True") -> dict:
    return {
        "prompt": f"Statement {n}: Lagos is a noun because it names a place.",
        "type": "true_false",
        "answer": answer,
        "source": "Lagos is the name of a place, so it is a noun.",
        "difficulty": round(0.05 + (n % 22) * 0.04, 2),
    }


def example(n: int) -> dict:
    return {
        "title": f"Finding noun {n}",
        "body": f"Which word is a noun: run or house{n}?\n1. A noun names a thing.\n"
        f"2. house{n} names a thing.\nAnswer: house{n}",
        "regular": f"house{n} names a thing.\nAnswer: house{n}",
        "answer": f"house{n}",
        "difficulty": round(0.05 + n * 0.08, 2),
    }


def stored(n: int) -> dict:
    verdict = verify_general_question(choice(n), set(), [LESSON])
    assert verdict.kept, verdict.reasons
    return verdict.stored


# ---------------------------------------------------------------------------
# Code checks


def test_a_grounded_choice_question_is_kept_with_its_explanation():
    verdict = verify_general_question(choice(1), set(), [LESSON])

    assert verdict.kept, verdict.reasons
    question = verdict.stored
    assert sorted(question["options"]) == sorted(choice(1)["options"])
    assert question["answer"] == "house1"
    assert question["working"].startswith("A house is a thing")
    assert question["source"] == SOURCE
    assert question["generated"] is True


def test_options_are_shuffled_the_same_way_every_time():
    orders = {tuple(stored(n)["options"]) for n in range(1, 13)}
    firsts = {stored(n)["options"][0] for n in range(1, 13)}

    assert stored(3)["options"] == stored(3)["options"]
    assert len(orders) == 12
    assert not all(first.startswith("house") for first in firsts)


def test_the_answer_takes_its_options_case():
    verdict = verify_general_question(choice(1, answer="HOUSE1"), set(), [LESSON])

    assert verdict.stored["answer"] == "house1"


@pytest.mark.parametrize(
    ("changes", "check"),
    [
        ({"source": "A noun is a doing word that shows action."}, "grounded"),
        ({"source": ""}, "grounded"),
        ({"source": "a noun"}, "grounded"),
        ({"type": "short_answer", "options": []}, "schema"),
        ({"options": ["house1", "run1", "blue1"]}, "options"),
        ({"options": ["house1", "run1", "House1", "blue1"]}, "options"),
        ({"options": ["house1", "run1", "None of the above", "blue1"]}, "options"),
        ({"options": ["house1", "run1", "All of these", "blue1"]}, "options"),
        ({"options": ["house1", "run1", "none", "blue1"]}, "options"),
        ({"options": ["house1", "run1", "piss", "blue1"]}, "unsuitable"),
        ({"explanation": "Do not write crap here."}, "unsuitable"),
        ({"answer": "table1"}, "options"),
        ({"prompt": "Is house1 the noun here?"}, "giveaway"),
        (
            {
                "options": [
                    "a word that names a person, a place or a thing in a sentence",
                    "run",
                    "fast",
                    "red",
                ],
                "answer": "a word that names a person, a place or a thing in a sentence",
            },
            "giveaway",
        ),
    ],
)
def test_questions_that_break_a_rule_are_refused(changes, check):
    verdict = verify_general_question(choice(1, **changes), set(), [LESSON])

    assert not verdict.kept
    assert verdict.checks[check] is False


def test_a_question_that_names_every_option_is_not_a_giveaway():
    question = choice(
        1,
        prompt="In 'Ada ran home', which word is the noun?",
        options=["Ada", "ran", "quickly", "blue"],
        answer="Ada",
    )

    assert verify_general_question(question, set(), [LESSON]).kept


def test_quotes_ignore_case_punctuation_and_line_breaks():
    assert grounded("a NOUN is the name of a person place, or thing", [LESSON])
    assert grounded("Nouns name people, places and things", [LESSON])
    assert not grounded("Nouns name people", [LESSON])  # too short to count


def test_true_false_answers_are_tidied_and_checked():
    verdict = verify_general_question(true_false(1, "true"), set(), [LESSON])

    assert verdict.stored["answer"] == "True"
    assert "options" not in verdict.stored
    assert not verify_general_question(true_false(2, "Yes"), set(), [LESSON]).kept


def test_a_repeated_question_is_dropped():
    seen: set[str] = set()

    assert verify_general_question(choice(1), seen, [LESSON]).kept
    assert (
        verify_general_question(choice(1), seen, [LESSON]).checks["duplicate"] is False
    )


def test_clean_words_that_hold_a_rude_one_pass():
    question = choice(1, options=["house1", "scrap", "cockerel", "Shittim"])

    assert verify_general_question(question, set(), [LESSON]).kept


def test_worked_examples_with_rude_words_are_refused():
    rude = example(1) | {
        "body": "Which word is a noun: piss or house1?\nAnswer: house1"
    }

    assert verify_general_example(rude).checks["unsuitable"] is False


def test_worked_examples_must_end_with_their_answer():
    assert verify_general_example(example(1)).kept
    broken = example(1) | {"body": "Which word is a noun?\n1. Think.\nAnswer: run"}
    assert verify_general_example(broken).checks["answer"] is False
    steps_first = example(1) | {"body": "Step 1: think.\nAnswer: house1"}
    assert verify_general_example(steps_first).checks["schema"] is False


def test_true_false_is_kept_to_a_share_and_stays_mixed():
    result = ConceptResult(
        "c",
        questions=[stored(n) for n in range(1, 4)]
        + [
            verify_general_question(true_false(n, a), set(), [LESSON]).stored
            for n, a in enumerate(["True"] * 6 + ["False"] * 2, start=4)
        ],
    )

    dropped = balance_true_false(result, Targets(questions=10))

    left = [q["answer"] for q in result.questions if q["type"] == "true_false"]
    assert dropped == 4
    assert sorted(left) == ["False", "False", "True", "True"]


def test_the_prompt_names_the_subject_rules_and_existing_lessons():
    profile = general_profile("English Language", "english_language")
    text = general_prompt(
        BRIEF, lessons=0, examples=0, questions=5, existing_lessons=[LESSON]
    )

    assert "Subject: English Language" in profile.system
    assert "British English" in profile.system
    assert "only for multiple_choice" in text
    assert "A noun is the name of a person" in text
    assert "short_answer" not in text


# ---------------------------------------------------------------------------
# Scripted models


class FnRunner:
    """A model whose reply is worked out from the prompt."""

    name = "fn"
    model = "fn-1"

    def __init__(self, reply):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, prompt: str, *, max_tokens: int) -> Completion:
        self.calls.append((system, prompt))
        text = self.reply(system, prompt)

        if text is None:
            raise RunnerError("offline")

        return Completion(text, self.name, self.model, Usage(10, 20), neurons=5.0)


def blind_reply(prompt: str, wrong: tuple[int, ...] = ()) -> str:
    """Answers every question right (house/True), except numbers in ``wrong``."""

    answers = []

    for number, line in re.findall(r"^Q(\d+)[ :(](.*)$", prompt, re.MULTILINE):
        if "(True or False)" in line:
            answer = "True"
        else:
            letters = dict(re.findall(r"([A-E])\) (\S+)", line))
            answer = next(k for k, v in letters.items() if v.startswith("house"))

        if int(number) in wrong:
            answer = "unsure"

        answers.append({"id": f"Q{number}", "answer": answer})

    return json.dumps({"answers": answers})


def test_blind_answers_name_options_by_letter_or_text():
    question = stored(1)
    letter = "ABCD"[question["options"].index("house1")]

    assert blind_answer(question, letter) == "house1"
    assert blind_answer(question, f"{letter.lower()})") == "house1"
    assert blind_answer(question, "House1") == "house1"
    assert blind_answer(question, "E") is None
    assert blind_answer(stored_tf(), True) == "True"
    assert blind_answer(stored_tf(), "unsure") is None


def stored_tf() -> dict:
    return verify_general_question(true_false(1), set(), [LESSON]).stored


def test_the_blind_check_never_sees_the_answers(tmp_path):
    questions = [stored(n) for n in range(1, 4)] + [stored_tf()]
    runner = FnRunner(lambda s, p: blind_reply(p, wrong=(2,)))
    log = GenerationLog(tmp_path)

    kept, outcome = blind_check(runner, log, "run", BRIEF, [LESSON], questions)

    prompt = runner.calls[0][1]
    assert "house1" in prompt and "correct answer" not in prompt
    assert "explanation" not in prompt and "A house is a thing" not in prompt
    assert [q["prompt"] for q in kept] == [
        questions[0]["prompt"],
        questions[2]["prompt"],
        questions[3]["prompt"],
    ]
    assert outcome.agreed == 3
    assert outcome.disagreed == [questions[1]["prompt"]]


def test_an_unreadable_blind_reply_keeps_nothing(tmp_path):
    runner = FnRunner(lambda s, p: "no json here")

    kept, outcome = blind_check(
        runner, GenerationLog(tmp_path), "run", BRIEF, [LESSON], [stored(1)]
    )

    assert kept == []
    assert outcome.unanswered == 1


def test_a_dropped_lesson_takes_its_questions_with_it():
    other = {
        "title": "Verbs",
        "body": "A verb is a doing word that shows action.\n",
    }
    result = ConceptResult(
        "c",
        lessons=[LESSON, other],
        examples=[verify_general_example(example(1)).stored],
        questions=[
            stored(1),
            verify_general_question(
                choice(2, source="A verb is a doing word that shows action."),
                set(),
                [other],
            ).stored,
        ],
    )
    reply = {
        "items": [
            {"id": "L1", "decision": "drop", "issues": ["factual"], "note": "wrong"},
            {"id": "L2", "decision": "keep"},
            {"id": "E1", "decision": "keep"},
            {"id": "Q2", "decision": "keep"},
        ]
    }
    outcome = GeneralReview()

    records = apply_general_review(result, reply, outcome, result.lessons)

    assert result.lessons == [other]
    assert [q["prompt"] for q in result.questions] == [choice(2)["prompt"]]
    assert outcome.ungrounded == 1
    assert outcome.unreviewed == 1  # Q1 had no decision, then lost its lesson
    assert outcome.issues["factual"] == 1
    assert len(records) == 5


def test_a_reworded_question_keeps_its_answer_options_and_source():
    question = stored(1)
    result = ConceptResult("c", lessons=[LESSON], questions=[question])
    reply = {
        "items": [
            {"id": "L1", "decision": "keep"},
            {
                "id": "Q1",
                "decision": "fix",
                "issues": ["wording"],
                "prompt": "Which word below names thing number 1? [answer: house1]",
            },
        ]
    }

    apply_general_review(result, reply, GeneralReview(), [LESSON])

    fixed = result.questions[0]
    assert fixed["prompt"] == "Which word below names thing number 1?"
    assert fixed["options"] == question["options"]
    assert fixed["answer"] == question["answer"]
    assert fixed["source"] == SOURCE


def test_a_rewording_that_gives_the_answer_away_drops_the_question():
    result = ConceptResult("c", lessons=[LESSON], questions=[stored(1)])
    reply = {"items": [{"id": "Q1", "decision": "fix", "prompt": "Is house1 a noun?"}]}

    apply_general_review(result, reply, GeneralReview(), [LESSON])

    assert result.questions == []


def drafting_reply(questions: int, start: int = 1, lessons: int = 2) -> str:
    body = {
        "lessons": [LESSON | {"title": f"Nouns {i}"} for i in range(lessons)],
        "examples": [example(n) for n in range(1, 11)],
        "questions": [choice(n) for n in range(start, start + questions - 2)]
        + [true_false(start + 50), true_false(start + 51, "True")],
    }
    return json.dumps(body)


def review_all_keep(system: str, prompt: str) -> str:
    ids = re.findall(r"^([LEQ]\d+) \(", prompt, re.MULTILINE)
    return json.dumps({"items": [{"id": i, "decision": "keep"} for i in ids]})


def reviewer_for(wrong: tuple[int, ...] = ()):
    """All keep; the first blind check gets the ``wrong`` questions wrong."""

    blind_calls = []

    def reply(system: str, prompt: str) -> str:
        if "Answer each question" in system:
            blind_calls.append(prompt)
            return blind_reply(prompt, wrong if len(blind_calls) == 1 else ())

        return review_all_keep(system, prompt)

    return reply


def test_a_concept_is_drafted_reviewed_and_blind_checked(tmp_path):
    drafts = iter([drafting_reply(21), drafting_reply(8, start=30, lessons=0)])
    drafter = FnRunner(lambda s, p: next(drafts))
    reviewer = FnRunner(reviewer_for(wrong=(1, 2, 3)))
    profile = general_profile("English Language", "english_language")
    log = GenerationLog(tmp_path)

    result, outcome = write_general_concept(
        drafter, reviewer, log, "run", BRIEF, profile
    )

    assert len(result.lessons) == 2
    assert len(result.examples) == 10
    assert len(result.questions) == 18
    assert outcome.blind.disagreed  # three dropped, then topped up
    assert outcome.topped_up["questions"] > 0
    # The top-up was told about the existing lessons, so it can quote them.
    assert "The concept's lessons so far" in drafter.calls[1][1]
    difficulties = [q["difficulty"] for q in result.questions]
    assert difficulties == sorted(difficulties)
    assert all(q["type"] in ("multiple_choice", "true_false") for q in result.questions)


def test_an_unreadable_review_keeps_nothing_unreviewed(tmp_path):
    drafter = FnRunner(lambda s, p: drafting_reply(21))
    reviewer = FnRunner(lambda s, p: "not json")
    profile = general_profile("English Language", "english_language")

    result, outcome = write_general_concept(
        drafter, reviewer, GenerationLog(tmp_path), "run", BRIEF, profile
    )

    assert result.questions == [] and result.lessons == []
    assert outcome.unreviewed > 0


# ---------------------------------------------------------------------------
# The worker and the server


JOB = {
    "job_id": "tinsel_independent.job_0123456789abcdef",
    "class_level": "jss1",
    "subject": "English Studies",
    "term": 1,
    "title": "Parts of speech: nouns",
    "brief": {
        "subject_key": "english_studies",
        "details": ["Naming words"],
        "other_topics": ["Verbs"],
    },
    "training_allowed": True,
}

PREFIX = id_prefix("jss1", JOB["job_id"])
OUTLINE = {
    "topics": [
        {
            "id": "english_studies_topic_nouns",
            "name": "Nouns",
            "description": "Naming words.",
            "concepts": [
                {"id": "jss1_nouns", "name": "Nouns", "prerequisites": []},
                {
                    "id": "jss1_proper_nouns",
                    "name": "Proper nouns",
                    "prerequisites": ["jss1_nouns"],
                },
            ],
        }
    ]
}


def worker_drafter():
    def reply(system: str, prompt: str) -> str:
        if "scheme of work" in system:
            return json.dumps(OUTLINE)

        return drafting_reply(21)

    return FnRunner(reply)


def test_the_worker_writes_a_topic_the_server_accepts(tmp_path):
    result = build_topic(JOB, worker_drafter(), FnRunner(reviewer_for()))

    assert result.problem == "" and result.unreachable == ""
    assert result.concepts == 2
    assert result.questions == 36
    assert 'subject = "jss1_english_studies"' in result.topic_toml
    assert '"kind": "blind"' in json.dumps(result.records)

    database = Database("school", tmp_path / "institutions")
    database.initialize()
    summary = install_generated_topic(
        database,
        "jss1",
        PREFIX,
        result.topic_toml,
        subject_key="english_studies",
        subject_name="English Studies",
    )

    assert summary.concepts == 2 and summary.questions == 36


def test_offline_reviewer_hands_a_general_job_back():
    result = build_topic(JOB, worker_drafter(), FnRunner(lambda s, p: None))

    assert result.unreachable
    assert result.topic_toml == ""
    assert result.records


def test_the_server_refuses_typed_answers_for_other_subjects(tmp_path):
    result = build_topic(JOB, worker_drafter(), FnRunner(reviewer_for()))
    typed = result.topic_toml.replace(
        'type = "multiple_choice"', 'type = "short_answer"', 1
    )
    database = Database("school", tmp_path / "institutions")
    database.initialize()

    with pytest.raises(GeneratedTopicError, match="only multiple choice"):
        install_generated_topic(
            database,
            "jss1",
            PREFIX,
            typed,
            subject_key="english_studies",
        )


def test_subject_bundles_refuse_odd_names(tmp_path):
    assert subject_bundle(tmp_path, "ss2", "biology", "Biology").name == "ss2-biology"

    with pytest.raises(GeneratedTopicError):
        subject_bundle(tmp_path, "jss1", "../x", "X")

    with pytest.raises(GeneratedTopicError):
        subject_bundle(tmp_path, "jss1", "mathematics", "Mathematics")

    with pytest.raises(GeneratedTopicError):
        subject_bundle(tmp_path, "primary1", "biology", "Biology")


# ---------------------------------------------------------------------------
# Switching subjects on


def _job(job_id: str, subject_key: str, class_level: str, status: str = UNSUPPORTED):
    return ContentJob(
        job_id=job_id,
        upload_id=f"u_{subject_key}_{class_level}",
        section_index=0,
        topic_index=int(job_id[-1]),
        class_level=class_level,
        subject=subject_key.replace("_", " ").title(),
        term=1,
        title=f"Topic {job_id}",
        status=status,
        brief={"subject_key": subject_key},
    )


@pytest.fixture
def jobs(tmp_path):
    database = Database("tinsel_independent", tmp_path / "data" / "institutions")
    database.initialize()
    repository = ContentJobRepository(database)
    repository.add_many(
        [
            _job("job_e2", "english_studies", "jss1"),
            _job("job_e1", "english_studies", "jss1"),
            _job("job_e3", "english_studies", "jss2"),
            _job("job_s1", "intermediate_science", "jss1"),
        ]
    )
    return repository


def test_queue_waiting_switches_on_chosen_subjects_and_classes(jobs):
    queued = jobs.queue_waiting({"english_studies"}, {"jss1"})

    assert sorted(job.job_id for job in queued) == ["job_e1", "job_e2"]
    statuses = {job.job_id: job.status for job in jobs.all()}
    assert statuses == {
        "job_e1": QUEUED,
        "job_e2": QUEUED,
        "job_e3": UNSUPPORTED,
        "job_s1": UNSUPPORTED,
    }
    # The scheme's own topic order, not the order the IDs happen to sort in.
    assert jobs.claim().job_id == "job_e1"


def test_queue_waiting_dry_run_changes_nothing(jobs):
    assert len(jobs.queue_waiting({"english_studies"}, dry_run=True)) == 3
    assert jobs.counts()[QUEUED] == 0


def test_the_queue_command(tmp_path, jobs, capsys):
    data = tmp_path / "data"  # the jobs fixture's database is in here
    code = library_main(
        [
            "queue",
            "--data-dir",
            str(data),
            "--subject",
            "intermediate_science",
            "--class",
            "jss1",
        ]
    )

    assert code == 0
    assert "Queued 1 topics" in capsys.readouterr().out
    assert jobs.counts()[QUEUED] == 1
    assert (
        library_main(["queue", "--data-dir", str(data), "--subject", "mathematics"])
        == 2
    )


def test_a_scheme_topic_can_be_tried_without_the_server(tmp_path):
    from tools.generate.trial import job_from_scheme, run_trial

    scheme = tmp_path / "english.txt"
    scheme.write_text(
        "JSS 1 ENGLISH LANGUAGE\nFIRST TERM\nWeek 1: Nouns\nWeek 2: Verbs\n"
    )

    job = job_from_scheme(scheme, 1)
    log = GenerationLog(tmp_path / "log")
    target, report = run_trial(
        scheme, 1, worker_drafter(), FnRunner(reviewer_for()), log, tmp_path / "out"
    )

    assert job["title"] == "Nouns"
    assert job["brief"]["subject_key"] == "english_language"
    assert job["brief"]["other_topics"] == ["Verbs"]
    assert "Written and accepted" in report
    assert "| blind check | 2 |" in report
    assert target.exists()
    assert (tmp_path / "log" / "drafts.jsonl").exists()

    with pytest.raises(ValueError):
        job_from_scheme(scheme, 3)


def test_markup_lesson_talk_and_question_shaped_statements_are_refused():
    from tools.generate.general import verify_general_lesson

    html = choice(1, prompt="Which word names thing <u>number 1</u>?")
    assert verify_general_question(html, set(), [LESSON]).checks["format"] is False

    asked = true_false(1) | {"prompt": "Is Lagos a noun?"}
    assert verify_general_question(asked, set(), [LESSON]).checks["schema"] is False

    lesson_talk = example(1) | {
        "body": "Which word is a noun: run or house1?\n1. The lesson says a noun "
        "names a thing.\nAnswer: house1"
    }
    assert verify_general_example(lesson_talk).checks["example_style"] is False

    blank = choice(1, prompt="Thing number 1 is called a ______.")
    assert verify_general_question(blank, set(), [LESSON]).kept

    bold = LESSON | {"body": "A **noun** is the name of a person, place or thing."}
    assert not verify_general_lesson(bold).kept
    assert verify_general_lesson(LESSON).kept


def test_general_outlines_ask_for_concepts_that_do_not_overlap():
    drafter = worker_drafter()
    build_topic(JOB, drafter, FnRunner(reviewer_for()))

    outline_prompt = next(p for s, p in drafter.calls if "scheme of work" in s)
    assert "must not overlap" in outline_prompt


def test_prompts_keep_to_the_concept_not_the_weeks_title():
    from tools.generate.general import general_review_prompt

    brief = ConceptBrief(
        concept_id="jss1_action_verbs",
        name="Action verbs",
        description="Doing words.",
        class_level="jss1",
        subject="JSS1 English Language",
        topic="The long vowel /iː/ as in seat",
        alignment="",
    )
    draft = general_prompt(brief, lessons=2, examples=0, questions=0)
    review = general_review_prompt(brief, ConceptResult("c", lessons=[LESSON]))

    assert "about Action verbs only" in draft
    assert "Leave the other strands out" in draft
    assert "never against the week's title" in review
    assert review.index("THIS concept") < review.index("/iː/")


# ---------------------------------------------------------------------------
# A teacher's lesson note


NOTE_JOB = {
    **JOB,
    "brief": {
        **JOB["brief"],
        "note": {
            "note_id": "note_1",
            "title": "Nouns",
            "paragraphs": [
                (
                    "Nouns\nA noun is the name of a person, place or thing. "
                    "Ada and Lagos are nouns."
                ),
                (
                    "Proper nouns\nA proper noun names one particular person or "
                    "place and starts with a capital letter. A noun is the name of "
                    "a person, place or thing."
                ),
            ],
        },
    },
}


def test_a_teacher_s_note_is_the_lesson_and_only_the_rest_is_written(tmp_path):
    drafter = worker_drafter()
    reviewer = FnRunner(reviewer_for())

    result = build_topic(NOTE_JOB, drafter, reviewer)

    assert result.problem == "" and result.unreachable == ""
    data = tomllib.loads(result.topic_toml)
    for concept in data["concepts"]:
        assert [lesson["title"] for lesson in concept["lessons"]] == [
            f"Your teacher's notes: {concept['name']}"
        ]
        assert len(concept["examples"]) == 10 and len(concept["questions"]) == 18
    assert "Ada and Lagos are nouns." in data["concepts"][0]["lessons"][0]["body"]
    assert "capital letter" in data["concepts"][1]["lessons"][0]["body"]

    outline, *drafts = [prompt for system, prompt in drafter.calls]
    assert "The teacher's lesson note for this topic" in outline
    assert "Ada and Lagos are nouns." in outline
    # No lessons were asked for, and the reviewer never judged the teacher's.
    assert all("lessons" not in p.split("Write ", 1)[1].split("\n")[0] for p in drafts)
    assert all(
        not re.search(r"^L\d+ \(lesson\)", prompt, re.MULTILINE)
        for _, prompt in reviewer.calls
    )

    database = Database("school", tmp_path / "institutions")
    database.initialize()
    summary = install_generated_topic(
        database,
        "jss1",
        PREFIX,
        result.topic_toml,
        subject_key="english_studies",
        subject_name="English Studies",
    )
    assert summary.concepts == 2 and summary.content == 22
