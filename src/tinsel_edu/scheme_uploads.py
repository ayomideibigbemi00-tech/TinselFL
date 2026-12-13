"""Store a school's uploaded schemes of work in the school's own database.

An upload starts as a draft: the school admin corrects the split, then
confirms it. A confirmed upload is not changed again; a new upload replaces
it later. Only the extracted text is kept, not the file.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass

from .database import Database
from .scheme_import.edits import split_from_dict, split_to_dict
from .scheme_import.split import SchemeSplit

DRAFT = "draft"
CONFIRMED = "confirmed"


class SchemeUploadError(ValueError):
    """An upload is not in a state that allows the change."""


@dataclass
class SchemeUpload:
    upload_id: str
    filename: str
    file_kind: str
    uploaded_by: str
    uploaded_at: int
    status: str
    training_allowed: bool
    lines: list[str]
    split: SchemeSplit
    confirmed_by: str = ""
    confirmed_at: int = 0


class SchemeUploadRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def add(
        self,
        *,
        filename: str,
        file_kind: str,
        uploaded_by: str,
        training_allowed: bool,
        lines: list[str] | tuple[str, ...],
        split: SchemeSplit,
    ) -> SchemeUpload:
        upload = SchemeUpload(
            upload_id=f"upload_{uuid.uuid4().hex}",
            filename=filename,
            file_kind=file_kind,
            uploaded_by=uploaded_by,
            uploaded_at=int(time.time()),
            status=DRAFT,
            training_allowed=training_allowed,
            lines=list(lines),
            split=split,
        )

        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO scheme_uploads (
                    upload_id, filename, file_kind, uploaded_by, uploaded_at,
                    status, training_allowed, text_lines, split
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    upload.upload_id,
                    upload.filename,
                    upload.file_kind,
                    upload.uploaded_by,
                    upload.uploaded_at,
                    upload.status,
                    int(upload.training_allowed),
                    json.dumps(upload.lines),
                    json.dumps(split_to_dict(split)),
                ),
            )

        connection.close()
        return upload

    def get(self, upload_id: str) -> SchemeUpload:
        connection = self.database.connect()

        try:
            row = connection.execute(
                "SELECT * FROM scheme_uploads WHERE upload_id = ?", (upload_id,)
            ).fetchone()
        finally:
            connection.close()

        if row is None:
            raise KeyError(upload_id)

        return _from_row(row)

    def list(self) -> list[SchemeUpload]:
        connection = self.database.connect()

        try:
            rows = connection.execute(
                "SELECT * FROM scheme_uploads ORDER BY uploaded_at DESC, upload_id"
            ).fetchall()
        finally:
            connection.close()

        return [_from_row(row) for row in rows]

    def save_split(self, upload_id: str, split: SchemeSplit) -> SchemeUpload:
        """Store a corrected split. Only drafts can change."""

        upload = self.get(upload_id)

        if upload.status != DRAFT:
            raise SchemeUploadError("This upload is already confirmed.")

        with self.database.connect() as connection:
            changed = connection.execute(
                "UPDATE scheme_uploads SET split = ? WHERE upload_id = ? "
                "AND status = ?",
                (json.dumps(split_to_dict(split)), upload_id, DRAFT),
            ).rowcount

        connection.close()

        if changed != 1:
            raise SchemeUploadError("This upload is already confirmed.")

        upload.split = split
        return upload

    def confirm(self, upload_id: str, confirmed_by: str) -> SchemeUpload:
        upload = self.get(upload_id)

        if upload.status != DRAFT:
            raise SchemeUploadError("This upload is already confirmed.")

        if not upload.split.can_confirm:
            raise SchemeUploadError(
                'Fix the problems marked "must fix" before confirming.'
            )

        if not upload.split.sections:
            raise SchemeUploadError("There is nothing to confirm.")

        now = int(time.time())

        with self.database.connect() as connection:
            changed = connection.execute(
                "UPDATE scheme_uploads SET status = ?, confirmed_by = ?, "
                "confirmed_at = ? WHERE upload_id = ? AND status = ?",
                (CONFIRMED, confirmed_by, now, upload_id, DRAFT),
            ).rowcount

        connection.close()

        if changed != 1:
            # Someone else confirmed it between the read and the write.
            raise SchemeUploadError("This upload is already confirmed.")

        upload.status = CONFIRMED
        upload.confirmed_by = confirmed_by
        upload.confirmed_at = now
        return upload


def _from_row(row) -> SchemeUpload:
    return SchemeUpload(
        upload_id=row["upload_id"],
        filename=row["filename"],
        file_kind=row["file_kind"],
        uploaded_by=row["uploaded_by"],
        uploaded_at=row["uploaded_at"],
        status=row["status"],
        training_allowed=bool(row["training_allowed"]),
        lines=json.loads(row["text_lines"]),
        split=split_from_dict(json.loads(row["split"])),
        confirmed_by=row["confirmed_by"],
        confirmed_at=row["confirmed_at"],
    )
