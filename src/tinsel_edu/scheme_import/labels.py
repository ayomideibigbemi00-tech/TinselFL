"""Recognise the labels schools use in schemes of work.

Nigerian schemes of work are written by hand, in Word, on websites and in
state documents, and the same thing is spelt many ways. Real examples:
"JSS 1", "JSS1", "JSSI", "J.S.S. 1", "Basic 7", "Year 7"; "FIRST TERM",
"1ST TERM", "First Term", "Autumn Term", the typo "SECOND TERN"; "Week 1:",
"WK 3", "11– 13". These functions turn such labels into Tinsel's values.
They never guess: a label that is not clearly a class, term or week returns
None, and the splitter decides what to do with the line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Classes

_NUMBER_WORDS = {
    "1": 1,
    "2": 2,
    "3": 3,
    "I": 1,
    "II": 2,
    "III": 3,
    "ONE": 1,
    "TWO": 2,
    "THREE": 3,
}

# "J.S.S. 1", "JSS1", "JSSI", "JS 2", "JSS-3", "Junior Secondary (School) One".
# A class arm after the number ("JSS 1A", "SS2 B") is allowed and ignored.
# Otherwise the number must not run on into a letter or digit, so "JSS12"
# is not a class.
_JUNIOR = re.compile(
    r"(?<![A-Z0-9.])"
    r"(?:J\.?\s?S\.?\s?S\.?|J\.?\s?S\.?|JUNIOR\s+SECONDARY(?:\s+SCHOOL)?)"
    r"\s*[-–]?\s*"
    r"(III|II|I|1|2|3|ONE|TWO|THREE)"
    r"(?:\s?[A-F])?(?![A-Z0-9])",
    re.IGNORECASE,
)
_SENIOR = re.compile(
    r"(?<![A-Z0-9.])"
    r"(?:S\.?\s?S\.?\s?S\.?|S\.?\s?S\.?|SENIOR\s+SECONDARY(?:\s+SCHOOL)?)"
    r"\s*[-–]?\s*"
    r"(III|II|I|1|2|3|ONE|TWO|THREE)"
    r"(?:\s?[A-F])?(?![A-Z0-9])",
    re.IGNORECASE,
)
# Basic 7 to 9 are JSS1 to JSS3 under the 9-year Basic Education Curriculum.
# Year 7 to 12 (British-style schools) and Grade 7 to 12 (American-style)
# are JSS1 to SS3.
_BASIC = re.compile(
    r"(?<![A-Z0-9.])BASIC\s*[-–]?\s*(\d{1,2})(?![A-Z0-9])", re.IGNORECASE
)
_YEAR = re.compile(
    r"(?<![A-Z0-9.])(?:YEAR|GRADE)\s*[-–]?\s*(\d{1,2})(?![A-Z0-9])", re.IGNORECASE
)
_PRIMARY = re.compile(
    r"(?<![A-Z0-9.])(?:PRIMARY|PRY\.?|NURSERY|KINDERGARTEN)"
    r"(?:\s*[-–]?\s*(?:\d|ONE|TWO|THREE|FOUR|FIVE|SIX))?(?![A-Z0-9])",
    re.IGNORECASE,
)
# "JSS 1-3", "JSS1 – JSS3", "SS1 to SS3": a document covering several classes.
_RANGE = re.compile(
    r"(?:J\.?\s?S\.?\s?S?\.?|S\.?\s?S\.?\s?S?\.?)\s*[1-3I]{1,3}\s*"
    r"(?:-|–|—|TO|AND|&)\s*(?:J\.?\s?S\.?\s?S?\.?|S\.?\s?S\.?\s?S?\.?)?\s*[1-3I]{1,3}"
    r"(?![A-Z0-9])",
    re.IGNORECASE,
)

JUNIOR_LEVELS = ("jss1", "jss2", "jss3")
SENIOR_LEVELS = ("ss1", "ss2", "ss3")


@dataclass(frozen=True)
class ClassLabel:
    """A class found in a line. ``class_level`` is "" for an out-of-scope
    class (primary or nursery), which Tinsel does not cover."""

    class_level: str
    text: str
    start: int
    end: int


def is_class_range(line: str) -> bool:
    """True for "JSS 1-3", "JSS1 – JSS3", "SS1 to SS3" and the like."""

    return bool(_RANGE.search(line))


def find_class(line: str) -> ClassLabel | None:
    """The single class a line names, or None.

    Returns None for a line that names a range of classes ("JSS 1-3"), since
    that is a title for several classes rather than one class's heading.
    """

    if _RANGE.search(line):
        return None

    found: list[ClassLabel] = []

    for pattern, levels in ((_JUNIOR, JUNIOR_LEVELS), (_SENIOR, SENIOR_LEVELS)):
        for match in pattern.finditer(line):
            number = _NUMBER_WORDS[match.group(1).upper()]
            found.append(ClassLabel(levels[number - 1], match.group(0), *match.span()))

    for match in _BASIC.finditer(line):
        number = int(match.group(1))

        if 7 <= number <= 9:
            found.append(
                ClassLabel(JUNIOR_LEVELS[number - 7], match.group(0), *match.span())
            )
        elif 1 <= number <= 6:
            found.append(ClassLabel("", match.group(0), *match.span()))

    for match in _YEAR.finditer(line):
        number = int(match.group(1))

        if 7 <= number <= 12:
            level = (JUNIOR_LEVELS + SENIOR_LEVELS)[number - 7]
            found.append(ClassLabel(level, match.group(0), *match.span()))
        elif 1 <= number <= 6:
            found.append(ClassLabel("", match.group(0), *match.span()))

    for match in _PRIMARY.finditer(line):
        found.append(ClassLabel("", match.group(0), *match.span()))

    levels = {label.class_level for label in found}

    if len(levels) != 1:
        # Nothing found, or two different classes on one line (a comparison
        # or a title), which is not one class's heading.
        return None

    return min(found, key=lambda label: label.start)


# --------------------------------------------------------------------------
# Terms

_TERM_WORDS = {
    "FIRST": 1,
    "1ST": 1,
    "1": 1,
    "ONE": 1,
    "I": 1,
    "AUTUMN": 1,
    "SECOND": 2,
    "2ND": 2,
    "2": 2,
    "TWO": 2,
    "II": 2,
    "SPRING": 2,
    "THIRD": 3,
    "3RD": 3,
    "3": 3,
    "THREE": 3,
    "III": 3,
    "SUMMER": 3,
}

# "FIRST TERM", "1st Term", "SECOND TERN" (typo), "Autumn Term", "TERM 2",
# "Term Two", "TERM III".
_TERM_BEFORE = re.compile(
    r"(?<![A-Z0-9.])(FIRST|1ST|SECOND|2ND|THIRD|3RD|AUTUMN|SPRING|SUMMER)"
    r"[\s-]*TER[MN]S?(?![A-Z])",
    re.IGNORECASE,
)
_TERM_AFTER = re.compile(
    r"(?<![A-Z0-9.])TER[MN]\s*[-:]?\s*(III|II|I|1|2|3|ONE|TWO|THREE)(?![A-Z0-9])",
    re.IGNORECASE,
)


def find_term(line: str) -> tuple[int, str] | None:
    """The term (1, 2 or 3) a line names, with the matched text, or None."""

    terms: set[int] = set()
    first: tuple[int, str, int] | None = None

    for pattern in (_TERM_BEFORE, _TERM_AFTER):
        for match in pattern.finditer(line):
            term = _TERM_WORDS[match.group(1).upper()]
            terms.add(term)

            if first is None or match.start() < first[2]:
                first = (term, match.group(0), match.start())

    if len(terms) != 1 or first is None:
        return None

    return first[0], first[1]


# --------------------------------------------------------------------------
# Weeks

# "Week 1:", "WEEK 3 -", "Wk 4.", "Weeks 3-4", "WEEK 11 – 13".
_WEEK = re.compile(
    r"^\s*(?:WEEKS?|WKS?)\.?\s*(\d{1,2})"
    r"(?:\s*(?:-|–|—|&|AND|TO|,)\s*(?:WEEKS?|WKS?)?\.?\s*(\d{1,2}))?"
    r"\s*(?:[:.)\-–—]\s*)?(.*)$",
    re.IGNORECASE,
)
# A bare week cell in a table: "1", "11– 13", "3 & 4".
_WEEK_CELL = re.compile(
    r"^\s*(?:(?:WEEKS?|WKS?)\.?\s*)?(\d{1,2})"
    r"(?:\s*(?:-|–|—|&|AND|TO|,)\s*(\d{1,2}))?\s*\.?\s*$",
    re.IGNORECASE,
)

MAX_WEEK = 16


def _week_range(first: str, last: str | None) -> tuple[int, ...] | None:
    start = int(first)
    end = int(last) if last else start

    if not 1 <= start <= end <= MAX_WEEK:
        return None

    return tuple(range(start, end + 1))


def find_week(line: str) -> tuple[tuple[int, ...], str] | None:
    """For a line starting "Week N", the week numbers and the rest of the line."""

    match = _WEEK.match(line)

    if match is None:
        return None

    weeks = _week_range(match.group(1), match.group(2))

    if weeks is None:
        return None

    return weeks, match.group(3).strip()


def week_cell(cell: str) -> tuple[int, ...] | None:
    """The weeks in a table's week cell ("1", "11– 13"), or None."""

    match = _WEEK_CELL.match(cell)

    if match is None:
        return None

    return _week_range(match.group(1), match.group(2))


