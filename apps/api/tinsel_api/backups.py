"""Hand out an encrypted backup of every database (see tinsel_edu.backup).

The nightly backup job (``.github/workflows/backup.yml``) calls this with its
own long secret token, ``TINSEL_BACKUP_TOKEN``, kept apart from the content
worker's token so that the worker can never fetch learner data. The server
encrypts with the public key in ``TINSEL_BACKUP_PUBLIC_KEY`` before anything
leaves it, so the caller only ever receives ciphertext.
"""

from __future__ import annotations

import hmac
import logging
import os
import time
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import Response

from tinsel_api.dependencies import get_directory
from tinsel_edu.backup import BackupError, create_backup, find_sources, load_public_key

MIN_TOKEN_LENGTH = 32

LOGGER = logging.getLogger(__name__)

router = APIRouter(tags=["backups"])


def require_backup_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = os.environ.get("TINSEL_BACKUP_TOKEN", "").strip()

    if len(expected) < MIN_TOKEN_LENGTH:
        raise HTTPException(status_code=503, detail="Backups are not set up")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not hmac.compare_digest(
        token.strip().encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail="Not the backup job")


BackupCaller = Annotated[None, Depends(require_backup_token)]


@router.post("/api/v1/backups", response_class=Response)
def make_backup(_: BackupCaller) -> Response:
    """Snapshot, encrypt and return every database as one zip."""

    pem = os.environ.get("TINSEL_BACKUP_PUBLIC_KEY", "").strip()

    if not pem:
        raise HTTPException(status_code=503, detail="Backups are not set up")

    directory = get_directory()

    try:
        key = load_public_key(pem)
        data, manifest = create_backup(
            find_sources(directory.path, directory.institutions_directory), key
        )
    except BackupError as error:
        LOGGER.error("Backup failed: %s", error)
        raise HTTPException(status_code=500, detail="The backup failed") from error

    if manifest["failed"]:
        LOGGER.error("Backup could not read: %s", ", ".join(manifest["failed"]))

    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())

    return Response(
        content=data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="tinsel-backup-{stamp}.zip"',
            "Cache-Control": "no-store",
            "X-Tinsel-Backup-Files": str(len(manifest["files"])),
            "X-Tinsel-Backup-Failed": str(len(manifest["failed"])),
        },
    )
