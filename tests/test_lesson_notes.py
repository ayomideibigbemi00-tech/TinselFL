"""Teachers' lesson notes: reading them, finding their topic, and using them
as lessons (now, or through the generation worker)."""

import json

import pytest

from tinsel_edu.content import LESSON
from tinsel_edu.content_jobs import (
    DONE,
    FAILED,
    QUEUED,
    RUNNING,
    SUPERSEDED,
    UNSUPPORTED,
    ContentJobRepository,
)
from tinsel_edu.database import Database
from tinsel_edu.lesson_notes import (
    DRAFT,
    IN_USE,
    MAX_LESSON_CHARACTERS,
    PHOTO_MESSAGE,
    WAITING,
    WITHDRAWN,
    LessonNoteError,
    LessonNoteRepository,
    assign_paragraphs,
    mark_written,
    note_from_lines,
    note_lessons,
    read_note,
    suggest_topics,
    use_note,
    withdraw_note,
)
from tinsel_edu.repositories import ConceptRepository, LearningContentRepository
from tinsel_edu.scheme_import import default_reference, read_scheme
from tinsel_edu.scheme_uploads import SchemeUploadRepository
from tinsel_edu.school_content import nerdc_curriculum, plan_upload

SCHEME = """JSS 1 MATHEMATICS
FIRST TERM
Week 1: Whole numbers and place value
Week 2: Fractions: types of fractions, equivalent fractions
Week 4: Estimation and approximation in market prices
JSS 1 BASIC SCIENCE
FIRST TERM
Week 1: Living things and non-living things
Week 2: Family health: personal hygiene
"""

FRACTIONS_NOTE = """LESSON NOTE
Subject: Mathematics
Class: JSS 1
Week: 2
Date: 12/01/2027
Duration: 40 minutes
Topic: Fractions
Sub-topic: Types of fractions
Instructional materials: cardboard, chart

BEHAVIOURAL OBJECTIVES
At the end of the lesson, students should be able to:
1. define a fraction
2. identify proper and improper fractions and mixed numbers

CONTENT
A fraction is a part of a whole. When a loaf of bread is cut into 4 equal
parts, each part is one quarter, written 1/4.

Types of fractions:
A proper fraction has a numerator smaller than its denominator, e.g. 2/3.
An improper fraction has a numerator bigger than its denominator, e.g. 7/4.
A mixed number is a whole number and a proper fraction, e.g. 1 3/4.

Equivalent fractions:
Equivalent fractions have the same value: 1/2 = 2/4 = 4/8. Multiply or
divide the numerator and the denominator by the same number.
"""

SCIENCE_NOTE = """Subject: Basic Science
Class: JSS1
Topic: Living things and non-living things

Living things are things that have life. They feed, breathe, grow, move,
reproduce, respond to changes around them and get rid of waste.

Non-living things do not have life. A stone, a chair and a bucket are
non-living things. They do not feed, grow or reproduce.
"""


@pytest.fixture(scope="module")
def reference():
    return default_reference()


@pytest.fixture(scope="module")
def curriculum():
    return nerdc_curriculum()


@pytest.fixture
def school(tmp_path, reference, curriculum):
    """A school whose confirmed scheme reuses JSS1 Maths topics, queues one
    Maths topic and leaves Basic Science waiting."""

    database = Database("school_a", tmp_path)
    database.initialize()
    extracted, split = read_scheme(SCHEME.encode(), "", reference)
    uploads = SchemeUploadRepository(database)
    upload = uploads.add(
        filename="scheme.txt",
        file_kind=extracted.file_kind,
        uploaded_by="head",
        training_allowed=False,
        lines=extracted.lines,
        split=split,
    )
    plan_upload(
        database, uploads.confirm(upload.upload_id, "head"), reference, curriculum
    )
    return database


def job_titled(database, text):
    return next(
        job for job in ContentJobRepository(database).all() if text in job.title
    )


def add_note(database, text=FRACTIONS_NOTE):
    return LessonNoteRepository(database).add(
        read_note(text.encode(), "note.txt"), filename="note.txt", uploaded_by="t1"
    )


def lessons(database, concept_id):
    return [
        item
        for item in LearningContentRepository(database).get_by_concept(concept_id)
        if item.kind == LESSON
    ]


# --------------------------------------------------------------------------
# Reading


