"""Encrypted database backups: making, checking and restoring them."""

import hashlib
import io
import json
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import pytest

from tinsel_edu import backup
from tinsel_edu.backup import (
    BackupError,
    create_backup,
    decrypt_database,
    find_sources,
    read_backup,
    read_header,
    restore_backup,
    verify_backup,
)
from tinsel_edu.database import Database
from tinsel_edu.directory import Directory

PASSPHRASE = b"correct horse battery staple"


@pytest.fixture(scope="module")
def keys():
    from cryptography.hazmat.primitives.asymmetric import rsa

    private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    return private, private.public_key()


@pytest.fixture(scope="module")
def other_keys():
    from cryptography.hazmat.primitives.asymmetric import rsa

    private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    return private, private.public_key()


def _note(path: Path, text: str) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS notes (text TEXT)")
        connection.execute("INSERT INTO notes VALUES (?)", (text,))


def _notes(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return [row[0] for row in connection.execute("SELECT text FROM notes")]


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    directory = Directory()
    directory.initialize()
    directory.create_school("school_a", "School A", "active")
    directory.create_school("school_b", "School B", "active")
    _note(Path("data/institutions/school_a.db"), "a1")
    _note(Path("data/institutions/school_b.db"), "b1")
    return tmp_path


def test_finds_the_directory_and_every_institution(data):
    names = [source.name for source in find_sources()]

    assert names[0] == "directory"
    assert {"school_a", "school_b", "tinsel_independent"} <= set(names)


def test_ignores_files_that_are_not_institution_databases(data):
    Path("data/institutions/directory.db").write_bytes(b"")
    Path("data/institutions/not a school.db").write_bytes(b"")
    Path("data/institutions/notes.txt").write_text("x")

    names = [source.name for source in find_sources()]

    assert names.count("directory") == 1
    assert "not a school" not in names


def test_backup_round_trip_restores_each_school_separately(data, keys):
    private, public = keys
    blob, manifest = create_backup(find_sources(), public)

    assert {entry["kind"] for entry in manifest["files"]} == {
        "directory",
        "institution",
    }

    _note(Path("data/institutions/school_a.db"), "a2 (after the backup)")
    _note(Path("data/institutions/school_b.db"), "b2 (after the backup)")

    restored, aside = restore_backup(
        blob, private, only=["school_a"], aside_root=Path("data/aside")
    )

    assert restored == ["school_a"]
    assert _notes(Path("data/institutions/school_a.db")) == ["a1"]
    # The other school is untouched.
    assert _notes(Path("data/institutions/school_b.db")) == [
        "b1",
        "b2 (after the backup)",
    ]
    # The replaced file is kept, not deleted.
    assert _notes(aside / "school_a.db") == ["a1", "a2 (after the backup)"]


def test_restore_all_including_the_directory(data, keys):
    private, public = keys
    blob, _ = create_backup(find_sources(), public)
    Path("data/directory.db").unlink()

    restored, _ = restore_backup(blob, private, only=None)

    assert "directory" in restored
    assert Directory().get_institution("school_a").name == "School A"


def test_restore_into_an_empty_machine(tmp_path, data, keys):
    private, public = keys
    blob, _ = create_backup(find_sources(), public)
    target = tmp_path / "fresh"

    restore_backup(
        blob,
        private,
        directory_path=target / "directory.db",
        institutions_directory=target / "institutions",
        aside_root=target / "aside",
    )

    assert _notes(target / "institutions" / "school_b.db") == ["b1"]
    assert not (target / "aside").exists()


def test_the_backup_holds_no_readable_data(data, keys):
    _, public = keys
    _note(Path("data/institutions/school_a.db"), "Adaeze Okafor scored 7/10")
    blob, _ = create_backup(find_sources(), public)

    assert b"Adaeze" not in blob
    assert b"SQLite format 3" not in blob


def test_snapshot_is_consistent_while_the_database_is_open(data, keys):
    private, public = keys
    path = Path("data/institutions/school_a.db")

    with closing(sqlite3.connect(path)) as writer:
        writer.execute("BEGIN")
        writer.execute("INSERT INTO notes VALUES ('uncommitted')")
        blob, _ = create_backup(find_sources(), public)
        writer.rollback()

    _, files = read_backup(blob)
    _, database = decrypt_database(files["school_a"], private)
    copy = data / "copy.db"
    copy.write_bytes(database)

    assert _notes(copy) == ["a1"]


def test_institution_databases_with_schema_survive(data, keys):
    private, public = keys
    Database("school_c").initialize()
    blob, _ = create_backup(find_sources(), public)

    names = [header["name"] for header in verify_backup(blob, private)]

    assert "school_c" in names


def test_the_wrong_key_is_refused(data, keys, other_keys):
    _, public = keys
    wrong_private, _ = other_keys
    blob, _ = create_backup(find_sources(), public)

    with pytest.raises(BackupError, match="different key"):
        verify_backup(blob, wrong_private)


def _rebuild(blob: bytes, name: str, change) -> bytes:
    """A copy of a backup with one file changed and its manifest kept honest."""

    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        members = {
            entry["file"]: archive.read(entry["file"]) for entry in manifest["files"]
        }

    members[name + ".tbak"] = change(members[name + ".tbak"])

    for entry in manifest["files"]:
        entry["sha256"] = hashlib.sha256(members[entry["file"]]).hexdigest()

    out = io.BytesIO()

    with zipfile.ZipFile(out, "w") as archive:
        for member, content in members.items():
            archive.writestr(member, content)
        archive.writestr("manifest.json", json.dumps(manifest))

    return out.getvalue()


def test_tampering_is_detected(data, keys):
    private, public = keys
    blob, _ = create_backup(find_sources(), public)

    flipped = _rebuild(blob, "school_a", lambda b: b[:-1] + bytes([b[-1] ^ 1]))

    with pytest.raises(BackupError, match="damaged or was changed"):
        verify_backup(flipped, private)


def test_a_header_edit_is_detected(data, keys):
    private, public = keys
    blob, _ = create_backup(find_sources(), public)

    renamed = _rebuild(
        blob,
        "school_a",
        lambda b: b.replace(b'"name": "school_a"', b'"name": "school_b"'),
    )

    with pytest.raises(BackupError):
        verify_backup(renamed, private)


def test_a_damaged_zip_is_detected_before_decrypting(data, keys):
    _, public = keys
    blob, _ = create_backup(find_sources(), public)

    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        members = {
            entry["file"]: archive.read(entry["file"]) for entry in manifest["files"]
        }

    members["school_b.tbak"] = members["school_b.tbak"][:-5]
    out = io.BytesIO()

    with zipfile.ZipFile(out, "w") as archive:
        for member, content in members.items():
            archive.writestr(member, content)
        archive.writestr("manifest.json", json.dumps(manifest))

    with pytest.raises(BackupError, match="checksum"):
        read_backup(out.getvalue())


def test_a_restore_that_fails_changes_nothing(data, keys, other_keys):
    _, public = keys
    wrong_private, _ = other_keys
    blob, _ = create_backup(find_sources(), public)
    _note(Path("data/institutions/school_a.db"), "a2")

    with pytest.raises(BackupError):
        restore_backup(blob, wrong_private, only=["school_a"])

    assert _notes(Path("data/institutions/school_a.db")) == ["a1", "a2"]
    assert not Path("data/restore-aside").exists()


def test_restoring_an_unknown_name_is_refused(data, keys):
    private, public = keys
    blob, _ = create_backup(find_sources(), public)

    with pytest.raises(BackupError, match="Not in this backup"):
        restore_backup(blob, private, only=["school_z"])


def test_header_is_readable_without_the_key(data, keys):
    _, public = keys
    blob, _ = create_backup(find_sources(), public)
    _, files = read_backup(blob)
    header = read_header(files["school_a"])

    assert header["name"] == "school_a"
    assert header["kind"] == "institution"


def test_small_or_non_rsa_public_keys_are_refused():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec, rsa

    small = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    curve = ec.generate_private_key(ec.SECP256R1())

    for key in (small, curve):
        pem = key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        with pytest.raises(BackupError, match="RSA"):
            backup.load_public_key(pem)

    with pytest.raises(BackupError, match="not a valid"):
        backup.load_public_key("not a key")


def test_no_databases_is_an_error(tmp_path, keys):
    _, public = keys

    with pytest.raises(BackupError, match="no databases"):
        create_backup(find_sources(tmp_path / "x.db", tmp_path / "none"), public)


def test_command_line_keygen_create_verify_restore(data, monkeypatch, capsys):
    monkeypatch.setenv("TINSEL_BACKUP_PASSPHRASE", PASSPHRASE.decode())

    assert backup.main(["keygen", "--private", "k.pem", "--public", "k.pub"]) == 0
    assert b"ENCRYPTED" in Path("k.pem").read_bytes()
    # Never overwrites a key.
    assert backup.main(["keygen", "--private", "k.pem", "--public", "k2.pub"]) == 1

    assert backup.main(["create", "--public-key", "k.pub", "--out", "b.zip"]) == 0
    assert backup.main(["verify", "b.zip", "--key", "k.pem"]) == 0
    assert "passed SQLite's checks" in capsys.readouterr().out

    # Restore needs an explicit choice.
    assert backup.main(["restore", "b.zip", "--key", "k.pem"]) == 1

    _note(Path("data/institutions/school_b.db"), "b2")
    assert (
        backup.main(["restore", "b.zip", "--key", "k.pem", "--only", "school_b"]) == 0
    )
    assert _notes(Path("data/institutions/school_b.db")) == ["b1"]

    monkeypatch.setenv("TINSEL_BACKUP_PASSPHRASE", "wrong")
    assert backup.main(["verify", "b.zip", "--key", "k.pem"]) == 1
    assert "wrong passphrase" in capsys.readouterr().err


def test_one_unreadable_database_does_not_stop_the_others(data, keys):
    private, public = keys
    Path("data/institutions/broken.db").write_bytes(b"not a database at all" * 100)

    blob, manifest = create_backup(find_sources(), public)

    assert manifest["failed"] == ["broken"]
    names = [header["name"] for header in verify_backup(blob, private)]
    assert {"directory", "school_a", "school_b"} <= set(names)
    assert "broken" not in names


def test_create_command_reports_unreadable_databases(data, keys, capsys):
    from cryptography.hazmat.primitives import serialization

    Path("data/institutions/broken.db").write_bytes(b"x" * 2048)
    Path("k.pub").write_bytes(
        keys[1].public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )

    assert backup.main(["create", "--public-key", "k.pub", "--out", "b.zip"]) == 1
    assert Path("b.zip").exists()
    assert "Could not read: broken" in capsys.readouterr().err
