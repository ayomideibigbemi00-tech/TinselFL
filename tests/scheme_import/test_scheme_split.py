"""Splitting schemes of work into class, subject, term, week and topic.

The fixtures copy the layouts of real published Nigerian schemes (one page
for JSS1 to JSS3 with inconsistent labels; Week | Topic | Content tables;
unlabelled classes; British "Year" schools) in Tinsel's own words.
"""

from pathlib import Path

import pytest

from tinsel_edu.scheme_import import (
    CHECK,
    MUST_FIX,
    NOTE,
    check_classes,
    default_reference,
    read_scheme,
    split_scheme,
    text_lines,
)

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def reference():
    return default_reference()


def lines(*rows: str) -> str:
    return "\n".join(rows)


def split_text(text: str, reference=None):
    return check_classes(split_scheme(text_lines(text).lines), reference)


def outline(split):
    return [
        (section.class_level, section.subject, section.term, len(section.topics))
        for section in split.sections
    ]


def codes(split, level=None):
    return [
        issue.code for issue in split.issues if level is None or issue.level == level
    ]


def test_state_web_page_splits_into_classes_and_subjects(reference):
    _, split = read_scheme(
        (FIXTURES / "state-web-page.txt").read_bytes(), "", reference
    )

    assert outline(split) == [
        ("jss1", "Mathematics", 1, 5),
        ("jss1", "Mathematics", 2, 3),
        ("jss1", "Mathematics", 3, 4),
        ("jss1", "English Language", 1, 4),
        ("jss1", "English Language", 2, 3),
        ("jss2", "Mathematics", 1, 3),
        ("jss2", "Mathematics", 2, 2),
        ("jss2", "Mathematics", 3, 2),
        ("jss2", "Physical and Health Education", 1, 2),
    ]
    assert split.classes() == ["jss1", "jss2"]
    assert split.can_confirm
    # The page title (covering JSS1 to JSS3) and the blog line are listed as
    # skipped, not turned into topics.
    assert [line for line, _ in split.skipped] == [1, 2]


def test_state_web_page_details(reference):
    _, split = read_scheme(
        (FIXTURES / "state-web-page.txt").read_bytes(), "", reference
    )
    maths, english = split.sections[0], split.sections[3]

    assert maths.topics[0].title == "Whole numbers and place value"
    assert [item.text for item in maths.breaks] == ["MID-TERM BREAK"]
    assert [(topic.weeks, topic.title) for topic in english.topics] == [
        ((1,), "Speech sounds: pure vowels"),
        ((2,), "Nouns and their kinds"),
        ((3,), "Reading for main ideas"),
        ((4, 5), "Writing a friendly letter"),
    ]
    assert [(item.weeks, item.text) for item in english.breaks] == [((6,), "Revision")]
    # "SECOND TERN" is a typo for SECOND TERM.
    assert split.sections[4].term == 2
    # Week 3 is missing from English term 2.
    assert "weeks_missing" in codes(split, NOTE)


def test_primary_health_care_is_a_topic_not_a_class(reference):
    _, split = read_scheme(
        (FIXTURES / "state-web-page.txt").read_bytes(), "", reference
    )

    assert split.sections[-1].topics[0].title == "Primary health care in the community"
    assert "primary_class" not in codes(split)


def test_table_pdf(reference):
    _, split = read_scheme(
        (FIXTURES / "jss2-mathematics-table.pdf").read_bytes(), "x.pdf", reference
    )
    first = split.sections[0]

    assert outline(split) == [
        ("jss2", "Mathematics", 1, 5),
        ("jss2", "Mathematics", 2, 3),
    ]
    assert [(topic.weeks, topic.title, topic.details) for topic in first.topics] == [
        ((1,), "Whole numbers", ["Place value up to billions"]),
        ((2,), "Standard form", ["Large and small numbers in standard form"]),
        ((3,), "Ratio", ["Sharing in a given ratio"]),
        ((4, 5), "Percentages", ["Profit and loss", "simple interest"]),
        ((7,), "Algebraic expressions", ["Expanding brackets", "factorising"]),
    ]
    assert [(item.weeks, item.text) for item in first.breaks] == [
        ((6,), "Midterm Break"),
        ((11, 12, 13), "Revision & Exams"),
    ]
    assert split.can_confirm