def test_header_lines_are_read_and_left_out_of_the_lesson():
    note = read_note(FRACTIONS_NOTE.encode(), "note.txt")

    assert note.class_level == "jss1"
    assert note.subject == "Mathematics"
    assert note.week == 2
    assert note.title == "Fractions: Types of fractions"
    text = note.text
    assert "Duration" not in text and "12/01/2027" not in text
    assert "cardboard" not in text and "LESSON NOTE" not in text
    # Headings start a paragraph and stay with what follows them.
    assert note.paragraphs[0].startswith("BEHAVIOURAL OBJECTIVES\nAt the end")
    assert note.paragraphs[2].startswith("Types of fractions:\nA proper fraction")


def test_maths_lines_are_not_mistaken_for_headings():
    note = note_from_lines(
        [
            "Simplify these fractions step by step, as we did in class.",
            "2/4 = 1/2",
            "6/9 = 2/3",
            "Each time, divide the top and the bottom by the same number.",
        ]
    )

    assert len(note.paragraphs) == 1
    assert note.title.startswith("Simplify")


def test_photos_and_scans_get_the_copy_text_advice():
    with pytest.raises(LessonNoteError) as photo:
        read_note(b"\xff\xd8\xff\xe0 jpeg data", "IMG_2041.jpg")

    assert str(photo.value) == PHOTO_MESSAGE
    assert "Google Lens" in PHOTO_MESSAGE


def test_too_little_or_too_much_text_is_refused():
    with pytest.raises(LessonNoteError, match="almost no lesson text"):
        read_note(b"Topic: Fractions\nDate: today", "note.txt")

    with pytest.raises(LessonNoteError, match="one note per topic"):
        read_note(("A fraction is part of a whole. " * 1200).encode(), "note.txt")


# --------------------------------------------------------------------------
# Finding the topic


def test_the_note_s_own_topic_is_suggested_first(school):
    jobs = ContentJobRepository(school).all()

    maths = suggest_topics(read_note(FRACTIONS_NOTE.encode()), jobs)
    science = suggest_topics(read_note(SCIENCE_NOTE.encode()), jobs)

    assert maths[0].job.title.startswith("Fractions")
    assert science[0].job.title == "Living things and non-living things"
    assert len(maths) == len(jobs) == 5


def test_superseded_topics_are_not_offered(school):
    jobs = ContentJobRepository(school).all()
    ContentJobRepository(school).supersede(
        [j.job_id for j in jobs if j.status == QUEUED]
    )

    offered = suggest_topics(
        read_note(FRACTIONS_NOTE.encode()), ContentJobRepository(school).all()
    )

    assert all(item.job.status != SUPERSEDED for item in offered)
    assert len(offered) == 4


# --------------------------------------------------------------------------
# Sharing a note out over concepts


def test_paragraphs_go_to_concepts_in_order():
    paragraphs = [
        "Objectives: by the end, learners can name proper fractions.",
        "A proper fraction has a numerator smaller than its denominator.",
        "An improper fraction is bigger than one whole.",
        "Equivalent fractions have the same value, like 1/2 and 2/4.",
        "Multiply the numerator and denominator by the same number.",
    ]
    concepts = [
        "Types of fraction: proper fraction, improper fraction, mixed number",
        "Equivalent fractions: same value, multiply numerator and denominator",
    ]

    assert assign_paragraphs(paragraphs, concepts) == [0, 0, 0, 1, 1]
    assert assign_paragraphs(paragraphs, concepts[:1]) == [0] * 5
    assert assign_paragraphs([], concepts) == []


def test_long_stretches_become_several_cards_in_the_teacher_s_words():
    paragraph = "A fraction is a part of a whole. " * 80

    cards = note_lessons("Fractions", ["Short start.", paragraph])

    assert len(cards) > 1
    assert cards[0]["title"] == f"Your teacher's notes: Fractions (1 of {len(cards)})"
    assert all(len(card["body"]) <= MAX_LESSON_CHARACTERS + 1 for card in cards)
    joined = " ".join(card["body"] for card in cards)
    assert joined.split() == ("Short start. " + paragraph).split()
    assert note_lessons("Fractions", ["One."]) == [
        {"title": "Your teacher's notes: Fractions", "body": "One.\n"}
    ]


# --------------------------------------------------------------------------
# A topic that already has content


