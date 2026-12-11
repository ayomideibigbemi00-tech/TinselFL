"""Wording checks on the curriculum questions and worked examples."""

import re
from pathlib import Path

import pytest

from tinsel_edu.curriculum_files import load_curricula

ROOT = Path(__file__).resolve().parents[1]
SS3 = ROOT / "curricula" / "nerdc" / "sss3-mathematics"

# Testers read "digit number 9" as "the digit 9": point at a digit by naming it.
COUNTED_DIGIT = re.compile(
    r"digit number \d|digit in position \d|position \d+ from the", re.IGNORECASE
)
NAMED_DIGIT = re.compile(r"In ([\d,]+), .*the digit (\d)\b")


@pytest.fixture(scope="module")
def curriculum():
    return load_curricula([SS3]).curriculum


def test_no_question_counts_along_a_number_to_find_a_digit(curriculum):
    texts = [question.prompt for question in curriculum.questions] + [
        item.body + item.regular_body for item in curriculum.content
    ]

    assert [text for text in texts if COUNTED_DIGIT.search(text)] == []


def test_a_named_digit_appears_exactly_once_in_its_number(curriculum):
    texts = [question.prompt for question in curriculum.questions] + [
        item.body for item in curriculum.content
    ]
    named = [match for text in texts if (match := NAMED_DIGIT.search(text))]

    assert named
    for match in named:
        number, digit = match.group(1).replace(",", ""), match.group(2)
        assert number.count(digit) == 1, match.group(0)