def test_unlabelled_classes_are_guessed_from_their_topics(reference):
    _, split = read_scheme(
        (FIXTURES / "unlabelled-classes.txt").read_bytes(), "", reference
    )

    assert outline(split) == [
        ("jss1", "Mathematics", 1, 4),
        ("jss1", "Mathematics", 2, 3),
        ("ss2", "Mathematics", 1, 3),
        ("ss2", "Mathematics", 2, 2),
    ]
    assert {section.class_source for section in split.sections} == {"guessed"}
    assert codes(split, CHECK) == ["class_guessed", "class_guessed"]
    assert split.can_confirm
    # Numbering ("1.") is taken off the topic titles.
    assert (
        split.sections[0].topics[0].title
        == "Whole numbers and place value up to billions"
    )


def test_unlabelled_class_without_a_reference_must_be_chosen():
    split = split_text(
        "BASIC SCIENCE\nFIRST TERM\n• Living things\n• Non-living things\n"
    )

    assert outline(split) == [("", "Basic Science", 1, 2)]
    assert split.sections[0].class_source == "missing"
    assert codes(split, MUST_FIX) == ["no_class"]
    assert not split.can_confirm


def test_british_years_and_terms(reference):
    _, split = read_scheme((FIXTURES / "british-years.txt").read_bytes(), "", reference)

    assert outline(split) == [
        ("jss2", "Mathematics", 1, 3),
        ("jss2", "Mathematics", 2, 1),
        ("jss2", "Mathematics", 3, 1),
        ("ss3", "Mathematics", 1, 2),
    ]


def test_class_heading_then_subject_headings():
    split = split_text(
        lines(
            "JSS 3",
            "MATHEMATICS",
            "First Term",
            "- Compound interest",
            "Second Term",
            "- Pythagoras",
            "BASIC SCIENCE",
            "First Term",
            "- Energy",
            "SS 1",
            "PHYSICS",
            "1st term",
            "- Measurement",
        )
    )

    assert outline(split) == [
        ("jss3", "Mathematics", 1, 1),
        ("jss3", "Mathematics", 2, 1),
        ("jss3", "Basic Science", 1, 1),
        ("ss1", "Physics", 1, 1),
    ]
    assert split.can_confirm


def test_terms_starting_again_without_a_class_open_a_new_block(reference):
    split = split_text(
        "JSS 1 MATHEMATICS\nFIRST TERM\n- Whole numbers and place value\n- Counting in base two\nTHIRD TERM\n- Plane shapes\nFIRST TERM\n- Differentiation of polynomials\n- Integration and area under a curve\n- Matrices and determinants",
        reference,
    )

    assert outline(split) == [
        ("jss1", "Mathematics", 1, 2),
        ("jss1", "Mathematics", 3, 1),
        ("ss3", "Mathematics", 1, 3),
    ]
    assert split.sections[2].class_source == "guessed"


def test_week_lines_with_the_topic_on_the_next_lines():
    split = split_text(
        lines(
            "SS 2 CHEMISTRY FIRST TERM",
            "WEEK 1",
            "Periodic table",
            "• Groups and periods",
            "WEEK 2",
            "Chemical bonding",
        )
    )

    topics = split.sections[0].topics
    assert [(t.weeks, t.title, t.details) for t in topics] == [
        ((1,), "Periodic table", ["Groups and periods"]),
        ((2,), "Chemical bonding", []),
    ]


def test_run_together_subtopics_are_split():
    split = split_text(
        "JSS 1 CIVIC EDUCATION FIRST TERM\n"
        "Week 1: Citizenship • Meaning of citizenship• Ways of becoming a citizen"
    )

    topic = split.sections[0].topics[0]
    assert topic.title == "Citizenship"
    assert topic.details == ["Meaning of citizenship", "Ways of becoming a citizen"]


