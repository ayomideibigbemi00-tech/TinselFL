"""Record unexpected API errors so Tinsel admins can see them.

When a request fails with an error nobody planned for (a bug, a broken
database), the learner gets a short message with a reference code, the full
traceback goes to the server log under that code, and a one-line summary is
kept in ``data/api-errors.db`` for the Tinsel admin page.

The summary holds only the time, the reference, the HTTP method, the route
*template* (``/api/v1/learners/{learner_id}/mastery-map``, never the IDs in
the real URL), the error's type and where in Tinsel's code it was raised. It
never holds the error message or the request, which can contain learner
data. The newest ``KEEP`` summaries are kept.

The file sits next to ``directory.db``, outside ``institutions/``, so it is
never mistaken for a school and is not part of the encrypted backups.
"""

from __future__ import annotations

import logging
import secrets
import sqlite3
import sysconfig
import time
import traceback
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

LOGGER = logging.getLogger("tinsel_api.errors")

KEEP = 500
FILE_NAME = "api-errors.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS api_errors (
    error_id TEXT PRIMARY KEY,
    occurred_at INTEGER NOT NULL,
    method TEXT NOT NULL,
    route TEXT NOT NULL,
    error_type TEXT NOT NULL,
    location TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_api_errors_time ON api_errors(occurred_at);
"""


@dataclass(frozen=True)
class ApiError:
    error_id: str
    occurred_at: int
    method: str
    route: str
    error_type: str
    location: str


class ErrorLog:
    """The summaries of unexpected API errors, newest first."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=5)
        connection.executescript(_SCHEMA)
        return connection

    def record(
        self, error: BaseException, *, method: str, route: str, keep: int = KEEP
    ) -> str:
        """Log ``error`` in full and keep a summary. Returns its reference.

        Never raises: if the summary cannot be stored (say the disk is full),
        the full error is still in the server log under the same reference.
        """

        error_id = secrets.token_hex(4).upper()
        LOGGER.error(
            "Unexpected error %s on %s %s",
            error_id,
            method,
            route,
            exc_info=(type(error), error, error.__traceback__),
        )

        try:
            with closing(self._connect()) as connection, connection:
                connection.execute(
                    "INSERT INTO api_errors VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        error_id,
                        int(time.time()),
                        method,
                        route,
                        type(error).__name__,
                        _location(error),
                    ),
                )
                connection.execute(
                    """
                    DELETE FROM api_errors WHERE error_id NOT IN (
                        SELECT error_id FROM api_errors
                        ORDER BY occurred_at DESC, rowid DESC LIMIT ?
                    )
                    """,
                    (keep,),
                )
        except Exception:
            LOGGER.exception("Could not store the summary of error %s", error_id)

        return error_id

    def recent(self, limit: int = 50) -> list[ApiError]:
        if not self.path.exists():
            return []

        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT error_id, occurred_at, method, route, error_type, location
                FROM api_errors ORDER BY occurred_at DESC, rowid DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [ApiError(*row) for row in rows]


def _location(error: BaseException) -> str:
    """The deepest frame in Tinsel's own code, as ``module.py:line``.

    Frames in installed libraries and the standard library are skipped. Only
    a file name and line number: no paths, values or messages.
    """

    library_roots = {
        str(Path(path).resolve())
        for path in (sysconfig.get_path("stdlib"), sysconfig.get_path("purelib"))
    }
    frames = traceback.extract_tb(error.__traceback__)
    ours = [
        frame
        for frame in frames
        if "site-packages" not in frame.filename
        and not any(frame.filename.startswith(root) for root in library_roots)
    ]
    frame = (ours or frames or [None])[-1]

    if frame is None:
        return ""

    return f"{Path(frame.filename).name}:{frame.lineno}"
