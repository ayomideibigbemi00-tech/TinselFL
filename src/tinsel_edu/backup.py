"""Encrypted backups of Tinsel's SQLite databases, and restoring them.

A backup is one zip holding one encrypted file per database: the platform
directory (``directory.tbak``) and each institution (``<id>.tbak``). Every
file has its own random key, so one school can be checked or restored
without opening any other.

Encryption is one-way on the server: the server holds only a **public** key
(RSA, 3072 bits or more), so the backup it hands out is unreadable to the
server's host, to GitHub, and to anyone who copies it. Only the private key,
kept offline by Tinsel, can open it. Lose that key and the backups are lost
with it.

File layout (``.tbak``)::

    b"TINSELBAK1"                 magic
    4-byte big-endian length      header length
    header                        JSON (UTF-8), authenticated, not secret
    4-byte big-endian length      wrapped key length
    wrapped key                   RSA-OAEP(SHA-256) of the 32-byte AES key
    12-byte nonce
    ciphertext                    AES-256-GCM(gzip(snapshot)), header as AAD

The header records which database it is, when it was taken, the plaintext's
SHA-256 and the public key's fingerprint. It holds no learner data.

Commands (``python -m tinsel_edu.backup``):

- ``keygen``: make a key pair (run once, on your own computer).
- ``create``: write a backup of ``data/`` to a zip (the API does the same).
- ``verify``: open every file in a backup and check it, writing nothing.
- ``restore``: put one database (or all) back, moving the current files to
  ``data/restore-aside/<time>/`` first. The files it replaces are kept;
  students deleted since the backup are deleted again from what it restores.

``cryptography`` comes with the ``api`` extra (``pip install -e ".[api]"``).
"""

from __future__ import annotations

import argparse
import getpass
import gzip
import hashlib
import io
import json
import logging
import os
import re
import shutil
import sqlite3
import struct
import sys
import tempfile
import time
import uuid
import zipfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from . import student_deletion
from .directory import Directory

LOGGER = logging.getLogger(__name__)

MAGIC = b"TINSELBAK1"
FORMAT = 1
MANIFEST = "manifest.json"
DIRECTORY_NAME = "directory"
EXTENSION = ".tbak"
MIN_KEY_BITS = 3072
NONCE_BYTES = 12
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
# Any one database, decompressed. Far above today's sizes (a few MB); a cap
# so a damaged or hostile file cannot exhaust memory while being opened.
MAX_DATABASE_BYTES = 1024 * 1024 * 1024


class BackupError(Exception):
    """A backup could not be made, opened or restored."""


def _crypto():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as error:  # pragma: no cover - depends on the install
        raise BackupError(
            'Backups need the "cryptography" package: pip install -e ".[api]"'
        ) from error

    return hashes, serialization, padding, rsa, AESGCM


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# --------------------------------------------------------------------------
# Keys


def generate_key_pair(passphrase: bytes | None) -> tuple[bytes, bytes]:
    """Return (private PEM, public PEM) for a new RSA-4096 key pair."""

    _, serialization, _, rsa, _ = _crypto()
    key = rsa.generate_private_key(public_exponent=65537, key_size=4096)

    if passphrase:
        protection = serialization.BestAvailableEncryption(passphrase)
    else:
        protection = serialization.NoEncryption()

    private_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        protection,
    )
    public_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return private_pem, public_pem


def load_public_key(pem: str | bytes):
    _, serialization, _, rsa, _ = _crypto()

    if isinstance(pem, str):
        pem = pem.strip().encode()

    try:
        key = serialization.load_pem_public_key(pem)
    except ValueError as error:
        raise BackupError("The backup public key is not a valid PEM key") from error

    if not isinstance(key, rsa.RSAPublicKey) or key.key_size < MIN_KEY_BITS:
        raise BackupError(
            f"The backup public key must be RSA with at least {MIN_KEY_BITS} bits"
        )

    return key