def test_english_table_with_several_topic_columns():
    split = split_text(
        lines(
            "JSS1 ENGLISH STUDIES SCHEME OF WORK FIRST TERM",
            "Week\tSpeech Work\tGrammar\tComposition",
            "1\tVowel sounds\tNouns\tMy school",
            "2\tConsonants\tPronouns\t",
        )
    )

    assert [(t.weeks, t.title) for t in split.sections[0].topics] == [
        ((1,), "Speech Work: Vowel sounds"),
        ((1,), "Grammar: Nouns"),
        ((1,), "Composition: My school"),
        ((2,), "Speech Work: Consonants"),
        ((2,), "Grammar: Pronouns"),
    ]


def test_table_without_a_header_row():
    split = split_text(
        "SS 1 BIOLOGY SECOND TERM\n1\tThe cell\tCell structure\n2\tNutrition\t\n"
    )

    assert [(t.weeks, t.title) for t in split.sections[0].topics] == [
        ((1,), "The cell"),
        ((2,), "Nutrition"),
    ]


def test_objectives_and_remarks_columns_are_left_out():
    split = split_text(
        "SS 3 ECONOMICS FIRST TERM\n"
        "WEEK\tTOPIC\tSUB-TOPICS\tOBJECTIVES\tREMARKS\n"
        "1\tInflation\tCauses\tStudents should define inflation\tGood\n"
    )

    topic = split.sections[0].topics[0]
    assert (topic.title, topic.details) == ("Inflation", ["Causes"])


def test_primary_classes_are_skipped():
    split = split_text(
        "PRIMARY 5 MATHEMATICS\nFIRST TERM\n- Counting\nJSS 1 MATHEMATICS\n"
        "FIRST TERM\n- Fractions\n"
    )

    assert outline(split) == [("jss1", "Mathematics", 1, 1)]
    assert "primary_class" in codes(split, NOTE)


def test_unknown_subject_is_kept_and_flagged():
    split = split_text("SCHEME OF WORK FOR ROBOTICS JSS 2\nFIRST TERM\n- Sensors\n")

    assert outline(split) == [("jss2", "Robotics", 1, 1)]
    assert codes(split, CHECK) == ["unknown_subject"]
    assert split.can_confirm


def test_class_with_no_subject_must_be_fixed():
    split = split_text("JSS 2\nFIRST TERM\n- Something\n")

    assert outline(split) == [("jss2", "", 1, 1)]
    assert "no_subject" in codes(split, MUST_FIX)


def test_the_same_term_twice_is_flagged():
    split = split_text(
        "JSS 1 MATHEMATICS FIRST TERM\n- Fractions\n"
        "JSS 1 MATHEMATICS FIRST TERM\n- Decimals\n"
    )

    assert "duplicate_section" in codes(split, CHECK)


def test_weeks_out_of_order_and_too_many_weeks():
    out_of_order = split_text(
        "JSS 1 MATHEMATICS FIRST TERM\nWeek 2: Decimals\nWeek 1: Fractions\n"
    )
    too_many = split_text(
        "JSS 1 MATHEMATICS FIRST TERM\n"
        + "".join(f"Week {week}: Topic {week}\n" for week in range(1, 16))
    )

    assert "weeks_out_of_order" in codes(out_of_order, CHECK)
    assert "too_many_weeks" in codes(too_many, CHECK)


def test_labelled_class_that_looks_wrong_is_questioned(reference):
    split = split_text(
        "JSS 1 MATHEMATICS FIRST TERM\n"
        "- Differentiation of polynomials\n"
        "- Integration and area under a curve\n"
        "- Matrices and determinants\n"
        "- Equation of a circle and tangents\n",
        reference,
    )

    assert split.sections[0].class_level == "jss1"
    assert codes(split, CHECK) == ["class_mismatch"]


def test_nothing_recognisable():
    split = split_text("Dear parents,\nThe school fees are due.\n")

    assert split.sections == []
    assert codes(split, MUST_FIX) == ["nothing_found"]
    assert len(split.skipped) == 2


