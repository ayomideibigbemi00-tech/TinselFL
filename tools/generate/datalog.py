"""The training-data log: everything the generator sees and produces.

Tinsel plans to train its own model later. That needs data collected from the
start, so every draft is written here before anything else happens to it:
the prompt, the source curriculum text, the raw model reply, and Tinsel's
verdict on every item (kept or rejected, why, and a pass or fail per check).

The log is append-only JSON Lines under ``data/generation/`` (not committed:
``data/`` is local application data). ``export`` packs it into a versioned
zip with a manifest of hashes, to copy somewhere safe as a backup and to use
as a training dataset later. No learner data is ever written here.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
import zipfile
from dataclasses import asdict
from pathlib import Path

from .runners import Completion

DEFAULT_ROOT = Path("data") / "generation"
FILES = ("runs.jsonl", "drafts.jsonl", "verdicts.jsonl")
LOG_FORMAT = 1


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class GenerationLog:
    def __init__(self, root: Path = DEFAULT_ROOT) -> None:
        self.root = root

    def _append(self, name: str, record: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, sort_keys=True)

        with (self.root / name).open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())

    def start_run(
        self,
        *,
        command: str,
        bundle: str,
        runner: str,
        model: str,
        prompt_version: str,
        source: dict,
    ) -> str:
        """``source`` records where the curriculum text came from and whether
        it may be used for training (owner, licence, consent)."""

        run_id = f"run_{uuid.uuid4().hex[:12]}"
        self._append(
            "runs.jsonl",
            {
                "log_format": LOG_FORMAT,
                "run_id": run_id,
                "at": _now(),
                "command": command,
                "bundle": bundle,
                "runner": runner,
                "model": model,
                "prompt_version": prompt_version,
                "source": source,
            },
        )
        return run_id

    def record_draft(
        self,
        run_id: str,
        *,
        concept_id: str,
        round_number: int,
        system: str,
        prompt: str,
        completion: Completion,
    ) -> str:
        draft_id = f"draft_{uuid.uuid4().hex[:12]}"
        self._append(
            "drafts.jsonl",
            {
                "draft_id": draft_id,
                "run_id": run_id,
                "at": _now(),
                "concept_id": concept_id,
                "round": round_number,
                "system": system,
                "prompt": prompt,
                "reply": completion.text,
                "runner": completion.runner,
                "model": completion.model,
                "usage": asdict(completion.usage),
                "seconds": round(completion.seconds, 2),
            },
        )
        return draft_id

    def add_records(self, records: list[dict]) -> None:
        """Copy in records another log produced, as ``read_log`` returns
        them (``{"file": ..., "record": ...}``)."""

        for entry in records:
            if entry["file"] in FILES:
                self._append(entry["file"], entry["record"])

    def record_verdicts(
        self,
        draft_id: str,
        *,
        concept_id: str,
        verdicts: list[dict],
        parse_error: str | None = None,
    ) -> None:
        self._append(
            "verdicts.jsonl",
            {
                "draft_id": draft_id,
                "at": _now(),
                "concept_id": concept_id,
                "parse_error": parse_error,
                "items": verdicts,
            },
        )

    def export(self, destination: Path) -> dict:
        """Zip the log with a manifest of line counts and SHA-256 hashes.
        Returns the manifest."""

        manifest: dict = {"log_format": LOG_FORMAT, "exported_at": _now(), "files": {}}
        destination.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in FILES:
                path = self.root / name

                if not path.exists():
                    continue

                data = path.read_bytes()
                manifest["files"][name] = {
                    "lines": data.count(b"\n"),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
                archive.writestr(name, data)

            archive.writestr("manifest.json", json.dumps(manifest, indent=2))

        return manifest
