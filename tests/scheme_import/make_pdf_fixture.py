"""Rebuild tests/scheme_import/fixtures/jss2-mathematics-table.pdf.

Run by hand only when the fixture must change (needs ``pip install reportlab``):

    python tests/scheme_import/make_pdf_fixture.py

The text is Tinsel's own wording, laid out like the table-style schemes of
work Nigerian schools publish: a heading per class, subject and term, then a
Week | Topic | Content table with week ranges and exam weeks.
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).parent / "fixtures" / "jss2-mathematics-table.pdf"

TERMS = {
    "FIRST TERM": [
        ("1", "Whole numbers", "Place value up to billions"),
        ("2", "Standard form", "Large and small numbers in standard form"),
        ("3", "Ratio", "Sharing in a given ratio"),
        ("4 - 5", "Percentages", "Profit and loss; simple interest"),
        ("6", "Midterm Break", ""),
        ("7", "Algebraic expressions", "Expanding brackets; factorising"),
        ("11 - 13", "Revision & Exams", ""),
    ],
    "SECOND TERM": [
        ("1", "Simple equations", "Equations with fractions"),
        ("2", "Linear graphs", "Tables of values; plotting points"),
        ("3", "Angles of elevation", "Scale drawing of heights"),
    ],
}


def build() -> None:
    styles = getSampleStyleSheet()
    story = []

    for term, rows in TERMS.items():
        story.append(
            Paragraph(f"JSS 2 MATHEMATICS SCHEME OF WORK {term}", styles["Heading2"])
        )
        table = Table([("WEEK", "TOPIC", "CONTENT")] + rows, colWidths=[60, 160, 260])
        table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey)]))
        story += [table, Spacer(1, 16)]

    SimpleDocTemplate(str(OUT), pagesize=A4).build(story)


if __name__ == "__main__":
    build()
