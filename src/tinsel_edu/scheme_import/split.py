"""Split a scheme of work into classes, subjects, terms, weeks and topics.

No model is used: the split is rules over the document's own headings, so it
is instant, free and explainable. A heading sets the class, subject or term
for everything under it until the next heading changes it. Many schemes say
"FIRST TERM" again for each class without naming the class; that starts a
new block, and the block's class is guessed later from its topics.

Every problem is reported as an ``Issue`` for the school admin, who confirms
the split. ``MUST_FIX`` issues block confirming (a section with no class, for
example); ``CHECK`` issues are likely mistakes; ``NOTE`` issues are
information. Lines that fit nowhere are listed in ``skipped`` rather than
dropped silently.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..class_levels import CLASS_LABELS
from .extract import CELL_SEPARATOR
from .labels import (
    find_class,
    find_term,
    find_week,
    is_class_range,
    is_non_teaching,
    match_subject,
    normalise_words,
    week_cell,
)

MUST_FIX = "must_fix"
CHECK = "check"
NOTE = "note"

MAX_TEACHING_WEEKS = 14
# A line longer than this outside a week entry is a note, not a topic.
MAX_TOPIC_WORDS = 30

# Words that appear in headings around the class, subject and term.
_HEADING_FILLER = {
    "scheme",
    "schemes",
    "of",
    "work",
    "works",
    "for",
    "the",
    "and",
    "in",
    "session",
    "academic",
    "year",
    "syllabus",
    "curriculum",
    "unified",
    "lagos",
    "state",
    "federal",
    "approved",
    "new",
    "revised",
    "class",
    "classes",
    "subject",
    "term",
    "terms",
    "weekly",
    "plan",
    "lesson",
    "secondary",
    "school",
    "schools",
    "junior",
    "senior",
    "nerdc",
    "edition",
    "updated",
    "breakdown",
    "all",
    "subjects",
}
_BULLET = re.compile(
    r"^\s*(?:[•●▪◦■□➢➤►\-–—*·o]|\(?[ivxIVX]{1,4}[.)]|\(?[a-hA-H][.)]|\(?\d{1,2}[.)])\s*"
)
_NUMBERED_TOPIC = re.compile(r"^\s*(\d{1,2})\s+(?=[A-Za-z])")
_SPLIT_DETAILS = re.compile(r"\s*[•●▪;]\s*")
_MENTIONS_SCHEME = re.compile(r"\bSCHEMES?\s+OF\s+WORKS?\b", re.IGNORECASE)
# Web page furniture copied along with a scheme ("Posted by admin. Share
# this post", "Click here to download").
_PAGE_FURNITURE = re.compile(
    r"\b(?:posted\s+(?:by|on)|share\s+(?:this|on)|click\s+here|read\s+more|"
    r"leave\s+a\s+(?:comment|reply)|subscribe|download\s+(?:the|this|our|pdf))\b",
    re.IGNORECASE,
)
_SCHEME_FOR = re.compile(r"SCHEMES?\s+OF\s+WORK\s+(?:FOR|IN|ON)\s+(.+)", re.IGNORECASE)


@dataclass
class SchemeTopic:
    """A topic in a term. ``weeks`` is empty when the scheme gives none."""

    title: str
    details: list[str] = field(default_factory=list)
    weeks: tuple[int, ...] = ()
    line: int = 0


@dataclass
class SchemeBreak:
    """A week with no teaching: revision, exams, mid-term break."""

    text: str
    weeks: tuple[int, ...] = ()
    line: int = 0


@dataclass
class SchemeSection:
    """One class's subject for one term.

    ``class_level`` is "" until known. ``class_source`` says how it was set:
    "label" (the document says), "guessed" (matched against Tinsel's
    reference curriculum), "missing", or "chosen" (by the school admin).
    ``term`` is 0 when the scheme names no terms.
    """

    class_level: str
    class_source: str
    subject: str
    subject_known: bool
    term: int
    line: int
    block: int
    topics: list[SchemeTopic] = field(default_factory=list)
    breaks: list[SchemeBreak] = field(default_factory=list)
    class_note: str = ""

    @property
    def label(self) -> str:
        subject = self.subject or "Subject not known"
        term = f", term {self.term}" if self.term else ""

        if self.class_level in CLASS_LABELS:
            return f"{CLASS_LABELS[self.class_level]} {subject}{term}"

        return f"{subject}{term} (class not known)"


@dataclass
class Issue:
    level: str
    code: str
    message: str
    section: int | None = None
    line: int | None = None


@dataclass
class SchemeSplit:
    sections: list[SchemeSection]
    issues: list[Issue]
    skipped: list[tuple[int, str]]

    @property
    def can_confirm(self) -> bool:
        return not any(issue.level == MUST_FIX for issue in self.issues)

    def classes(self) -> list[str]:
        found = {section.class_level for section in self.sections}
        return [level for level in CLASS_LABELS if level in found]


@dataclass(frozen=True)
class _Heading:
    class_level: str | None  # None: not named; "": out of scope (primary)
    class_text: str
    term: int | None
    subject: str | None
    subject_known: bool


_TITLE = _Heading(None, "", None, None, False)


_SCHEME_OF_WORK = re.compile(r"\bschemes? of works?\b")


def _core_words(text: str) -> list[str]:
    """The words of a heading once "scheme of work", numbers and filler at
    either end are taken off. Filler inside a name stays, so "Literature in
    English" and "Physical and Health Education" keep their small words."""

    words = _SCHEME_OF_WORK.sub(" ", normalise_words(text)).split()
    words = [word for word in words if not word.isdigit()]

    while words and words[0] in _HEADING_FILLER:
        words.pop(0)

    while words and words[-1] in _HEADING_FILLER:
        words.pop()

    # Anything left that is only filler between filler ("unified ... nerdc")
    # is not a name either.
    if all(word in _HEADING_FILLER for word in words):
        return []

    return words