# --------------------------------------------------------------------------
# Weeks with no teaching

_NON_TEACHING = re.compile(
    r"^\W*(?:"
    r"REVISION|REVISIONS|EXAM|EXAMS|EXAMINATIONS?|"
    r"MID[\s-]*TERM(?:\s+(?:BREAK|TEST|EXAMS?|EXAMINATIONS?|HOLIDAY))?|"
    r"HALF[\s-]*TERM(?:\s+BREAK)?|BREAK|HOLIDAYS?|"
    r"CLOSING|RESUMPTION|"
    r"C\.?\s?A\.?(?:\s+TESTS?)?|CONTINUOUS\s+ASSESSMENT(?:\s+TESTS?)?|TESTS?"
    r")(?:\s*(?:&|AND|/|,)\s*(?:"
    r"REVISION|EXAMS?|EXAMINATIONS?|CLOSING|BREAK|TESTS?"
    r"))*\W*$",
    re.IGNORECASE,
)


def is_non_teaching(text: str) -> bool:
    """True for "Revision", "Mid-term break", "Revision & Exams" and the like."""

    return bool(text.strip()) and bool(_NON_TEACHING.match(text.strip()))


# --------------------------------------------------------------------------
# Subjects

# Canonical name -> spellings seen in schemes. Matched on whole words after
# punctuation is removed. Order matters only for "Further Mathematics" before
# "Mathematics" (the longest spelling wins).
SUBJECTS: dict[str, tuple[str, ...]] = {
    "Mathematics": (
        "mathematics",
        "maths",
        "math",
        "general mathematics",
        "general maths",
        "gen maths",
    ),
    "Further Mathematics": ("further mathematics", "further maths"),
    "English Language": (
        "english language",
        "english studies",
        "english",
        "use of english",
    ),
    "Literature in English": ("literature in english", "literature"),
    "Basic Science": ("basic science",),
    "Basic Technology": ("basic technology", "basic tech"),
    "Basic Science and Technology": (
        "basic science and technology",
        "basic science & technology",
        "bst",
    ),
    "Intermediate Science": ("intermediate science",),
    "Physical and Health Education": (
        "physical and health education",
        "physical & health education",
        "physical health education",
        "phe",
        "p h e",
    ),
    "Computer Studies": (
        "computer studies",
        "computer science",
        "computer",
        "ict",
        "information technology",
        "information and communication technology",
        "data processing",
    ),
    "Digital Technologies": ("digital technologies", "digital technology"),
    "Basic Digital Literacy": ("basic digital literacy", "digital literacy"),
    "Agricultural Science": (
        "agricultural science",
        "agriculture",
        "agric science",
        "agric",
    ),
    "Home Economics": ("home economics",),
    "Business Studies": ("business studies",),
    "Social Studies": ("social studies",),
    "Social and Citizenship Studies": (
        "social and citizenship studies",
        "social & citizenship studies",
    ),
    "Civic Education": ("civic education", "civics"),
    # The 2025 NERDC senior secondary subject that replaces Civic Education.
    "Citizenship and Heritage Studies": (
        "citizenship and heritage studies",
        "citizenship & heritage studies",
        "citizenship and heritage",
    ),
    "Security Education": ("security education",),
    "Christian Religious Studies": (
        "christian religious studies",
        "christian religious knowledge",
        "crs",
        "crk",
        "c r s",
        "c r k",
    ),
    "Islamic Religious Studies": (
        "islamic religious studies",
        "islamic studies",
        "islamic religious knowledge",
        "irs",
        "irk",
        "i r s",
        "i r k",
    ),
    "Cultural and Creative Arts": (
        "cultural and creative arts",
        "cultural & creative arts",
        "creative arts",
        "cca",
        "c c a",
    ),
    "Fine Arts": ("fine arts", "fine art", "visual arts", "visual art"),
    "Music": ("music",),
    "French": ("french", "french language"),
    "Yoruba": ("yoruba", "yoruba language"),
    "Igbo": ("igbo", "igbo language"),
    "Hausa": ("hausa", "hausa language"),
    "Arabic": ("arabic", "arabic language"),
    "History": ("history", "nigerian history"),
    # Trade subjects in the 2025 NERDC curriculum.
    "Solar Photovoltaic Installation and Maintenance": (
        "solar photovoltaic installation and maintenance",
        "solar photovoltaic pv installation and maintenance",
        "solar pv installation and maintenance",
    ),
    "Fashion Design and Garment Making": (
        "fashion design and garment making",
        "garment making",
    ),
    "Livestock Farming": ("livestock farming",),
    "Beauty and Cosmetology": ("beauty and cosmetology", "cosmetology"),
    "Computer Hardware and GSM Repairs": (
        "computer hardware and gsm repairs",
        "computer hardware and gsm repair",
        "gsm repairs",
    ),
    "Horticulture and Crop Production": ("horticulture and crop production",),
    "Catering Craft Practice": ("catering craft practice", "catering craft"),
    "Physics": ("physics",),
    "Chemistry": ("chemistry",),
    "Biology": ("biology",),
    "Economics": ("economics",),
    "Government": ("government",),
    "Geography": ("geography",),
    "Financial Accounting": (
        "financial accounting",
        "accounting",
        "principles of accounts",
        "book keeping",
        "bookkeeping",
    ),
    "Commerce": ("commerce",),
    "Technical Drawing": ("technical drawing",),
    "Food and Nutrition": ("food and nutrition", "foods and nutrition"),
    "Marketing": ("marketing",),
    "Pre-Vocational Studies": (
        "pre vocational studies",
        "prevocational studies",
        "pvs",
    ),
    "National Values Education": (
        "national values education",
        "national values",
        "nve",
    ),
    "Religion and National Values": ("religion and national values", "rnv"),
}

SUBJECT_KEYS = {
    name: re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") for name in SUBJECTS
}

_ALIASES = sorted(
    ((alias, name) for name, aliases in SUBJECTS.items() for alias in aliases),
    key=lambda pair: -len(pair[0]),
)


def normalise_words(text: str) -> str:
    """Lower case, punctuation as spaces, single spaces ("C.R.S." -> "c r s")."""

    text = text.replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def match_subject(text: str) -> str | None:
    """The canonical subject when ``text`` is (only) a subject's name."""

    words = normalise_words(text)

    for alias, name in _ALIASES:
        if words == normalise_words(alias):
            return name

    return None


def subject_key(name: str) -> str:
    """A stable key for a subject name, known or not ("basic_science")."""

    return SUBJECT_KEYS.get(name) or re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