def load_private_key(pem: bytes, passphrase: bytes | None):
    _, serialization, _, rsa, _ = _crypto()

    try:
        key = serialization.load_pem_private_key(pem, password=passphrase or None)
    except (TypeError, ValueError) as error:
        raise BackupError(
            "Could not open the private key (wrong passphrase, or not a key)"
        ) from error

    if not isinstance(key, rsa.RSAPrivateKey):
        raise BackupError("The backup private key must be an RSA key")

    return key


def fingerprint(public_key) -> str:
    """SHA-256 of the public key's DER form, as hex (first 16 bytes)."""

    _, serialization, _, _, _ = _crypto()
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    return hashlib.sha256(der).hexdigest()[:32]


def _oaep():
    hashes, _, padding, _, _ = _crypto()

    return padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None,
    )


# --------------------------------------------------------------------------
# Snapshots and single files


def snapshot(path: Path) -> bytes:
    """A consistent copy of a live SQLite database, via SQLite's backup API.

    Safe while the API is writing: SQLite copies a single committed state.
    The copy is integrity-checked before it is returned.
    """

    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "snapshot.db"

        # Read-only so a missing file raises instead of being created.
        source_uri = f"{path.resolve().as_uri()}?mode=ro"

        try:
            with (
                closing(sqlite3.connect(source_uri, uri=True)) as source,
                closing(sqlite3.connect(target)) as copy,
            ):
                source.backup(copy)
                result = copy.execute("PRAGMA integrity_check").fetchone()
        except sqlite3.Error as error:
            raise BackupError(f"Could not snapshot {path.name}: {error}") from error

        if not result or result[0] != "ok":
            raise BackupError(f"{path.name} failed SQLite's integrity check")

        return target.read_bytes()


def encrypt_database(
    data: bytes, *, name: str, kind: str, created_at: str, public_key
) -> bytes:
    """Encrypt one database snapshot into the ``.tbak`` layout."""

    _, _, _, _, AESGCM = _crypto()
    header = json.dumps(
        {
            "format": FORMAT,
            "name": name,
            "kind": kind,
            "created_at": created_at,
            "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data),
            "key": fingerprint(public_key),
        },
        sort_keys=True,
    ).encode()

    data_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(data_key).encrypt(
        nonce, gzip.compress(data, compresslevel=6, mtime=0), MAGIC + header
    )
    wrapped = public_key.encrypt(data_key, _oaep())

    return b"".join(
        [
            MAGIC,
            struct.pack(">I", len(header)),
            header,
            struct.pack(">I", len(wrapped)),
            wrapped,
            nonce,
            ciphertext,
        ]
    )


def read_header(blob: bytes) -> dict:
    """The authenticated-but-not-secret header (checked fully on decrypt)."""

    header, _, _ = _split(blob)

    return json.loads(header)


def _split(blob: bytes) -> tuple[bytes, bytes, bytes]:
    try:
        if not blob.startswith(MAGIC):
            raise BackupError("Not a Tinsel backup file")

        offset = len(MAGIC)
        (header_length,) = struct.unpack_from(">I", blob, offset)
        offset += 4
        header = blob[offset : offset + header_length]
        offset += header_length
        (wrapped_length,) = struct.unpack_from(">I", blob, offset)
        offset += 4
        wrapped = blob[offset : offset + wrapped_length]
        offset += wrapped_length
        rest = blob[offset:]
    except struct.error as error:
        raise BackupError("The backup file is cut short") from error

    if (
        len(header) != header_length
        or len(wrapped) != wrapped_length
        or len(rest) <= NONCE_BYTES
    ):
        raise BackupError("The backup file is cut short")

    return header, wrapped, rest


def decrypt_database(blob: bytes, private_key) -> tuple[dict, bytes]:
    """Return (header, database bytes), checking every layer."""

    _, _, _, _, AESGCM = _crypto()
    from cryptography.exceptions import InvalidTag

    header_bytes, wrapped, rest = _split(blob)
    header = json.loads(header_bytes)

    if header.get("format") != FORMAT:
        raise BackupError(f"Unknown backup format {header.get('format')!r}")

    if header.get("key") != fingerprint(private_key.public_key()):
        raise BackupError(
            f"{header.get('name')} was encrypted for a different key "
            f"({header.get('key')})"
        )

    try:
        data_key = private_key.decrypt(wrapped, _oaep())
        compressed = AESGCM(data_key).decrypt(
            rest[:NONCE_BYTES], rest[NONCE_BYTES:], MAGIC + header_bytes
        )
    except (ValueError, InvalidTag) as error:
        raise BackupError(
            f"{header.get('name')} could not be decrypted: it is damaged or was changed"
        ) from error

    data = _gunzip(compressed)

    if hashlib.sha256(data).hexdigest() != header.get("sha256"):
        raise BackupError(f"{header.get('name')} does not match its checksum")

    return header, data