def _title(words: list[str]) -> str:
    small = {"and", "of", "in", "the", "for"}
    return " ".join(
        word if word in small and position else word.capitalize()
        for position, word in enumerate(words)
    )


def parse_heading(text: str) -> _Heading | None:
    """Read a heading line, or return None if the line is not a heading.

    A line is a heading when, after taking out its class, term and subject
    and the usual filler words ("SCHEME OF WORK FOR"), nothing is left.
    A subject Tinsel does not know is accepted in "SCHEME OF WORK FOR <name>
    JSS 2" and in "JSS1 <name> FIRST TERM". "TRADE SUBJECTS IN JSS 1" sets
    only the class. A class range ("JSS 1-3") is a title that sets nothing.
    Bulleted lines are never headings.
    """

    if _BULLET.match(text) or len(text) > 140:
        return None

    if is_class_range(text):
        # "Scheme of work for JSS 1 - 3, all subjects": a title over several
        # classes. It sets nothing, so it is a heading with no values.
        return _TITLE

    rest = text
    class_found = find_class(rest)
    class_level = None
    class_text = ""

    if class_found is not None:
        class_level = class_found.class_level
        class_text = class_found.text
        rest = rest.replace(class_found.text, " ", 1)

    term_found = find_term(rest)
    term = None

    if term_found is not None:
        term = term_found[0]
        rest = rest.replace(term_found[1], " ", 1)

    words = _core_words(rest)
    remaining = " ".join(words)
    subject = match_subject(remaining) if remaining else None
    subject_known = subject is not None

    if remaining and subject is None:
        named = _SCHEME_FOR.search(rest)

        if named is not None and len(words) <= 6:
            # "SCHEME OF WORK FOR ROBOTICS JSS 2"
            subject = _title(_core_words(named.group(1)))
        elif class_level and term is not None and len(words) <= 8:
            # "JSS1 SOCIAL AND CITIZENSHIP STUDIES FIRST TERM": a class and
            # a term around a name is a subject heading, even if unknown.
            subject = _title(words)
        elif class_level and text.isupper() and len(words) <= 4:
            # "TRADE SUBJECTS IN JSS 1": a group title naming a class.
            return _Heading(class_level, class_text, None, None, False)
        else:
            return None

        if not subject:
            return None

    if class_level is None and term is None and subject is None:
        return None

    # "Primary colours" is a topic, not a class: an out-of-scope class counts
    # only when the line is clearly a heading.
    if class_level == "" and not (subject or term or text.isupper()):
        return None

    return _Heading(class_level, class_text, term, subject, subject_known)