def test_a_note_becomes_the_lesson_and_withdrawing_brings_tinsel_s_back(school):
    job = job_titled(school, "Fractions")
    concepts = ConceptRepository(school).get_by_topic(job.topic_id)
    before = {c.concept_id: lessons(school, c.concept_id) for c in concepts}
    examples_before = len(
        LearningContentRepository(school).get_by_concept(concepts[0].concept_id)
    ) - len(before[concepts[0].concept_id])

    note = use_note(school, add_note(school).note_id, job.job_id)

    assert note.status == IN_USE and note.topic_id == job.topic_id
    assert set(note.concepts) <= {c.concept_id for c in concepts}
    assert note.concepts  # at least one concept shows the note

    for concept in concepts:
        shown = lessons(school, concept.concept_id)

        if concept.concept_id in note.concepts:
            assert all(item.title.startswith("Your teacher's notes") for item in shown)
            assert len(shown) == note.concepts[concept.concept_id]
        else:
            assert shown == before[concept.concept_id]

    # Worked examples are untouched.
    first = concepts[0].concept_id
    assert (
        len(LearningContentRepository(school).get_by_concept(first))
        - len(lessons(school, first))
        == examples_before
    )
    lesson_ids = LearningContentRepository(school).content_ids_by_concept(LESSON)
    noted = next(iter(note.concepts))
    assert all("_note_" in item for item in lesson_ids[noted])

    withdrawn = withdraw_note(school, note.note_id)

    assert withdrawn.status == WITHDRAWN and withdrawn.concepts == {}
    assert {c.concept_id: lessons(school, c.concept_id) for c in concepts} == before

    # A withdrawn note can be used again without clashing with its old rows.
    again = use_note(school, note.note_id, job.job_id)
    assert again.status == IN_USE and again.concepts == note.concepts


def test_a_note_can_go_on_one_chosen_concept(school):
    job = job_titled(school, "Fractions")
    concepts = ConceptRepository(school).get_by_topic(job.topic_id)
    chosen = concepts[-1].concept_id

    note = use_note(school, add_note(school).note_id, job.job_id, concept_id=chosen)

    assert list(note.concepts) == [chosen]

    with pytest.raises(LessonNoteError, match="not part of this topic"):
        use_note(
            school, add_note(school).note_id, job.job_id, concept_id="jss1_nonsense"
        )


def test_a_newer_note_replaces_the_older_one(school):
    job = job_titled(school, "Fractions")
    first = use_note(school, add_note(school).note_id, job.job_id)
    second = use_note(school, add_note(school).note_id, job.job_id)
    notes = LessonNoteRepository(school)

    assert notes.get(first.note_id).status == WITHDRAWN
    assert notes.get(second.note_id).status == IN_USE

    with pytest.raises(LessonNoteError, match="already used"):
        use_note(school, second.note_id, job.job_id)


# --------------------------------------------------------------------------
# A topic still to be written


def test_a_note_queues_a_waiting_subject_for_the_worker(school):
    job = job_titled(school, "Living things")
    assert job.status == UNSUPPORTED
    note = add_note(school, SCIENCE_NOTE)

    waiting = use_note(school, note.note_id, job.job_id)

    assert waiting.status == WAITING and waiting.job_id == job.job_id
    queued = ContentJobRepository(school).get(job.job_id)
    assert queued.status == QUEUED
    assert queued.brief["note"]["paragraphs"] == note.paragraphs
    assert queued.brief["note"]["note_id"] == note.note_id
    assert LessonNoteRepository(school).for_job(job.job_id).note_id == note.note_id

    # Withdrawing puts the topic back as it was.
    assert withdraw_note(school, note.note_id).status == WITHDRAWN
    back = ContentJobRepository(school).get(job.job_id)
    assert back.status == UNSUPPORTED and "note" not in back.brief


def test_a_failed_topic_gets_fresh_attempts_with_a_note(school):
    job = job_titled(school, "Estimation")
    jobs = ContentJobRepository(school)
    assert jobs.claim().job_id == job.job_id
    jobs.fail(job.job_id, "bad", count_attempt=True)
    jobs.claim()
    jobs.fail(job.job_id, "bad", count_attempt=True)
    jobs.claim()
    assert jobs.fail(job.job_id, "bad", count_attempt=True).status == FAILED

    use_note(school, add_note(school).note_id, job.job_id)

    again = jobs.get(job.job_id)
    assert again.status == QUEUED and again.attempts == 0 and "note" in again.brief


def test_a_topic_being_written_takes_no_note(school):
    job = job_titled(school, "Estimation")
    assert ContentJobRepository(school).claim().status == RUNNING

    with pytest.raises(LessonNoteError, match="right now"):
        use_note(school, add_note(school).note_id, job.job_id)


def test_a_written_topic_keeps_its_note_until_a_new_one_comes(school):
    job = job_titled(school, "Estimation")
    note = use_note(school, add_note(school).note_id, job.job_id)
    jobs = ContentJobRepository(school)
    claimed = jobs.claim()
    # Stand in for the worker: the topic's concepts are Tinsel's own here.
    jobs.complete(claimed.job_id, "jss1_fractions")
    mark_written(school, claimed, "jss1_fractions")
    notes = LessonNoteRepository(school)

    written = notes.get(note.note_id)
    assert written.status == IN_USE and written.topic_id == "jss1_fractions"

    with pytest.raises(LessonNoteError, match="Upload a new note"):
        withdraw_note(school, note.note_id)

    assert jobs.get(job.job_id).status == DONE
    newer = use_note(school, add_note(school).note_id, job.job_id)
    assert newer.status == IN_USE and newer.concepts
    assert notes.get(note.note_id).status == WITHDRAWN


