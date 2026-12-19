import os
import sqlite3
from contextlib import closing

import pytest

from tinsel_edu.database import Database
from tinsel_edu.directory import Directory
from tinsel_edu.upgrade_snapshots import (
    SNAPSHOT_DIRECTORY,
    snapshot_before_upgrade,
)


def _legacy_content_database(tmp_path, institution_id="legacy"):
    """A database from before learning_content had regular_body."""

    database = Database(institution_id, database_directory=tmp_path)

    with closing(sqlite3.connect(database.database_path)) as connection:
        connection.executescript(
            """
            CREATE TABLE learning_content (
                content_id TEXT PRIMARY KEY,
                concept_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                position INTEGER NOT NULL DEFAULT 0
            );
            INSERT INTO learning_content VALUES ('c1', 'a', 'lesson', 'T', 'B', 0);
            """
        )

    return database


def _copies(folder, stem):
    return sorted((folder / SNAPSHOT_DIRECTORY).glob(f"{stem}-*.db"))


def test_upgrading_an_older_database_copies_it_first(tmp_path):
    database = _legacy_content_database(tmp_path)

    database.initialize()

    (copy,) = _copies(tmp_path, "legacy")

    # The copy is the database as it was before the new column.
    with closing(sqlite3.connect(copy)) as connection:
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(learning_content)")
        }
        rows = connection.execute(
            "SELECT content_id, body FROM learning_content"
        ).fetchall()

    assert "regular_body" not in columns
    assert rows == [("c1", "B")]

    # The live database was upgraded and kept its row.
    with closing(database.connect()) as connection:
        row = connection.execute(
            "SELECT body, regular_body FROM learning_content"
        ).fetchone()

    assert (row["body"], row["regular_body"]) == ("B", "")


def test_up_to_date_and_new_databases_are_not_copied(tmp_path):
    database = Database("fresh", database_directory=tmp_path)

    database.initialize()
    database.initialize()

    assert not (tmp_path / SNAPSHOT_DIRECTORY).exists()


def test_a_second_start_after_an_upgrade_makes_no_new_copy(tmp_path):
    database = _legacy_content_database(tmp_path)

    database.initialize()
    database.initialize()

    assert len(_copies(tmp_path, "legacy")) == 1


def test_copies_sit_outside_the_institution_file_listing(tmp_path):
    _legacy_content_database(tmp_path).initialize()

    # Backups and anything else that lists institutions use "*.db" in the
    # folder itself; the copies must never look like another school.
    assert [path.name for path in tmp_path.glob("*.db")] == ["legacy.db"]


def test_only_the_newest_copies_are_kept_per_database(tmp_path):
    path = tmp_path / "school.db"
    other = tmp_path / "school-two.db"

    for target in (path, other):
        with closing(sqlite3.connect(target)) as connection, connection:
            connection.execute("CREATE TABLE t (x)")

    made = []

    for step in range(5):
        copy = snapshot_before_upgrade(path, keep=3)
        os.utime(copy, ns=(step * 10**9, step * 10**9))
        made.append(copy)

    other_copy = snapshot_before_upgrade(other, keep=3)

    assert _copies(tmp_path, "school") != []
    kept = sorted(
        p for p in (tmp_path / SNAPSHOT_DIRECTORY).iterdir() if p != other_copy
    )
    assert kept == sorted(made[-3:])
    assert other_copy.exists()


def test_nothing_to_copy_for_a_missing_or_empty_file(tmp_path):
    assert snapshot_before_upgrade(tmp_path / "absent.db") is None

    empty = tmp_path / "empty.db"
    empty.touch()

    assert snapshot_before_upgrade(empty) is None
    assert not (tmp_path / SNAPSHOT_DIRECTORY).exists()


def test_keep_must_be_positive(tmp_path):
    with pytest.raises(ValueError):
        snapshot_before_upgrade(tmp_path / "x.db", keep=0)


def test_older_directory_is_copied_before_its_upgrade(tmp_path):
    path = tmp_path / "directory.db"

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript(
            """
            CREATE TABLE memberships (
                membership_id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL,
                institution_id TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'active')),
                created_at INTEGER NOT NULL
            );
            """
        )

    Directory(path, tmp_path / "institutions").initialize()

    copies = _copies(tmp_path, "directory")
    assert copies, "the directory was upgraded without a copy"

    with closing(sqlite3.connect(copies[0])) as connection:
        sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE name = 'memberships'"
        ).fetchone()[0]

    assert "'suspended'" not in sql

    # Starting again on the upgraded directory copies nothing more.
    before = len(_copies(tmp_path, "directory"))
    Directory(path, tmp_path / "institutions").initialize()
    assert len(_copies(tmp_path, "directory")) == before


def test_a_fresh_directory_makes_no_copies(tmp_path):
    Directory(tmp_path / "directory.db", tmp_path / "institutions").initialize()

    assert not (tmp_path / SNAPSHOT_DIRECTORY).exists()
    assert not (tmp_path / "institutions" / SNAPSHOT_DIRECTORY).exists()