def _is_strong(heading: _Heading, text: str) -> bool:
    """A heading that clearly is one, not a topic that happens to share a
    subject's name."""

    return (
        heading.subject is None
        or heading.class_level is not None
        or heading.term is not None
        or text.isupper()
        or bool(_MENTIONS_SCHEME.search(text))
    )


@dataclass
class _Table:
    week: int
    topic: int | None
    details: list[int]
    names: list[str] = field(default_factory=list)


def _table_header(cells: list[str]) -> _Table | None:
    names = [normalise_words(cell) for cell in cells]
    week = next(
        (i for i, name in enumerate(names) if name in ("week", "weeks", "wk", "wks")),
        None,
    )

    if week is None:
        return None

    topic = next(
        (
            i
            for i, name in enumerate(names)
            if i != week
            and ("topic" in name or name in ("title", "theme"))
            and "sub" not in name
        ),
        None,
    )
    serial = {"s n", "sn", "no", "s no", "serial", "serial no", "serial number"}
    skip = (
        "objective",
        "remark",
        "activit",
        "material",
        "resource",
        "evaluat",
        "reference",
    )
    details = [
        i
        for i, name in enumerate(names)
        if i not in (week, topic)
        and name
        and name not in serial
        and not any(word in name for word in skip)
    ]

    return _Table(week, topic, details, cells)


def _details(text: str) -> list[str]:
    return [part.strip(" .") for part in _SPLIT_DETAILS.split(text) if part.strip(" .")]


_PLACEHOLDER = re.compile(r"^[\s\-\u2013\u2014_.]*$")


def _clean(text: str) -> str:
    text = " ".join(text.replace("\u00a0", " ").split())
    # Tables fill empty cells with "-" or a dash.
    return "" if _PLACEHOLDER.match(text) else text


