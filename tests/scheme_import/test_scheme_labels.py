"""Class, term, week and subject labels as Nigerian schemes of work write them."""

import pytest

from tinsel_edu.scheme_import.labels import (
    find_class,
    find_term,
    find_week,
    is_class_range,
    is_non_teaching,
    match_subject,
    subject_key,
    week_cell,
)


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("JSS 1", "jss1"),
        ("JSS1", "jss1"),
        ("JSSI", "jss1"),
        ("jss ii", "jss2"),
        ("J.S.S. 3", "jss3"),
        ("JS 2", "jss2"),
        ("JSS-3", "jss3"),
        ("Junior Secondary School One", "jss1"),
        ("Junior Secondary 2", "jss2"),
        ("SS 1", "ss1"),
        ("SSS1", "ss1"),
        ("S.S.S. II", "ss2"),
        ("SS ONE", "ss1"),
        ("Senior Secondary School Three", "ss3"),
        ("SSS III", "ss3"),
        ("Basic 7", "jss1"),
        ("BASIC 9", "jss3"),
        ("Year 7", "jss1"),
        ("Year 10", "ss1"),
        ("Grade 12", "ss3"),
        ("SCHEME OF WORK FOR MATHEMATICS JSS 2 FIRST TERM", "jss2"),
        ("JSS 1A", "jss1"),
        ("SS2 B", "ss2"),
        ("JSS1 and arms", "jss1"),
        ("Primary 4", ""),
        ("Basic 5", ""),
        ("Year 3", ""),
        ("Nursery 2", ""),
    ],
)
def test_classes_in_their_many_spellings(text, level):
    found = find_class(text)

    assert found is not None
    assert found.class_level == level


@pytest.mark.parametrize(
    "text",
    [
        "Fractions and decimals",
        "JSS12",
        "Session 2025/2026",
        "YEAR 2025",
        "Basic Science",
        "Class discussion",
        # Two different classes on one line is a comparison, not a heading.
        "JSS 1 and SS 2 topics compared",
    ],
)
def test_no_class(text):
    assert find_class(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "Scheme of work for JSS1 – JSS3",
        "JSS 1-3",
        "SS1 to SS3 all subjects",
        "jss1 & jss2",
    ],
)
def test_class_ranges_are_titles_not_classes(text):
    assert is_class_range(text)
    assert find_class(text) is None


@pytest.mark.parametrize(
    ("text", "term"),
    [
        ("FIRST TERM", 1),
        ("1ST TERM", 1),
        ("1st Term", 1),
        ("SECOND TERN", 2),
        ("2nd term", 2),
        ("THIRD TERM", 3),
        ("Term 2", 2),
        ("TERM III", 3),
        ("Term One", 1),
        ("Autumn Term", 1),
        ("Spring term", 2),
        ("Summer Term", 3),
        ("JSS 1 MATHEMATICS SCHEME OF WORK SECOND TERM", 2),
    ],
)
def test_terms(text, term):
    assert find_term(text)[0] == term


@pytest.mark.parametrize("text", ["Terminology", "Long term goals", "Mid-term break"])
def test_not_terms(text):
    assert find_term(text) is None


@pytest.mark.parametrize(
    ("text", "weeks", "rest"),
    [
        ("Week 1: Fractions", (1,), "Fractions"),
        ("WEEK 3 - Ratio", (3,), "Ratio"),
        ("Wk 4. Angles", (4,), "Angles"),
        ("Weeks 3-4: Letter writing", (3, 4), "Letter writing"),
        ("WEEK 11 – 13 Revision", (11, 12, 13), "Revision"),
        ("Week 2", (2,), ""),
        ("Week 5 & 6: Graphs", (5, 6), "Graphs"),
    ],
)
def test_week_lines(text, weeks, rest):
    assert find_week(text) == (weeks, rest)


@pytest.mark.parametrize("text", ["Weekly test", "Week 0: x", "Week 40", "Weekend"])
def test_not_week_lines(text):
    assert find_week(text) is None


@pytest.mark.parametrize(
    ("cell", "weeks"),
    [("1", (1,)), ("11– 13", (11, 12, 13)), ("3 & 4", (3, 4)), ("WK 2", (2,))],
)
def test_week_cells(cell, weeks):
    assert week_cell(cell) == weeks


def test_week_ranges_must_run_forwards():
    assert week_cell("5 - 3") is None


@pytest.mark.parametrize(
    "text",
    [
        "Revision",
        "MID-TERM BREAK",
        "Midterm Exams",
        "Revision & Exams",
        "Examination",
        "Closing",
        "C.A. Test",
        "Half term",
    ],
)
def test_weeks_with_no_teaching(text):
    assert is_non_teaching(text)


@pytest.mark.parametrize("text", ["Revision of fractions", "Testing hypotheses", ""])
def test_teaching_weeks(text):
    assert not is_non_teaching(text)


@pytest.mark.parametrize(
    ("text", "subject"),
    [
        ("MATHEMATICS", "Mathematics"),
        ("Citizenship & Heritage Studies", "Citizenship and Heritage Studies"),
        ("General Maths", "Mathematics"),
        ("Further Mathematics", "Further Mathematics"),
        ("English Studies", "English Language"),
        ("C.R.S.", "Christian Religious Studies"),
        ("Physical & Health Education", "Physical and Health Education"),
        ("P.H.E", "Physical and Health Education"),
        ("Agric", "Agricultural Science"),
        ("CCA", "Cultural and Creative Arts"),
    ],
)
def test_subjects(text, subject):
    assert match_subject(text) == subject


def test_subject_must_be_the_whole_text():
    assert match_subject("Mathematics in daily life") is None


def test_subject_keys():
    assert subject_key("Mathematics") == "mathematics"
    assert (
        subject_key("Physical and Health Education") == "physical_and_health_education"
    )
    assert subject_key("Robotics Club") == "robotics_club"
