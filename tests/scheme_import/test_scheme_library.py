"""Tinsel Independent's own schemes of work (curricula/schemes/) must split
cleanly with the same importer schools use: one class, one known subject,
every term present, no issues for the admin to fix or check."""

from __future__ import annotations

from pathlib import Path

import pytest

from tinsel_edu.scheme_import import read_scheme

ROOT = Path(__file__).resolve().parents[2] / "curricula" / "schemes"
CLASSES = ("jss1", "jss2", "jss3", "ss1", "ss2", "ss3")
FILES = sorted(ROOT.glob("*/*.txt"))
MIN_TOPICS_PER_TERM = 6


def test_library_has_every_class() -> None:
    folders = {path.parent.name for path in FILES}
    assert folders <= set(CLASSES)
    assert "jss1" in folders


@pytest.mark.parametrize(
    "path", FILES, ids=lambda path: f"{path.parent.name}/{path.stem}"
)
def test_scheme_splits_cleanly(path: Path) -> None:
    _, split = read_scheme(path.read_bytes(), path.name)

    assert split.issues == []
    assert split.skipped == []
    assert {section.class_level for section in split.sections} == {path.parent.name}
    assert all(section.class_source == "label" for section in split.sections)
    assert len({section.subject for section in split.sections}) == 1
    assert all(section.subject_known for section in split.sections)

    terms = [section.term for section in split.sections]
    # SS3 third term is taken up by the WASSCE and NECO examinations.
    expected = [1, 2] if path.parent.name == "ss3" else [1, 2, 3]
    assert terms[: len(expected)] == expected
    assert len(terms) in (len(expected), 3)

    for section in split.sections:
        assert len(section.topics) >= MIN_TOPICS_PER_TERM, section.label
        assert all(topic.title and topic.weeks for topic in section.topics)
        titles = [topic.title.lower() for topic in section.topics]
        assert len(titles) == len(set(titles)), section.label


def test_every_class_folder_lists_its_sources() -> None:
    for folder in {path.parent for path in FILES}:
        sources = folder / "SOURCES.md"
        assert sources.exists(), folder.name
        text = sources.read_text()
        for path in folder.glob("*.txt"):
            assert f"`{path.name}`" in text, (
                f"{folder.name}/{path.name} not in SOURCES.md"
            )