class _Splitter:
    def __init__(self, needs_subject: bool = False) -> None:
        # When the document has subject headings, text before the first one
        # (titles, introductions) is not part of any subject.
        self.needs_subject = needs_subject
        self.sections: list[SchemeSection] = []
        self.skipped: list[tuple[int, str]] = []
        self.issues: list[Issue] = []
        self.class_level: str | None = None
        self.subject: str | None = None
        self.subject_known = False
        self.term: int | None = None
        self.block = 0
        self.current: SchemeSection | None = None
        self.table: _Table | None = None
        self.week_line_open: SchemeTopic | None = None
        self.out_of_scope = False

    # -- state ----------------------------------------------------------

    def heading(self, heading: _Heading, line: int) -> None:
        if heading.class_level is not None:
            if heading.class_level == "":
                self.out_of_scope = True
                self.issues.append(
                    Issue(
                        NOTE,
                        "primary_class",
                        f"Line {line} names a primary or nursery class "
                        f"({heading.class_text}). Tinsel covers JSS1 to SS3, so "
                        "that part was skipped.",
                        line=line,
                    )
                )
            else:
                self.out_of_scope = False

            if heading.class_level != self.class_level:
                self.block += 1
                self.term = None
                self.table = None

            self.class_level = heading.class_level

        if heading.subject is not None:
            if heading.subject != self.subject:
                self.table = None

                if heading.term is None:
                    self.term = None

                if heading.class_level is None and self.class_level is None:
                    self.block += 1

            self.subject = heading.subject
            self.subject_known = heading.subject_known

        if heading.term is not None:
            if (
                heading.class_level is None
                and heading.subject is None
                and self.term is not None
                and heading.term <= self.term
                and self.current is not None
                and self.current.topics
            ):
                # "FIRST TERM" again with no new class or subject heading:
                # most often the next class, written without its name.
                self.block += 1
                if (
                    self.class_level is not None
                    and self.current.class_source == "label"
                ):
                    self.class_level = None

            self.term = heading.term

        self.current = None
        self.week_line_open = None

    def section(self, line: int) -> SchemeSection | None:
        if self.out_of_scope:
            return None

        if self.class_level is None and self.subject is None:
            return None

        if self.needs_subject and self.subject is None:
            return None

        if self.current is None:
            self.current = SchemeSection(
                class_level=self.class_level or "",
                class_source="label" if self.class_level else "missing",
                subject=self.subject or "",
                subject_known=self.subject_known,
                term=self.term or 0,
                line=line,
                block=self.block,
            )
            self.sections.append(self.current)

        return self.current

    # -- lines ----------------------------------------------------------

    def feed(self, line: int, raw: str) -> None:
        cells = [_clean(cell) for cell in raw.split(CELL_SEPARATOR.strip())]

        if len(cells) > 1 and any(cells):
            self.row(line, cells)
            return

        text = _clean(raw)

        if text:
            self.text(line, text)

    def row(self, line: int, cells: list[str]) -> None:
        header = _table_header(cells)

        if header is not None:
            self.table = header
            return

        filled = [cell for cell in cells if cell]

        if len(filled) == 1:
            self.text(line, filled[0])
            return

        if self.table is not None and self.table.week < len(cells):
            weeks = week_cell(cells[self.table.week])

            if weeks is not None:
                self.week_row(line, weeks, cells)
                return

        if self.table is None:
            weeks = week_cell(cells[0])

            if weeks is not None and len(filled) >= 2:
                # A table whose header row was lost (common in PDFs).
                self.table = _Table(0, 1, list(range(2, len(cells))))
                self.week_row(line, weeks, cells)
                return

        self.text(line, " ".join(filled))

    def week_row(self, line: int, weeks: tuple[int, ...], cells: list[str]) -> None:
        table = self.table
        assert table is not None

        def cell(index: int) -> str:
            return cells[index] if index < len(cells) else ""

        if table.topic is None and len(table.details) > 1:
            # Several strands, one per column (English: speech work,
            # grammar, composition): each filled cell is its own topic.
            for index in table.details:
                text = cell(index)

                if not text:
                    continue

                name = table.names[index] if index < len(table.names) else ""

                if name and not is_non_teaching(text):
                    text = f"{name}: {text}"

                self.week_entry(line, weeks, text, [], split_title=False)
            return

        if table.topic is not None:
            title = cell(table.topic)
            details = [part for i in table.details for part in _details(cell(i))]
        else:
            parts = [cell(i) for i in table.details if cell(i)]
            title = parts[0] if parts else ""
            details = []

        if not title and details:
            title, details = details[0], details[1:]

        self.week_entry(line, weeks, title, details)

    def week_entry(
        self,
        line: int,
        weeks: tuple[int, ...],
        title: str,
        details: list[str],
        split_title: bool = True,
    ) -> None:
        section = self.section(line)

        if section is None:
            self.skipped.append((line, title))
            return

        if is_non_teaching(title):
            # Tables often repeat "Midterm Examination" in every column.
            if not any(
                (item.weeks, item.text) == (weeks, title) for item in section.breaks
            ):
                section.breaks.append(SchemeBreak(title, weeks, line))
            self.week_line_open = None
            return

        parts = _details(title) if split_title else [title]
        topic = SchemeTopic(
            title=parts[0] if parts else "",
            details=parts[1:] + details,
            weeks=weeks,
            line=line,
        )
        section.topics.append(topic)
        self.week_line_open = topic

    def text(self, line: int, text: str) -> None:
        week = find_week(text)

        if week is not None:
            weeks, rest = week
            self.week_entry(line, weeks, rest, [])
            return

        heading = parse_heading(text)

        if (
            heading is not None
            and self.subject is not None
            and not _is_strong(heading, text)
        ):
            # "Music" or "Drama" on its own inside Cultural and Creative Arts
            # is a topic. A bare subject name changes the subject only when
            # it stands out: in capitals, or with a class or term.
            heading = None

        if heading is _TITLE:
            self.skipped.append((line, text))
            return

        if heading is not None:
            self.heading(heading, line)
            return

        section = self.section(line)

        if (
            section is None
            or _MENTIONS_SCHEME.search(text)
            or _PAGE_FURNITURE.search(text)
        ):
            # Titles, introductions and links ("Scheme of work for SS2").
            self.skipped.append((line, text))
            self.week_line_open = None
            return

        if week_cell(text) is not None or len(text.split()) > MAX_TOPIC_WORDS:
            # A lone week number from a broken table row, or a paragraph of
            # notes to teachers: neither is a topic.
            self.skipped.append((line, text))
            return

        if is_non_teaching(text):
            section.breaks.append(SchemeBreak(text, (), line))
            return

        stripped = _BULLET.sub("", text, count=1).strip()
        numbered = _NUMBERED_TOPIC.match(stripped)

        if numbered and not self.week_line_open:
            stripped = stripped[numbered.end() :]

        open_topic = self.week_line_open

        if open_topic is not None:
            if not open_topic.title:
                parts = _details(stripped)
                open_topic.title = parts[0] if parts else stripped
                open_topic.details.extend(parts[1:])
            else:
                open_topic.details.extend(_details(stripped))
            return

        parts = _details(stripped)

        if parts:
            section.topics.append(SchemeTopic(parts[0], parts[1:], (), line))