def _gunzip(compressed: bytes) -> bytes:
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            data = stream.read(MAX_DATABASE_BYTES + 1)
    except (OSError, EOFError) as error:
        raise BackupError("A database in the backup could not be unpacked") from error

    if len(data) > MAX_DATABASE_BYTES:
        raise BackupError("A database in the backup is larger than allowed")

    return data


# --------------------------------------------------------------------------
# Whole backups


@dataclass(frozen=True)
class Source:
    name: str  # "directory" or an institution ID
    kind: str  # "directory" or "institution"
    path: Path


def find_sources(
    directory_path: Path = Path("data/directory.db"),
    institutions_directory: Path = Path("data/institutions"),
) -> list[Source]:
    """Every database on disk: the directory, then each institution."""

    sources: list[Source] = []

    if directory_path.is_file():
        sources.append(Source(DIRECTORY_NAME, "directory", directory_path))

    if institutions_directory.is_dir():
        for path in sorted(institutions_directory.glob("*.db")):
            name = path.stem

            # Same rule as Database; "directory" would clash with the
            # directory's own file inside the backup.
            if _NAME.fullmatch(name) and name != DIRECTORY_NAME:
                sources.append(Source(name, "institution", path))

    return sources


def create_backup(sources: list[Source], public_key) -> tuple[bytes, dict]:
    """Return (zip bytes, manifest) for a backup of ``sources``."""

    if not sources:
        raise BackupError("There are no databases to back up")

    created_at = _now()
    entries = []
    failed = []
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for source in sources:
            # One damaged database must not cost every other school its
            # backup: it is listed under "failed" and the rest carry on.
            try:
                data = snapshot(source.path)
            except BackupError:
                failed.append(source.name)
                continue

            blob = encrypt_database(
                data,
                name=source.name,
                kind=source.kind,
                created_at=created_at,
                public_key=public_key,
            )
            member = source.name + EXTENSION
            archive.writestr(member, blob)
            entries.append(
                {
                    "file": member,
                    "name": source.name,
                    "kind": source.kind,
                    "size": len(blob),
                    "sha256": hashlib.sha256(blob).hexdigest(),
                }
            )

        if not entries:
            raise BackupError("No database could be read")

        manifest = {
            "format": FORMAT,
            "created_at": created_at,
            "key": fingerprint(public_key),
            "files": entries,
            "failed": failed,
        }
        archive.writestr(MANIFEST, json.dumps(manifest, indent=2, sort_keys=True))

    return buffer.getvalue(), manifest


def read_backup(data: bytes) -> tuple[dict, dict[str, bytes]]:
    """Return (manifest, {name: encrypted file}) after checking the outer zip."""

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = json.loads(archive.read(MANIFEST))

            if manifest.get("format") != FORMAT:
                raise BackupError(f"Unknown backup format {manifest.get('format')!r}")

            files: dict[str, bytes] = {}

            for entry in manifest["files"]:
                name = entry["name"]

                if not _NAME.fullmatch(name) or entry["file"] != name + EXTENSION:
                    raise BackupError(f"Unexpected file in the backup: {name!r}")

                blob = archive.read(entry["file"])

                if hashlib.sha256(blob).hexdigest() != entry["sha256"]:
                    raise BackupError(f"{name} is damaged (checksum differs)")

                files[name] = blob
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as error:
        raise BackupError(f"Not a readable Tinsel backup: {error}") from error

    return manifest, files


