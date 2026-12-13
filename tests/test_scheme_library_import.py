"""Importing Tinsel's own schemes of work into an institution."""

from pathlib import Path

import pytest

from tinsel_edu.content_jobs import QUEUED, REUSED, UNSUPPORTED, ContentJobRepository
from tinsel_edu.database import Database
from tinsel_edu.scheme_library import (
    SCHEMES_ROOT,
    import_library,
    library_name,
    main,
    scheme_files,
)
from tinsel_edu.scheme_uploads import CONFIRMED, SchemeUploadRepository

MATHS = """JSS 1 MATHEMATICS
FIRST TERM
Week 1: Whole numbers and place value
Week 2: Fractions: types of fractions, equivalent fractions
Week 3: Estimation and approximation in market prices
Week 4: Revision
"""

SCIENCE = """JSS 1 INTERMEDIATE SCIENCE
FIRST TERM
Week 1: Living and non-living things
Week 2: Matter and its states
"""

NO_CLASS = """MATHEMATICS
FIRST TERM
Week 1: Whole numbers
"""


@pytest.fixture
def library(tmp_path):
    root = tmp_path / "schemes"
    (root / "jss1").mkdir(parents=True)
    (root / "jss1" / "mathematics.txt").write_text(MATHS)
    (root / "jss1" / "intermediate-science.txt").write_text(SCIENCE)
    (root / "jss1" / "SOURCES.md").write_text("not a scheme")
    (root / "README.md").write_text("not a scheme")
    return root


@pytest.fixture
def database(tmp_path):
    database = Database("tinsel_independent", tmp_path / "institutions")
    database.initialize()
    return database


def test_the_real_library_has_every_file():
    files = scheme_files()

    assert len(files) == 105
    assert library_name(files[0]) == "jss1/business-studies.txt"
    assert all(path.suffix == ".txt" for path in files)


def test_import_confirms_and_plans_every_file(library, database):
    summary = import_library(database, root=library)

    assert [item.path for item in summary.files] == [
        "jss1/intermediate-science.txt",
        "jss1/mathematics.txt",
    ]
    assert summary.count("imported") == 2
    uploads = SchemeUploadRepository(database).list()
    assert {u.status for u in uploads} == {CONFIRMED}
    assert {u.uploaded_by for u in uploads} == {"tinsel"}
    assert all(u.training_allowed for u in uploads)

    counts = ContentJobRepository(database).counts()
    assert counts[UNSUPPORTED] == 2  # science waits
    assert counts[REUSED] + counts[QUEUED] == 3  # "Revision" is not a topic
    assert summary.total("reused") == counts[REUSED]
    assert summary.total("queued") == counts[QUEUED]


def test_running_again_adds_nothing(library, database):
    import_library(database, root=library)
    jobs = len(ContentJobRepository(database).all())
    summary = import_library(database, root=library)

    assert summary.count("already") == 2
    assert summary.count("imported") == 0
    assert len(SchemeUploadRepository(database).list()) == 2
    assert len(ContentJobRepository(database).all()) == jobs


def test_a_new_file_is_added_on_the_next_run(library, database):
    import_library(database, root=library)
    (library / "jss1" / "french.txt").write_text(
        "JSS 1 FRENCH\nFIRST TERM\nWeek 1: Greetings\n"
    )
    summary = import_library(database, root=library)

    assert summary.count("imported") == 1
    assert summary.count("already") == 2


def test_a_draft_left_half_way_is_finished_not_copied(library, database):
    from tinsel_edu.scheme_import import read_scheme

    extracted, split = read_scheme(MATHS.encode(), "mathematics.txt")
    SchemeUploadRepository(database).add(
        filename="jss1/mathematics.txt",
        file_kind="text",
        uploaded_by="tinsel",
        training_allowed=True,
        lines=extracted.lines,
        split=split,
    )
    import_library(database, root=library)
    uploads = SchemeUploadRepository(database).list()

    assert len(uploads) == 2
    assert {u.status for u in uploads} == {CONFIRMED}
    assert ContentJobRepository(database).counts()[UNSUPPORTED] == 2


def test_a_confirmed_upload_without_jobs_is_planned(library, database):
    from tinsel_edu.scheme_import import read_scheme

    extracted, split = read_scheme(MATHS.encode(), "mathematics.txt")
    uploads = SchemeUploadRepository(database)
    upload = uploads.add(
        filename="jss1/mathematics.txt",
        file_kind="text",
        uploaded_by="tinsel",
        training_allowed=True,
        lines=extracted.lines,
        split=split,
    )
    uploads.confirm(upload.upload_id, "tinsel")
    summary = import_library(database, root=library)

    assert summary.count("already") == 1
    assert ContentJobRepository(database).for_upload(upload.upload_id)


def test_skipping_a_subject(library, database):
    summary = import_library(database, root=library, skip_subjects={"mathematics"})

    assert [(i.path, i.status) for i in summary.files] == [
        ("jss1/intermediate-science.txt", "imported"),
        ("jss1/mathematics.txt", "skipped"),
    ]
    assert [u.filename for u in SchemeUploadRepository(database).list()] == [
        "jss1/intermediate-science.txt"
    ]


def test_a_file_that_needs_fixing_is_left_out(library, database):
    (library / "jss1" / "mathematics.txt").write_text(NO_CLASS)
    summary = import_library(database, root=library)
    [bad] = [item for item in summary.files if item.status == "not_confirmed"]

    assert bad.path == "jss1/mathematics.txt"
    assert bad.problems
    assert [u.filename for u in SchemeUploadRepository(database).list()] == [
        "jss1/intermediate-science.txt"
    ]


def test_dry_run_changes_nothing(library, database):
    summary = import_library(database, root=library, dry_run=True)

    assert summary.count("imported") == 2
    assert SchemeUploadRepository(database).list() == []


def test_command_line(library, tmp_path, capsys):
    data = tmp_path / "data"
    args = ["import", "--data-dir", str(data), "--root", str(library)]

    assert main(args) == 0
    assert "Imported 2, already in 0" in capsys.readouterr().out
    assert main(args) == 0
    assert "Imported 0, already in 2" in capsys.readouterr().out
    assert (data / "institutions" / "tinsel_independent.db").exists()
    assert main([*args, "--institution", "nowhere"]) == 2


def test_command_line_reports_files_it_could_not_import(library, tmp_path, capsys):
    (library / "jss1" / "mathematics.txt").write_text(NO_CLASS)
    args = ["import", "--data-dir", str(tmp_path / "data"), "--root", str(library)]

    assert main(args) == 1
    assert "NOT IMPORTED jss1/mathematics.txt" in capsys.readouterr().out


def test_default_root_is_the_repository_library():
    assert SCHEMES_ROOT == Path(__file__).resolve().parents[1] / "curricula/schemes"