def _subject_lists(lines: list[str] | tuple[str, ...]) -> set[int]:
    """Line numbers of lists of subject names ("The subjects are: English
    Studies, Mathematics, ..." one per line). Two or more bare subject names
    in a row, not in capitals, before the first term heading, are a list in
    the document's introduction, not headings."""

    bare: list[int] = []
    found: set[int] = set()

    def close() -> None:
        if len(bare) >= 2:
            found.update(bare)
        bare.clear()

    for number, raw in enumerate(lines, start=1):
        text = (
            _clean(_BULLET.sub("", raw, count=1))
            if CELL_SEPARATOR.strip() not in raw
            else ""
        )

        if not text:
            if CELL_SEPARATOR.strip() in raw:
                close()
            continue

        heading = parse_heading(text)

        if heading is not None and heading.term is not None:
            break

        if (
            heading is not None
            and heading.subject is not None
            and heading.class_level is None
            and not text.isupper()
            and not _MENTIONS_SCHEME.search(text)
        ):
            bare.append(number)
        else:
            close()

    close()
    return found


def split_scheme(lines: list[str] | tuple[str, ...]) -> SchemeSplit:
    """Split extracted lines. Class guessing and cross-checks against
    Tinsel's reference curriculum happen in ``reference.check_classes``."""

    needs_subject = any(
        heading is not None
        and heading.subject is not None
        and (_is_strong(heading, text) or index == 0)
        for index, (heading, text) in enumerate(
            (parse_heading(text), text)
            for text in (
                _clean(cell)
                for raw in lines
                for cell in raw.split(CELL_SEPARATOR.strip())
            )
            if text
        )
    )
    splitter = _Splitter(needs_subject)
    listed = _subject_lists(lines)

    for number, raw in enumerate(lines, start=1):
        if number in listed:
            splitter.skipped.append((number, _clean(raw)))
            continue

        splitter.feed(number, raw)

    sections = [
        section for section in splitter.sections if section.topics or section.breaks
    ]

    for section in sections:
        section.topics = [topic for topic in section.topics if topic.title]

    sections = [section for section in sections if section.topics]
    issues = list(splitter.issues)
    issues.extend(section_issues(sections))

    if not sections:
        issues.append(
            Issue(
                MUST_FIX,
                "nothing_found",
                "Tinsel couldn't find any classes, subjects or topics in this "
                "file. Check that it is a scheme of work with headings such "
                'as "JSS 1 Mathematics, First Term".',
            )
        )

    return SchemeSplit(sections=sections, issues=issues, skipped=splitter.skipped)