def check_database(data: bytes) -> None:
    """Raise unless ``data`` is a healthy SQLite database."""

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "check.db"
        path.write_bytes(data)

        try:
            with closing(sqlite3.connect(path)) as connection:
                result = connection.execute("PRAGMA integrity_check").fetchone()
        except sqlite3.Error as error:
            raise BackupError(f"Not a SQLite database: {error}") from error

    if not result or result[0] != "ok":
        raise BackupError("The restored database failed SQLite's integrity check")


def verify_backup(data: bytes, private_key) -> list[dict]:
    """Open and check every database in a backup. Writes nothing."""

    _, files = read_backup(data)
    results = []

    for name, blob in files.items():
        header, database = decrypt_database(blob, private_key)

        if header.get("name") != name:
            raise BackupError(f"{name}'s file says it is {header.get('name')!r}")

        check_database(database)
        results.append(header)

    return results


def restore_backup(
    data: bytes,
    private_key,
    *,
    only: list[str] | None = None,
    directory_path: Path = Path("data/directory.db"),
    institutions_directory: Path = Path("data/institutions"),
    aside_root: Path = Path("data/restore-aside"),
) -> tuple[list[str], Path | None]:
    """Restore databases from a backup. Returns (restored names, aside folder).

    Every chosen database is decrypted and checked before anything on disk is
    touched. Current files (and any ``-wal``/``-shm``/``-journal`` beside
    them) are moved into a new timestamped folder under ``aside_root``;
    nothing is deleted from them. Students whose data had been deleted are
    deleted again from the restored files (``student_deletion``). Reload the
    API afterwards.
    """

    _, files = read_backup(data)
    names = list(files) if not only else list(dict.fromkeys(only))
    missing = [name for name in names if name not in files]

    if missing:
        raise BackupError(f"Not in this backup: {', '.join(missing)}")

    ready: list[tuple[str, bytes, Path]] = []

    for name in names:
        header, database = decrypt_database(files[name], private_key)

        expected_kind = "directory" if name == DIRECTORY_NAME else "institution"

        if header.get("name") != name or header.get("kind") != expected_kind:
            raise BackupError(f"{name}'s file does not match its name")

        check_database(database)

        if name == DIRECTORY_NAME:
            target = directory_path
        else:
            target = institutions_directory / f"{name}.db"

        ready.append((name, database, target))

    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    aside = aside_root / f"{stamp}-{uuid.uuid4().hex[:6]}"

    # Write every restored file beside its target first, so a full disk or a
    # crash leaves the live files untouched.
    staged = []

    for _, database, target in ready:
        target.parent.mkdir(parents=True, exist_ok=True)
        incoming = target.with_name(target.name + ".restoring")
        incoming.write_bytes(database)
        staged.append((incoming, target))

    # Students deleted since the backup was taken are in it. Read the list of
    # deletions before the current directory is moved away.
    # A damaged directory (a good reason to restore) must not stop the restore;
    # the list inside the backup is then the best there is.
    try:
        deletions = student_deletion.read_deletions(directory_path)
    except sqlite3.DatabaseError:
        LOGGER.warning(
            "Could not read the list of deleted students in %s. Anyone deleted "
            "after this backup was taken must be deleted again.",
            directory_path,
        )
        deletions = []

    moved_any = False

    for incoming, target in staged:
        for extra in ("", "-wal", "-shm", "-journal"):
            current = target.with_name(target.name + extra)

            if current.exists():
                aside.mkdir(parents=True, exist_ok=True)
                shutil.move(current, aside / current.name)
                moved_any = True

        os.replace(incoming, target)

    if directory_path.is_file():
        try:
            student_deletion.add_deletions(directory_path, deletions)
            student_deletion.reapply_deletions(
                Directory(directory_path, institutions_directory)
            )
        except (student_deletion.ReapplyError, sqlite3.Error) as error:
            raise BackupError(
                "Restored, but not every database could be checked for deleted "
                f"students ({error}). Before reloading the API, fix or restore "
                "it, then run: python -m tinsel_edu.student_deletion reapply"
            ) from error

    return [name for name, _, _ in ready], aside if moved_any else None


# --------------------------------------------------------------------------
# Command line


