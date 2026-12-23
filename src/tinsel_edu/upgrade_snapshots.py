"""Copy a database aside before an upgrade changes its tables.

Tinsel upgrades older databases in place when it starts (new columns, and
the one-off memberships rebuild). Those steps run in transactions, so a
failure rolls back, but a mistake that *succeeds* would still change real
learner data. So, before the first change to an existing database, a full
copy is written next to it:

    <database folder>/.upgrade-snapshots/<name>-<UTC time>.db

The copy uses SQLite's backup API, which gives a consistent copy even while
the API is serving requests. Only the newest few copies per database are
kept. Nothing is copied when the database is new or already up to date, so
an ordinary start costs nothing.

To undo an upgrade: stop the API, move the current ``<name>.db`` (and any
``<name>.db-wal`` / ``<name>.db-shm``) aside, copy the snapshot back as
``<name>.db``, and start the API on the matching older code.

These copies are plain SQLite files on the same disk. They are a safety net
for upgrades, not a backup: encrypted off-site backups are
``tinsel_edu.backup``.
"""

from __future__ import annotations

import logging
import sqlite3
import time
from contextlib import closing
from pathlib import Path

LOGGER = logging.getLogger(__name__)

SNAPSHOT_DIRECTORY = ".upgrade-snapshots"
KEEP_PER_DATABASE = 2


def snapshot_before_upgrade(
    database_path: str | Path, *, keep: int = KEEP_PER_DATABASE
) -> Path | None:
    """Copy ``database_path`` aside before it is upgraded.

    Returns the copy's path, or ``None`` when there was nothing to copy (no
    file yet, or an empty one). Older copies of the same database beyond
    ``keep`` are removed; copies of other databases are never touched.
    """

    if keep < 1:
        raise ValueError("keep must be at least 1")

    source_path = Path(database_path)

    if not source_path.is_file() or source_path.stat().st_size == 0:
        return None

    folder = source_path.parent / SNAPSHOT_DIRECTORY
    folder.mkdir(parents=True, exist_ok=True)

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = folder / f"{source_path.stem}-{stamp}.db"
    counter = 1

    while target.exists():
        counter += 1
        target = folder / f"{source_path.stem}-{stamp}-{counter}.db"

    partial = target.with_name(target.name + ".partial")

    try:
        with (
            closing(sqlite3.connect(source_path)) as source,
            closing(sqlite3.connect(partial)) as copy,
        ):
            source.backup(copy)
        partial.replace(target)
    except BaseException:
        partial.unlink(missing_ok=True)
        raise

    LOGGER.warning("Copied %s to %s before upgrading it.", source_path, target)
    _prune(source_path, keep)
    return target


def snapshots_of(database_path: str | Path) -> list[Path]:
    """The copies kept of one database, oldest first."""

    path = Path(database_path)
    folder = path.parent / SNAPSHOT_DIRECTORY

    return sorted(
        (
            copy
            for copy in folder.glob(f"{path.stem}-*.db")
            if _is_copy_of(copy.name, path.stem)
        ),
        key=lambda copy: (copy.stat().st_mtime_ns, copy.name),
    )


def _prune(database_path: Path, keep: int) -> None:
    for old in snapshots_of(database_path)[:-keep]:
        old.unlink(missing_ok=True)


def _is_copy_of(name: str, stem: str) -> bool:
    """True if ``name`` is ``<stem>-<UTC stamp>[-n].db`` for exactly ``stem``.

    Keeps ``demo`` from matching ``demo_school``'s copies, and the other way.
    """

    rest = name[len(stem) + 1 : -len(".db")]
    stamp = rest.split("-", 1)[0]
    return (
        len(stamp) == 16
        and stamp[8] == "T"
        and stamp.endswith("Z")
        and stamp[:8].isdigit()
        and stamp[9:15].isdigit()
    )