def test_a_waiting_note_follows_its_topic_to_a_newer_upload(
    school, reference, curriculum
):
    job = job_titled(school, "Estimation")
    note = use_note(school, add_note(school).note_id, job.job_id)
    extracted, split = read_scheme(SCHEME.encode(), "", reference)
    uploads = SchemeUploadRepository(school)
    upload = uploads.add(
        filename="again.txt",
        file_kind=extracted.file_kind,
        uploaded_by="head",
        training_allowed=False,
        lines=extracted.lines,
        split=split,
    )
    plan_upload(
        school, uploads.confirm(upload.upload_id, "head"), reference, curriculum
    )
    jobs = ContentJobRepository(school)

    assert jobs.get(job.job_id).status == SUPERSEDED
    moved = LessonNoteRepository(school).get(note.note_id)
    assert moved.status == WAITING and moved.job_id != job.job_id
    new_job = jobs.get(moved.job_id)
    assert new_job.status == QUEUED and new_job.brief["note"]["note_id"] == note.note_id


def test_note_rows_survive_a_fresh_start(school):
    note = use_note(
        school, add_note(school).note_id, job_titled(school, "Fractions").job_id
    )

    school.initialize()  # as on every API start

    assert LessonNoteRepository(school).get(note.note_id).status == IN_USE
    with school.connect() as connection:
        stored = connection.execute(
            "SELECT paragraphs FROM lesson_notes WHERE note_id = ?", (note.note_id,)
        ).fetchone()[0]
    assert json.loads(stored) == note.paragraphs
    assert LessonNoteRepository(school).get(note.note_id).status != DRAFT


def test_header_words_inside_the_lesson_are_kept():
    note = note_from_lines(
        [
            "Subject: Basic Science",
            "Period: 2",
            "Time: 8:00 to 8:40",
            "",
            "The periodic table puts elements in rows and columns.",
            "Period: a row of the periodic table.",
            "Duration: 40 minutes",
            "Topic: this line is part of the lesson now.",
        ]
    )

    text = note.text
    assert "Period: a row of the periodic table." in text
    assert "Topic: this line is part of the lesson now." in text
    assert "8:00" not in text and "Period: 2" not in text
    assert "Duration" not in text
    assert note.topic == ""


def test_the_note_s_training_choice_limits_the_topic_s(school, reference):
    job = job_titled(school, "Living things")
    uploads = SchemeUploadRepository(school)
    with school.connect() as connection:
        connection.execute(
            "UPDATE content_jobs SET training_allowed = 1 WHERE job_id = ?",
            (job.job_id,),
        )
        connection.execute(
            "UPDATE scheme_uploads SET training_allowed = 1 WHERE upload_id = ?",
            (job.upload_id,),
        )
        connection.commit()
    assert uploads.get(job.upload_id).training_allowed

    note = add_note(school, SCIENCE_NOTE)  # training not allowed
    use_note(school, note.note_id, job.job_id)
    assert ContentJobRepository(school).get(job.job_id).training_allowed is False

    withdraw_note(school, note.note_id)
    assert ContentJobRepository(school).get(job.job_id).training_allowed is True


def test_withdrawing_from_a_failed_topic_takes_the_note_out(school):
    job = job_titled(school, "Estimation")
    note = use_note(school, add_note(school).note_id, job.job_id)
    jobs = ContentJobRepository(school)

    for _ in range(3):
        jobs.claim()
        jobs.fail(job.job_id, "bad")

    assert jobs.get(job.job_id).status == FAILED
    withdraw_note(school, note.note_id)

    failed = jobs.get(job.job_id)
    assert failed.status == FAILED and "note" not in failed.brief


def test_concepts_are_shared_out_in_teaching_order_whatever_their_positions(school):
    job = job_titled(school, "Fractions")
    # A school's copy can store a prerequisite after the concepts needing it.
    with school.connect() as connection:
        connection.execute(
            "UPDATE concepts SET position = 999 WHERE concept_id = ?",
            ("jss1_fraction_types",),
        )
        connection.commit()

    note = use_note(school, add_note(school).note_id, job.job_id)

    assert "jss1_fraction_types" in note.concepts
    assert "jss1_equivalent_fractions" in note.concepts