def test_unified_web_page_copied_from_a_browser(reference):
    """Layout of a real "unified" scheme page: an introduction and a list of
    subjects before the first heading, an English table with one column per
    strand, "–" in empty cells, exam weeks repeated in every column, a table
    that carries on after a page break without its header, subject headings
    without "scheme of work", and new trade subjects."""

    _, split = read_scheme(
        (FIXTURES / "unified-web-page.txt").read_bytes(), "", reference
    )

    assert outline(split) == [
        ("jss1", "English Language", 1, 12),
        ("jss1", "Mathematics", 1, 7),
        ("jss1", "Social and Citizenship Studies", 1, 2),
        ("jss1", "Solar Photovoltaic Installation and Maintenance", 1, 2),
    ]
    english, maths = split.sections[0], split.sections[1]
    assert english.topics[0].title == "Speech Work: Organs of speech"
    assert english.topics[-1].weeks == (6,)
    assert [(item.weeks, item.text) for item in english.breaks] == [
        ((5,), "Midterm Examination"),
        ((7,), "Midterm Break"),
        ((12,), "Revision & Examination"),
        ((13,), "Closing"),
    ]
    assert maths.topics[-1].details == ["Equivalent fractions", "comparing fractions"]
    # The introduction, the subject list and the footer link are not topics.
    assert [line for line, _ in split.skipped] == [2, 3, 5, 6, 7, 8, 39]
    assert codes(split, MUST_FIX) == []
    assert codes(split, CHECK) == []


def test_serial_number_columns_lone_week_numbers_and_notes_are_not_topics():
    split = split_text(
        lines(
            "JSS 2 MATHEMATICS FIRST TERM",
            "S/N\tWEEK\tTOPIC\tCONTENT",
            "1\t1\tRatio\tSharing",
            "2\t2\tProportion\t",
            "3",
            "Teachers should note that every topic in this scheme must be taught "
            "with real objects from the classroom and the market, and that pupils "
            "should be given plenty of practice before moving on to the next topic.",
        )
    )

    topics = split.sections[0].topics
    assert [(t.weeks, t.title, t.details) for t in topics] == [
        ((1,), "Ratio", ["Sharing"]),
        ((2,), "Proportion", []),
    ]
    assert [line for line, _ in split.skipped] == [5, 6]


def test_guessed_classes_that_repeat_a_term_are_flagged(reference):
    topics = "".join(
        f"- {topic}\n"
        for topic in ("Fractions", "Counting in base two", "LCM and HCF of numbers")
    )
    split = split_text(
        f"JSS 1 MATHEMATICS\nFIRST TERM\n{topics}SECOND TERM\n- Integers\n"
        f"FIRST TERM\n{topics}",
        reference,
    )

    assert [s.class_level for s in split.sections] == ["jss1", "jss1", "jss1"]
    assert "duplicate_section" in codes(split, CHECK)


def test_a_topic_named_like_a_subject_stays_a_topic():
    split = split_text(
        lines(
            "JSS 2 CULTURAL AND CREATIVE ARTS FIRST TERM",
            "Drama",
            "Music",
            "Fine Arts",
            "MATHEMATICS",
            "- Ratio",
        )
    )

    assert outline(split) == [
        ("jss2", "Cultural and Creative Arts", 1, 3),
        ("jss2", "Mathematics", 0, 1),
    ]


def test_a_plain_subject_title_starts_the_document():
    split = split_text(lines("General Mathematics", "JSS 1", "First term", "- Ratio"))

    assert outline(split) == [("jss1", "Mathematics", 1, 1)]


def test_web_page_furniture_inside_a_term_is_not_a_topic():
    split = split_text(
        lines(
            "JSS 1 MATHEMATICS",
            "FIRST TERM",
            "Week 1: Whole numbers",
            "Posted by admin. Share this post.",
            "Click here to download the PDF",
            "Week 2: Fractions",
        )
    )

    assert [topic.title for topic in split.sections[0].topics] == [
        "Whole numbers",
        "Fractions",
    ]
    assert [text for _, text in split.skipped][-2:] == [
        "Posted by admin. Share this post.",
        "Click here to download the PDF",
    ]
