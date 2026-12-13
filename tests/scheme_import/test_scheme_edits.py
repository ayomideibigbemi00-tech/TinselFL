"""Corrections to a split, JSON round trips and storage in a school's database."""

from pathlib import Path

import pytest

from tinsel_edu.database import Database
from tinsel_edu.scheme_import import default_reference, read_scheme
from tinsel_edu.scheme_import.edits import (
    SchemeEditError,
    SectionEdit,
    apply_edits,
    split_from_dict,
    split_to_dict,
)
from tinsel_edu.scheme_uploads import (
    CONFIRMED,
    SchemeUploadError,
    SchemeUploadRepository,
)

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def reference():
    return default_reference()


def read(text: str, reference):
    return read_scheme(text.encode(), "", reference)


def test_choosing_a_class_clears_the_must_fix(reference):
    _, split = read("BASIC SCIENCE\nFIRST TERM\n- Living things\n", reference)
    assert not split.can_confirm

    apply_edits(split, [SectionEdit(0, class_level="jss1")], reference)

    assert split.can_confirm
    assert split.sections[0].class_source == "chosen"
    assert split.issues == []


def test_a_correction_can_create_a_duplicate(reference):
    _, split = read(
        "JSS 1 MATHEMATICS FIRST TERM\n- Fractions\n"
        "JSS 1 MATHEMATICS SECOND TERM\n- Decimals\n",
        reference,
    )

    apply_edits(split, [SectionEdit(1, term=1)], reference)

    assert [issue.code for issue in split.issues] == ["duplicate_section"]


def test_dropping_sections_and_topics(reference):
    _, split = read(
        "JSS 1 MATHEMATICS FIRST TERM\n- Fractions\n- Decimals\n"
        "JSS 1 MUSIC FIRST TERM\n- Rhythm\n",
        reference,
    )

    apply_edits(
        split,
        [
            SectionEdit(0, drop_topics=[0], rename_topics={1: "Decimal fractions"}),
            SectionEdit(1, drop=True),
        ],
        reference,
    )

    assert [(s.subject, [t.title for t in s.topics]) for s in split.sections] == [
        ("Mathematics", ["Decimal fractions"])
    ]


def test_a_section_left_with_no_topics_is_dropped(reference):
    _, split = read("JSS 1 MUSIC FIRST TERM\n- Rhythm\n", reference)

    apply_edits(split, [SectionEdit(0, drop_topics=[0])], reference)

    assert split.sections == []


@pytest.mark.parametrize(
    "edit",
    [
        SectionEdit(3),
        SectionEdit(0, class_level="primary1"),
        SectionEdit(0, subject="   "),
        SectionEdit(0, term=4),
        SectionEdit(0, drop_topics=[9]),
        SectionEdit(0, rename_topics={0: ""}),
    ],
)
def test_bad_edits(reference, edit):
    _, split = read("JSS 1 MUSIC FIRST TERM\n- Rhythm\n", reference)

    with pytest.raises(SchemeEditError):
        apply_edits(split, [edit], reference)


def test_editing_one_section_twice_in_one_request(reference):
    _, split = read("JSS 1 MUSIC FIRST TERM\n- Rhythm\n", reference)

    with pytest.raises(SchemeEditError, match="twice"):
        apply_edits(split, [SectionEdit(0, term=2), SectionEdit(0, term=3)], reference)


def test_json_round_trip(reference):
    _, split = read_scheme(
        (FIXTURES / "unified-web-page.txt").read_bytes(), "", reference
    )

    again = split_from_dict(split_to_dict(split))

    assert again == split


def test_uploads_are_stored_in_the_schools_database(tmp_path, reference):
    database = Database("school_a", tmp_path)
    database.initialize()
    uploads = SchemeUploadRepository(database)
    extracted, split = read("BASIC SCIENCE\nFIRST TERM\n- Living things\n", reference)

    upload = uploads.add(
        filename="scheme.txt",
        file_kind=extracted.file_kind,
        uploaded_by="head",
        training_allowed=True,
        lines=extracted.lines,
        split=split,
    )

    with pytest.raises(SchemeUploadError, match="must fix"):
        uploads.confirm(upload.upload_id, "head")

    uploads.save_split(
        upload.upload_id,
        apply_edits(split, [SectionEdit(0, class_level="ss1")], reference),
    )
    confirmed = uploads.confirm(upload.upload_id, "head")
    stored = uploads.get(upload.upload_id)

    assert confirmed.status == stored.status == CONFIRMED
    assert stored.training_allowed is True
    assert stored.split.sections[0].class_level == "ss1"
    assert stored.lines == list(extracted.lines)
    assert [item.upload_id for item in uploads.list()] == [upload.upload_id]

    with pytest.raises(SchemeUploadError, match="already confirmed"):
        uploads.save_split(upload.upload_id, stored.split)

    with pytest.raises(KeyError):
        uploads.get("missing")


def test_a_confirm_that_loses_a_race_is_refused(tmp_path, reference, monkeypatch):
    database = Database("school_a", tmp_path)
    database.initialize()
    uploads = SchemeUploadRepository(database)
    extracted, split = read("MATHEMATICS\nJSS 1\nFIRST TERM\n- Fractions\n", reference)
    upload = uploads.add(
        filename="",
        file_kind=extracted.file_kind,
        uploaded_by="head",
        training_allowed=False,
        lines=extracted.lines,
        split=split,
    )
    # Both admins read the draft; the other one writes first.
    draft = uploads.get(upload.upload_id)
    uploads.confirm(upload.upload_id, "other")
    monkeypatch.setattr(uploads, "get", lambda upload_id: draft)

    with pytest.raises(SchemeUploadError, match="already confirmed"):
        uploads.confirm(upload.upload_id, "head")

    with pytest.raises(SchemeUploadError, match="already confirmed"):
        uploads.save_split(upload.upload_id, draft.split)
