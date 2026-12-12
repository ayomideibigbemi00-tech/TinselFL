"""Read the text out of an uploaded scheme of work.

Supported: Word documents (.docx), PDFs that contain text, and plain text
(including text pasted from a web page). Table rows come out as one line with
the cells separated by " | ", so the splitter can find week and topic columns.

Not supported, with a plain reason for the school admin:
- old Word files (.doc): save them as .docx first;
- scanned PDFs and photos: they hold pictures of text, not text. Reading
  them needs OCR, which is a later stage.

Files come from school admins, so they are treated as untrusted: sizes are
capped, a Word file's XML may not declare a DOCTYPE (which blocks entity
expansion attacks), and nothing in a file is ever executed.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from xml.etree import ElementTree

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_DOCX_XML_BYTES = 30 * 1024 * 1024
MAX_PDF_PAGES = 300
# A PDF page with less text than this is treated as a picture of a page.
MIN_TEXT_PER_PAGE = 40

CELL_SEPARATOR = " | "
_COLUMN_GAP = re.compile(r"\s{3,}")

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class SchemeFileError(ValueError):
    """The upload cannot be read. The message is written for a school admin."""


@dataclass(frozen=True)
class ExtractedText:
    """The text of an upload, one entry per line, and where it came from."""

    lines: tuple[str, ...]
    file_kind: str  # "docx", "pdf" or "text"
    pages: int = 0
    notes: tuple[str, ...] = field(default=())


def extract_text(data: bytes, filename: str = "") -> ExtractedText:
    """Read an upload. Raises SchemeFileError with a plain explanation."""

    if not data:
        raise SchemeFileError("The file is empty.")

    if len(data) > MAX_UPLOAD_BYTES:
        raise SchemeFileError(
            "The file is larger than 10 MB. Split it into smaller files, or "
            "paste the text instead."
        )

    name = filename.lower()

    if data[:4] == b"%PDF" or name.endswith(".pdf"):
        return _pdf(data)

    if data[:2] == b"PK" or name.endswith(".docx"):
        return _docx(data)

    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" or name.endswith(".doc"):
        raise SchemeFileError(
            "This is an old Word file (.doc). Open it in Word or Google Docs "
            "and save it as .docx, then upload that."
        )

    if _looks_like_image(data) or name.endswith(
        (".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".tif", ".tiff")
    ):
        raise SchemeFileError(
            "This is a photo. Tinsel can't read text from photos yet. Upload "
            "a Word file or a PDF with real text, or paste the text."
        )

    return text_lines(_decode(data))


def text_lines(text: str) -> ExtractedText:
    """Pasted text. Tabs (from copying a web or Word table) become cells."""

    lines = []

    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if "\t" in line:
            cells = [cell.strip() for cell in line.split("\t")]
            line = CELL_SEPARATOR.join(cells)

        lines.append(line)

    return ExtractedText(lines=tuple(lines), file_kind="text")


def _decode(data: bytes) -> str:
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]

    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")

    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        # Windows "ANSI" text from older editors; every byte decodes.
        return data.decode("cp1252", errors="replace")


def _looks_like_image(data: bytes) -> bool:
    return data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"


# --------------------------------------------------------------------------
# Word


def _docx(data: bytes) -> ExtractedText:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise SchemeFileError("This file is damaged or is not a Word file.") from exc

    with archive:
        try:
            info = archive.getinfo("word/document.xml")
        except KeyError as exc:
            raise SchemeFileError(
                "This is not a Word document. Upload a .docx, a PDF or text."
            ) from exc

        if info.file_size > MAX_DOCX_XML_BYTES:
            raise SchemeFileError("This Word file is too large to read.")

        with archive.open(info) as handle:
            # Read one byte past the cap so a lying size header is caught.
            xml = handle.read(MAX_DOCX_XML_BYTES + 1)

    if len(xml) > MAX_DOCX_XML_BYTES:
        raise SchemeFileError("This Word file is too large to read.")

    if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
        raise SchemeFileError("This Word file has content Tinsel can't read safely.")

    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as exc:
        raise SchemeFileError("This Word file is damaged and can't be read.") from exc

    body = root.find(f"{_W}body")
    lines: list[str] = []

    if body is not None:
        _docx_block(body, lines)

    if not any(line.strip() for line in lines):
        raise SchemeFileError(
            "No text was found in this Word file. If it holds pictures of "
            "pages, type the scheme out or paste it instead."
        )

    return ExtractedText(lines=tuple(lines), file_kind="docx")


def _docx_block(element: ElementTree.Element, lines: list[str]) -> None:
    for child in element:
        if child.tag == f"{_W}p":
            # Tabs in a paragraph line up columns, like a table.
            lines.extend(
                CELL_SEPARATOR.join(cell.strip() for cell in line.split("\t"))
                if "\t" in line
                else line
                for line in _paragraph_lines(child)
            )
        elif child.tag == f"{_W}tbl":
            _docx_table(child, lines)
        elif child.tag == f"{_W}sdt":
            content = child.find(f"{_W}sdtContent")

            if content is not None:
                _docx_block(content, lines)


def _paragraph_lines(paragraph: ElementTree.Element) -> list[str]:
    """A paragraph's text; manual line breaks start new lines, tabs stay."""

    lines = [""]

    for node in paragraph.iter():
        if node.tag == f"{_W}t" and node.text:
            lines[-1] += node.text
        elif node.tag == f"{_W}tab":
            lines[-1] += "\t"
        elif node.tag in (f"{_W}br", f"{_W}cr"):
            lines.append("")

    return lines


