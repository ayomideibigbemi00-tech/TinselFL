"""Guessing and checking classes against Tinsel's NERDC curriculum."""

import pytest

from tinsel_edu.class_levels import CLASS_LABELS
from tinsel_edu.scheme_import import (
    check_classes,
    default_reference,
    match_topics,
    split_scheme,
    text_lines,
)

# Topic lists in the words a school might use (not Tinsel's own topic names),
# one term's worth per class.
SCHOOL_TOPICS = {
    "jss1": [
        "Whole numbers: place value up to billions",
        "Factors, LCM and HCF",
        "Fractions and equivalent fractions",
        "Counting in base two",
        "Plane shapes",
    ],
    "jss2": [
        "Standard form",
        "Ratio and proportion",
        "Profit and loss, simple interest and discount",
        "Algebraic fractions",
        "Angles of elevation and depression",
    ],
    "jss3": [
        "Compound interest",
        "Pythagoras theorem",
        "Similar triangles",
        "Factorisation of quadratic expressions",
        "Simultaneous linear equations",
    ],
    "ss1": [
        "Modular arithmetic",
        "Sets and Venn diagrams",
        "Indices and logarithms",
        "Logical reasoning",
        "Construction of loci",
    ],
    "ss2": [
        "Logarithms of numbers less than one",
        "Quadratic equations by formula",
        "Circle theorems",
        "Arithmetic and geometric progressions",
        "Linear inequalities in two variables",
    ],
    "ss3": [
        "Differentiation of algebraic functions",
        "Integration",
        "Matrices and determinants",
        "Longitude and latitude",
        "Equation of a straight line and gradient",
    ],
}


@pytest.fixture(scope="module")
def reference():
    return default_reference()


def unlabelled(topics: list[str]) -> str:
    return "MATHEMATICS\nFIRST TERM\n" + "".join(f"- {topic}\n" for topic in topics)


@pytest.mark.parametrize("level", list(CLASS_LABELS))
def test_each_class_is_guessed_from_a_schools_topics(reference, level):
    split = check_classes(
        split_scheme(text_lines(unlabelled(SCHOOL_TOPICS[level])).lines), reference
    )

    assert split.sections[0].class_level == level
    assert split.sections[0].class_source == "guessed"
    assert CLASS_LABELS[level] in split.sections[0].class_note


@pytest.mark.parametrize("level", list(CLASS_LABELS))
def test_labelled_classes_with_matching_topics_are_not_questioned(reference, level):
    text = f"{CLASS_LABELS[level]} MATHEMATICS\n" + unlabelled(SCHOOL_TOPICS[level])
    split = check_classes(split_scheme(text_lines(text).lines), reference)

    assert [issue.code for issue in split.issues] == []


def test_too_little_to_go_on_is_not_guessed(reference):
    split = check_classes(
        split_scheme(text_lines(unlabelled(["Numbers"])).lines), reference
    )

    assert split.sections[0].class_level == ""
    assert [issue.code for issue in split.issues] == ["no_class"]
    assert "too few topics" in split.issues[0].message


def test_topics_that_fit_no_class_are_not_guessed(reference):
    split = check_classes(
        split_scheme(
            text_lines(
                unlabelled(["Football rules", "Our school garden", "Market day songs"])
            ).lines
        ),
        reference,
    )

    assert split.sections[0].class_level == ""
    assert "don't clearly match" in split.issues[0].message


def test_every_reference_class_has_topics(reference):
    assert {topic.class_level for topic in reference.topics} == set(CLASS_LABELS)
    assert reference.subjects == {"mathematics"}


def test_scheme_topics_are_matched_to_tinsels_topics(reference):
    split = check_classes(
        split_scheme(
            text_lines(
                "JSS 1 MATHEMATICS FIRST TERM\n"
                "- Fractions and equivalent fractions\n"
                "- Counting in base two\n"
                "- Our school garden\n"
            ).lines
        ),
        reference,
    )
    matches = {
        split.sections[0].topics[match.topic].title: match.reference.topic_id
        for match in match_topics(split, reference)
    }

    assert matches["Fractions and equivalent fractions"] == "jss1_fractions"
    assert matches["Counting in base two"] == "jss1_number_bases"
    assert "Our school garden" not in matches


def test_topics_in_subjects_without_a_reference_are_not_matched(reference):
    split = check_classes(
        split_scheme(text_lines("JSS 1 BASIC SCIENCE FIRST TERM\n- Fractions\n").lines),
        reference,
    )

    assert match_topics(split, reference) == []


def test_short_forms_are_matched(reference):
    split = check_classes(
        split_scheme(
            text_lines("JSS 1 MATHEMATICS FIRST TERM\n1\tHCF\tFinding the HCF\n").lines
        ),
        reference,
    )

    [match] = match_topics(split, reference)
    assert match.reference.topic_id == "jss1_factors_multiples"