def _passphrase(prompt: str, *, confirm: bool = False) -> bytes | None:
    value = os.environ.get("TINSEL_BACKUP_PASSPHRASE")

    if value is None:
        value = getpass.getpass(prompt)

        if confirm and value and getpass.getpass("Type it again: ") != value:
            raise BackupError("The passphrases do not match")

    return value.encode() if value else None


def _keygen(args: argparse.Namespace) -> int:
    private_path = Path(args.private)
    public_path = Path(args.public)

    for path in (private_path, public_path):
        if path.exists():
            raise BackupError(f"{path} already exists; not overwriting it")

    passphrase = _passphrase(
        "Passphrase for the private key (strongly advised; blank for none): ",
        confirm=True,
    )
    private_pem, public_pem = generate_key_pair(passphrase)
    private_path.write_bytes(private_pem)

    try:
        os.chmod(private_path, 0o600)
    except OSError:  # pragma: no cover - Windows
        pass

    public_path.write_bytes(public_pem)
    key = load_public_key(public_pem)

    print(f"Private key: {private_path}  (keep it OFF the server, in two places)")
    print(f"Public key:  {public_path}  (goes on the server)")
    print(f"Fingerprint: {fingerprint(key)}")

    return 0


def _open_private(path: str):
    pem = Path(path).read_bytes()

    try:
        return load_private_key(pem, None)
    except BackupError:
        return load_private_key(pem, _passphrase("Private key passphrase: "))


def _create(args: argparse.Namespace) -> int:
    key = load_public_key(Path(args.public_key).read_bytes())
    sources = find_sources(Path(args.directory), Path(args.institutions))
    out = Path(args.out)

    if out.exists():
        raise BackupError(f"{out} already exists; not overwriting it")

    data, manifest = create_backup(sources, key)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"Wrote {out}: {len(manifest['files'])} databases, {len(data)} bytes")

    if manifest["failed"]:
        print(f"Could not read: {', '.join(manifest['failed'])}", file=sys.stderr)
        return 1

    return 0


def _verify(args: argparse.Namespace) -> int:
    key = _open_private(args.key)
    headers = verify_backup(Path(args.backup).read_bytes(), key)

    for header in headers:
        print(
            f"OK  {header['name']:<32} {header['kind']:<12} "
            f"{header['size']:>12} bytes  taken {header['created_at']}"
        )

    print(f"All {len(headers)} databases opened and passed SQLite's checks.")

    return 0


def _restore(args: argparse.Namespace) -> int:
    key = _open_private(args.key)
    data = Path(args.backup).read_bytes()
    only = args.only or None

    if not only and not args.all:
        raise BackupError(
            "Say what to restore: --only <name> (repeatable; 'directory' for "
            "the directory) or --all"
        )

    restored, aside = restore_backup(
        data,
        key,
        only=only,
        directory_path=Path(args.directory),
        institutions_directory=Path(args.institutions),
        aside_root=Path(args.aside),
    )

    print(f"Restored: {', '.join(restored)}")

    if aside:
        print(f"The files they replaced are in {aside}")

    print("Now reload the API (PythonAnywhere: Web tab > Reload).")

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tinsel_edu.backup")
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser("keygen", help="make a backup key pair (once)")
    keygen.add_argument("--private", default="tinsel-backup-private.pem")
    keygen.add_argument("--public", default="tinsel-backup-public.pem")

    for name, help_text in (
        ("create", "write an encrypted backup of data/ to a zip"),
        ("verify", "open and check every database in a backup"),
        ("restore", "restore databases from a backup"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--directory", default="data/directory.db")
        command.add_argument("--institutions", default="data/institutions")

        if name == "create":
            command.add_argument("--public-key", required=True)
            command.add_argument("--out", required=True)
        else:
            command.add_argument("backup")
            command.add_argument("--key", required=True, help="private key file")

        if name == "restore":
            command.add_argument("--only", action="append", default=[])
            command.add_argument("--all", action="store_true")
            command.add_argument("--aside", default="data/restore-aside")

    args = parser.parse_args(argv)
    handlers = {
        "keygen": _keygen,
        "create": _create,
        "verify": _verify,
        "restore": _restore,
    }

    try:
        return handlers[args.command](args)
    except BackupError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