def section_issues(sections: list[SchemeSection]) -> list[Issue]:
    """Subject, week and term problems of each section."""

    issues: list[Issue] = []
    termed = {
        (section.block, section.class_level, section.subject)
        for section in sections
        if section.term
    }

    for index, section in enumerate(sections):
        if not section.subject:
            issues.append(
                Issue(
                    MUST_FIX,
                    "no_subject",
                    f"The topics from line {section.line} have no subject. "
                    "Choose the subject they belong to.",
                    index,
                    section.line,
                )
            )
        elif not section.subject_known:
            issues.append(
                Issue(
                    CHECK,
                    "unknown_subject",
                    f'"{section.subject}" (line {section.line}) is not a '
                    "subject Tinsel knows. Check the name is right.",
                    index,
                    section.line,
                )
            )

        if (
            not section.term
            and (
                section.block,
                section.class_level,
                section.subject,
            )
            in termed
        ):
            issues.append(
                Issue(
                    CHECK,
                    "outside_terms",
                    f"{section.label}: the topics from line {section.line} are "
                    "not under any term heading. They may be a list of "
                    "subjects or notes rather than topics.",
                    index,
                    section.line,
                )
            )

        weeks = [week for topic in section.topics for week in topic.weeks]
        weeks += [week for item in section.breaks for week in item.weeks]

        if weeks:
            starts = [topic.weeks[0] for topic in section.topics if topic.weeks]

            if starts != sorted(starts):
                issues.append(
                    Issue(
                        CHECK,
                        "weeks_out_of_order",
                        f"{section.label}: the weeks are out of order. Check "
                        "nothing was mixed up.",
                        index,
                        section.line,
                    )
                )

            missing = sorted(set(range(1, max(weeks) + 1)) - set(weeks))

            if missing:
                listed = ", ".join(str(week) for week in missing)
                issues.append(
                    Issue(
                        NOTE,
                        "weeks_missing",
                        f"{section.label}: no entry for week {listed}.",
                        index,
                        section.line,
                    )
                )

            teaching = {week for topic in section.topics for week in topic.weeks}

            if len(teaching) > MAX_TEACHING_WEEKS:
                issues.append(
                    Issue(
                        CHECK,
                        "too_many_weeks",
                        f"{section.label} has {len(teaching)} teaching weeks, "
                        "more than a term holds. Two terms may have run "
                        "together.",
                        index,
                        section.line,
                    )
                )

    return issues


def check_duplicates(sections: list[SchemeSection]) -> list[Issue]:
    """The same class, subject and term twice. Run once classes are known."""

    issues: list[Issue] = []
    seen: dict[tuple[str, str, int], int] = {}

    for index, section in enumerate(sections):
        if section.class_level and section.subject:
            key = (section.class_level, section.subject, section.term)

            if key in seen:
                issues.append(
                    Issue(
                        CHECK,
                        "duplicate_section",
                        f"{section.label} appears twice (lines "
                        f"{sections[seen[key]].line} and {section.line}). "
                        "Keep one, or merge them.",
                        index,
                        section.line,
                    )
                )
            else:
                seen[key] = index

    return issues
