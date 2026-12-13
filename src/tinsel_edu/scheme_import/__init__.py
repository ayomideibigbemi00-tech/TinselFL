"""Read a school's uploaded scheme of work and split it into classes.

Stage 1 of curriculum upload (see docs/curriculum-upload.md):

1. ``extract.extract_text`` reads a .docx, a text PDF or pasted text.
2. ``split.split_scheme`` splits it by class, subject, term and week using
   the document's own headings. No model is used.
3. ``reference.check_classes`` fills in classes the scheme leaves out, when
   the topics clearly match one of Tinsel's classes, and flags labels that
   look wrong.

The school admin then confirms or corrects the split. Nothing here touches a
database or calls a model.
"""

from pathlib import Path

from .extract import ExtractedText, SchemeFileError, extract_text, text_lines
from .reference import (
    ClassReference,
    TopicMatch,
    check_classes,
    load_reference,
    match_topics,
)
from .split import (
    CHECK,
    MUST_FIX,
    NOTE,
    Issue,
    SchemeBreak,
    SchemeSection,
    SchemeSplit,
    SchemeTopic,
    split_scheme,
)


def read_scheme(
    data: bytes, filename: str = "", reference: ClassReference | None = None
) -> tuple[ExtractedText, SchemeSplit]:
    """Extract, split and check an upload in one call."""

    extracted = extract_text(data, filename)
    split = split_scheme(extracted.lines)

    for note in extracted.notes:
        split.issues.append(Issue(CHECK, "file_note", note))

    return extracted, check_classes(split, reference)


def default_reference(root: Path | None = None) -> ClassReference:
    """Tinsel's NERDC bundles as the class reference."""

    if root is None:
        root = Path(__file__).resolve().parents[3] / "curricula" / "nerdc"

    return load_reference(root)


__all__ = [
    "CHECK",
    "MUST_FIX",
    "NOTE",
    "ClassReference",
    "ExtractedText",
    "Issue",
    "SchemeBreak",
    "SchemeFileError",
    "SchemeSection",
    "SchemeSplit",
    "SchemeTopic",
    "TopicMatch",
    "check_classes",
    "default_reference",
    "extract_text",
    "load_reference",
    "match_topics",
    "read_scheme",
    "split_scheme",
    "text_lines",
]