def _docx_table(table: ElementTree.Element, lines: list[str]) -> None:
    for row in table.findall(f"{_W}tr"):
        cells = []

        for cell in row.findall(f"{_W}tc"):
            nested = cell.findall(f"{_W}tbl")

            for inner in nested:
                _docx_table(inner, lines)

            parts = [
                " ".join(_paragraph_lines(paragraph)).replace("\t", " ").strip()
                for paragraph in cell.findall(f"{_W}p")
            ]
            # Several paragraphs in one cell are usually a list of subtopics.
            cells.append(" • ".join(part for part in parts if part))

        if any(cells):
            lines.append(CELL_SEPARATOR.join(cells))


# --------------------------------------------------------------------------
# PDF


def _pdf(data: bytes) -> ExtractedText:
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise SchemeFileError(
            "PDF reading is not installed on this server. Upload a Word file "
            "or paste the text."
        ) from exc

    try:
        reader = PdfReader(io.BytesIO(data))

        if reader.is_encrypted and not reader.decrypt(""):
            raise SchemeFileError(
                "This PDF is locked with a password. Upload an unlocked copy."
            )

        pages = list(reader.pages)
    except SchemeFileError:
        raise
    except (PyPdfError, ValueError, KeyError, TypeError, OSError) as exc:
        raise SchemeFileError("This PDF is damaged and can't be read.") from exc

    if len(pages) > MAX_PDF_PAGES:
        raise SchemeFileError(
            f"This PDF has more than {MAX_PDF_PAGES} pages. Split it into "
            "smaller files."
        )

    lines: list[str] = []
    picture_pages = 0
    characters = 0

    for page in pages:
        try:
            text = page.extract_text(extraction_mode="layout") or ""
        except Exception:  # noqa: BLE001 - a bad page must not stop the rest
            text = ""

        page_characters = sum(1 for character in text if not character.isspace())
        characters += page_characters

        if page_characters < MIN_TEXT_PER_PAGE:
            picture_pages += 1

        lines.extend(_layout_lines(text))

    if not pages or characters < MIN_TEXT_PER_PAGE * len(pages) / 2:
        raise SchemeFileError(
            "This PDF looks scanned: its pages are pictures, not text. "
            "Tinsel can't read scanned pages yet. Upload the Word file it "
            "was made from, or type or paste the scheme."
        )

    notes = ()

    if picture_pages:
        notes = (
            (
                f"{picture_pages} of {len(pages)} pages had little or no text "
                "(they may be scanned). Check that nothing is missing."
            ),
        )

    return ExtractedText(
        lines=tuple(lines), file_kind="pdf", pages=len(pages), notes=notes
    )


def _layout_lines(text: str) -> list[str]:
    """Layout-mode PDF text keeps table columns apart with runs of spaces;
    three or more spaces between words become a cell break."""

    lines = []

    for line in text.split("\n"):
        stripped = line.strip()

        if not stripped:
            lines.append("")
            continue

        cells = [cell.strip() for cell in _COLUMN_GAP.split(stripped)]
        lines.append(CELL_SEPARATOR.join(cells) if len(cells) > 1 else stripped)

    return lines
