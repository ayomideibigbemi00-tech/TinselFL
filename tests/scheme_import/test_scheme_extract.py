"""Reading text out of uploaded schemes: Word, PDF and pasted text."""

import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest
from pypdf import PdfWriter

from tinsel_edu.scheme_import import (
    SchemeFileError,
    default_reference,
    extract_text,
    read_scheme,
)
from tinsel_edu.scheme_import.extract import MAX_UPLOAD_BYTES

FIXTURES = Path(__file__).parent / "fixtures"
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def paragraph(text: str) -> str:
    return f"<w:p><w:r><w:t>{escape(text)}</w:t></w:r></w:p>"


def table(rows: list[list[str | list[str]]]) -> str:
    """A Word table; a cell given as a list holds several paragraphs."""

    body = ""

    for row in rows:
        cells = ""

        for cell in row:
            parts = cell if isinstance(cell, list) else [cell]
            cells += "<w:tc>" + "".join(paragraph(part) for part in parts) + "</w:tc>"

        body += f"<w:tr>{cells}</w:tr>"

    return f"<w:tbl>{body}</w:tbl>"


def docx(body: str, prolog: str = "") -> bytes:
    xml = f"{prolog}<w:document {W}><w:body>{body}</w:body></w:document>"
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", xml)

    return buffer.getvalue()


def blank_pdf(pages: int = 2) -> bytes:
    writer = PdfWriter()

    for _ in range(pages):
        writer.add_blank_page(width=595, height=842)

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_word_document_with_headings_and_a_table():
    body = (
        paragraph("JSS 1 MATHEMATICS SCHEME OF WORK FIRST TERM")
        + table(
            [
                ["WEEK", "TOPIC", "CONTENT"],
                ["1", "Whole numbers", ["Place value", "Reading large numbers"]],
                ["2-3", "Fractions", "Proper and improper fractions"],
                ["4", "Mid-term break", ""],
            ]
        )
        + paragraph("SECOND TERM")
        + paragraph("Week 1: Approximation")
    )
    extracted, split = read_scheme(docx(body), "scheme.docx", default_reference())

    assert extracted.file_kind == "docx"
    assert "1 | Whole numbers | Place value • Reading large numbers" in extracted.lines
    first, second = split.sections
    assert [(t.weeks, t.title, t.details) for t in first.topics] == [
        ((1,), "Whole numbers", ["Place value", "Reading large numbers"]),
        ((2, 3), "Fractions", ["Proper and improper fractions"]),
    ]
    assert [item.text for item in first.breaks] == ["Mid-term break"]
    assert (second.class_level, second.term, second.topics[0].title) == (
        "jss1",
        2,
        "Approximation",
    )


def test_word_line_breaks_and_tabs():
    body = (
        "<w:p><w:r><w:t>SS 2 PHYSICS</w:t><w:br/><w:t>FIRST TERM</w:t></w:r></w:p>"
        "<w:p><w:r><w:t>Wk 1</w:t><w:tab/><w:t>Motion</w:t></w:r></w:p>"
    )
    extracted = extract_text(docx(body), "a.docx")

    assert extracted.lines == ("SS 2 PHYSICS", "FIRST TERM", "Wk 1 | Motion")


def test_word_file_with_a_doctype_is_refused():
    with pytest.raises(SchemeFileError, match="safely"):
        extract_text(
            docx(paragraph("x"), prolog='<!DOCTYPE w [<!ENTITY a "b">]>'), "a.docx"
        )


def test_empty_word_file():
    with pytest.raises(SchemeFileError, match="No text"):
        extract_text(docx(""), "a.docx")


def test_damaged_and_wrong_zip_files():
    with pytest.raises(SchemeFileError, match="damaged"):
        extract_text(b"PK\x03\x04 not really a zip", "a.docx")

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("content.xml", "<x/>")

    with pytest.raises(SchemeFileError, match="not a Word document"):
        extract_text(buffer.getvalue(), "a.docx")


def test_text_pdf_keeps_table_columns():
    extracted = extract_text((FIXTURES / "jss2-mathematics-table.pdf").read_bytes())

    assert extracted.file_kind == "pdf"
    assert extracted.pages == 1
    assert "4 - 5 | Percentages | Profit and loss; simple interest" in extracted.lines


def test_scanned_pdf_is_explained():
    with pytest.raises(SchemeFileError, match="scanned"):
        extract_text(blank_pdf(), "scan.pdf")


def test_damaged_pdf():
    with pytest.raises(SchemeFileError, match="damaged"):
        extract_text(b"%PDF-1.4 nonsense", "a.pdf")


def test_old_word_files_photos_and_empty_files():
    with pytest.raises(SchemeFileError, match=r"\.docx"):
        extract_text(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64, "a.doc")

    with pytest.raises(SchemeFileError, match="photo"):
        extract_text(b"\xff\xd8\xff\xe0" + b"\0" * 64, "page.jpg")

    with pytest.raises(SchemeFileError, match="empty"):
        extract_text(b"", "a.txt")


def test_files_over_the_size_limit():
    with pytest.raises(SchemeFileError, match="10 MB"):
        extract_text(b"a" * (MAX_UPLOAD_BYTES + 1), "big.txt")


@pytest.mark.parametrize(
    "data",
    [
        "JSS 1 MATHS\nWeek 1: Fractions – halves\n".encode(),
        "﻿JSS 1 MATHS\nWeek 1: Fractions – halves\n".encode(),
        "JSS 1 MATHS\r\nWeek 1: Fractions – halves\r\n".encode("utf-16"),
        "JSS 1 MATHS\nWeek 1: Fractions – halves\n".encode("cp1252"),
    ],
)
def test_text_in_common_encodings(data):
    extracted = extract_text(data, "scheme.txt")

    assert extracted.file_kind == "text"
    assert extracted.lines[:2] == ("JSS 1 MATHS", "Week 1: Fractions – halves")


def test_pasted_table_cells():
    extracted = extract_text(b"1\tFractions\tHalves\n", "")

    assert extracted.lines[0] == "1 | Fractions | Halves"


def test_locked_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.encrypt("secret", algorithm="RC4-128")
    buffer = io.BytesIO()
    writer.write(buffer)

    with pytest.raises(SchemeFileError, match="password"):
        extract_text(buffer.getvalue(), "locked.pdf")
