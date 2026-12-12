"""A school admin's corrections to a split, and storing a split as JSON.

Corrections are small and explicit: set a section's class, subject or term,
drop a section, drop or rename topics. After any change every section's
issues are worked out again (``reference.review``), so a fixed problem
disappears and a new one (a duplicate, say) appears.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from ..class_levels import validate_class_level
from .labels import match_subject
from .reference import ClassReference, review
from .split import Issue, SchemeBreak, SchemeSection, SchemeSplit, SchemeTopic

MAX_TITLE_LENGTH = 200
MAX_SUBJECT_LENGTH = 80


class SchemeEditError(ValueError):
    """A correction that cannot be applied. The message is for the admin."""


@dataclass
class SectionEdit:
    """Corrections to one section, by its position in the split."""

    section: int
    class_level: str | None = None
    subject: str | None = None
    term: int | None = None
    drop: bool = False
    drop_topics: list[int] = field(default_factory=list)
    rename_topics: dict[int, str] = field(default_factory=dict)


def apply_edits(
    split: SchemeSplit,
    edits: list[SectionEdit],
    reference: ClassReference | None,
) -> SchemeSplit:
    """Apply corrections and recompute the issues. Changes ``split`` in place.

    All section numbers refer to the split as it was before these edits, so
    dropping one section does not shift the others in the same request.
    """

    count = len(split.sections)
    seen: set[int] = set()

    for edit in edits:
        if not 0 <= edit.section < count:
            raise SchemeEditError(f"There is no section {edit.section}.")

        if edit.section in seen:
            raise SchemeEditError(f"Section {edit.section} is edited twice.")

        seen.add(edit.section)
        section = split.sections[edit.section]

        if edit.class_level is not None:
            try:
                section.class_level = validate_class_level(edit.class_level)
            except ValueError as exc:
                raise SchemeEditError(str(exc)) from exc

            section.class_source = "chosen"
            section.class_note = ""

        if edit.subject is not None:
            name = " ".join(edit.subject.split())

            if not name or len(name) > MAX_SUBJECT_LENGTH:
                raise SchemeEditError(
                    f"A subject name must be 1 to {MAX_SUBJECT_LENGTH} characters."
                )

            known = match_subject(name)
            section.subject = known or name
            section.subject_known = known is not None

        if edit.term is not None:
            if edit.term not in (0, 1, 2, 3):
                raise SchemeEditError("A term must be 1, 2 or 3 (or 0 for none).")

            section.term = edit.term

        for index, title in edit.rename_topics.items():
            if not 0 <= index < len(section.topics):
                raise SchemeEditError(f"{section.label} has no topic {index}.")

            title = " ".join(title.split())

            if not title or len(title) > MAX_TITLE_LENGTH:
                raise SchemeEditError(
                    f"A topic title must be 1 to {MAX_TITLE_LENGTH} characters."
                )

            section.topics[index].title = title

        for index in edit.drop_topics:
            if not 0 <= index < len(section.topics):
                raise SchemeEditError(f"{section.label} has no topic {index}.")

        dropped = set(edit.drop_topics)
        section.topics = [
            topic for index, topic in enumerate(section.topics) if index not in dropped
        ]

    dropped_sections = {edit.section for edit in edits if edit.drop}
    dropped_sections |= {
        index for index, section in enumerate(split.sections) if not section.topics
    }
    split.sections = [
        section
        for index, section in enumerate(split.sections)
        if index not in dropped_sections
    ]
    # Sections moved, so issues that point at them are rebuilt by review().
    return review(split, reference)


# --------------------------------------------------------------------------
# JSON


def split_to_dict(split: SchemeSplit) -> dict[str, Any]:
    return {
        "sections": [asdict(section) for section in split.sections],
        "issues": [asdict(issue) for issue in split.issues],
        "skipped": [list(item) for item in split.skipped],
    }


def split_from_dict(data: dict[str, Any]) -> SchemeSplit:
    sections = []

    for raw in data.get("sections", []):
        topics = [
            SchemeTopic(
                title=topic["title"],
                details=list(topic.get("details", [])),
                weeks=tuple(topic.get("weeks", ())),
                line=topic.get("line", 0),
            )
            for topic in raw.get("topics", [])
        ]
        breaks = [
            SchemeBreak(
                text=item["text"],
                weeks=tuple(item.get("weeks", ())),
                line=item.get("line", 0),
            )
            for item in raw.get("breaks", [])
        ]
        sections.append(
            SchemeSection(
                class_level=raw["class_level"],
                class_source=raw["class_source"],
                subject=raw["subject"],
                subject_known=raw["subject_known"],
                term=raw["term"],
                line=raw["line"],
                block=raw["block"],
                topics=topics,
                breaks=breaks,
                class_note=raw.get("class_note", ""),
            )
        )

    issues = [Issue(**issue) for issue in data.get("issues", [])]
    skipped = [(int(line), str(text)) for line, text in data.get("skipped", [])]
    return SchemeSplit(sections=sections, issues=issues, skipped=skipped)
