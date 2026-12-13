"""Load Tinsel's own schemes of work (curricula/schemes) into an institution.

Each file goes through the same path as a school's upload: read, split,
confirm, plan. Matching Mathematics topics are copied in at once; the rest
are queued for the generation worker (Mathematics) or wait until Tinsel can
check that subject's content.

Safe to run again: a file already imported (same path in the upload's
filename) is skipped, so only new or previously failed files are added.

    python -m tinsel_edu.scheme_library import [--institution tinsel_independent]
        [--data-dir data] [--dry-run]

Subjects other than Mathematics wait until they are switched on, a few at a
time, because the free model allowance writes only a few topics a day:

    python -m tinsel_edu.scheme_library queue --subject english_language \
        --class jss1 [--institution tinsel_independent] [--dry-run]

Run it from the repository folder, as the server runs.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .database import Database
from .school_content import nerdc_curriculum, plan_upload

SCHEMES_ROOT = Path(__file__).resolve().parents[2] / "curricula" / "schemes"
IMPORTED_BY = "tinsel"


@dataclass
class FileResult:
    path: str
    status: str  # "imported", "already", "skipped", "not_confirmed"
    reused: int = 0
    queued: int = 0
    unsupported: int = 0
    problems: list[str] = field(default_factory=list)


@dataclass
class ImportSummary:
    files: list[FileResult] = field(default_factory=list)

    def count(self, status: str) -> int:
        return sum(1 for item in self.files if item.status == status)

    def total(self, name: str) -> int:
        return sum(getattr(item, name) for item in self.files)


def scheme_files(root: Path = SCHEMES_ROOT) -> list[Path]:
    """Every scheme file, class by class (README and SOURCES files left out)."""

    return sorted(
        path
        for path in root.glob("*/*.txt")
        if path.is_file() and path.parent.name[:1].isalpha()
    )


def library_name(path: Path, root: Path = SCHEMES_ROOT) -> str:
    """The upload's filename: the path inside the library, e.g. jss1/mathematics.txt."""

    return path.relative_to(root).as_posix()


def import_library(
    database: Database,
    *,
    root: Path = SCHEMES_ROOT,
    reference=None,
    curriculum=None,
    dry_run: bool = False,
    skip_subjects: frozenset[str] | set[str] = frozenset(),
) -> ImportSummary:
    """Import every scheme file under ``root`` into ``database``.

    ``skip_subjects`` holds subject keys ("mathematics") whose files are left
    out, for an institution that already has that subject's content.
    """

    from .scheme_import import MUST_FIX, default_reference, read_scheme
    from .scheme_import.labels import subject_key
    from .scheme_uploads import CONFIRMED, SchemeUploadRepository

    reference = reference or default_reference()
    curriculum = curriculum or nerdc_curriculum()
    uploads = SchemeUploadRepository(database)
    existing = {item.filename: item for item in uploads.list()}
    summary = ImportSummary()

    for path in scheme_files(root):
        name = library_name(path, root)
        earlier = existing.get(name)

        if earlier is not None and earlier.status == CONFIRMED:
            # Already in. Plan it if planning never ran (it stops at once if
            # the upload already has its jobs).
            if not dry_run:
                plan_upload(database, earlier, reference, curriculum)

            summary.files.append(FileResult(name, "already"))
            continue

        extracted, split = read_scheme(path.read_bytes(), path.name, reference)
        keys = {subject_key(s.subject) for s in split.sections if s.subject}

        if keys and keys <= set(skip_subjects):
            summary.files.append(FileResult(name, "skipped"))
            continue

        problems = [i.message for i in split.issues if i.level == MUST_FIX]

        if not split.can_confirm or not split.sections:
            problems = problems or ["Nothing to confirm in this file."]
            summary.files.append(FileResult(name, "not_confirmed", problems=problems))
            continue

        if dry_run:
            summary.files.append(FileResult(name, "imported"))
            continue

        # A draft left by an earlier run that stopped half way is used again
        # rather than adding a second copy.
        upload = earlier or uploads.add(
            filename=name,
            file_kind=extracted.file_kind,
            uploaded_by=IMPORTED_BY,
            training_allowed=True,
            lines=extracted.lines,
            split=split,
        )

        if earlier is not None:
            upload = uploads.save_split(upload.upload_id, split)

        upload = uploads.confirm(upload.upload_id, IMPORTED_BY)
        plan = plan_upload(database, upload, reference, curriculum)
        result = FileResult(name, "imported")

        if plan is not None:
            result.reused = plan.reused
            result.queued = plan.queued
            result.unsupported = plan.unsupported

        summary.files.append(result)

    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tinsel_edu.scheme_library")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("import", help="Import the schemes of work.")
    run.add_argument("--institution", default="tinsel_independent")
    run.add_argument(
        "--data-dir",
        default="data",
        help="Folder holding directory.db and institutions/ (default: data, "
        "as the server uses when run from the repository folder).",
    )
    run.add_argument("--root", default=str(SCHEMES_ROOT))
    run.add_argument(
        "--skip-subject",
        action="append",
        default=[],
        metavar="KEY",
        help="Leave out this subject (e.g. mathematics); repeat for more.",
    )
    run.add_argument(
        "--dry-run", action="store_true", help="Read and check only; change nothing."
    )
    queue = commands.add_parser(
        "queue", help="Switch on waiting topics of other subjects for writing."
    )
    queue.add_argument("--institution", default="tinsel_independent")
    queue.add_argument("--data-dir", default="data")
    queue.add_argument(
        "--subject",
        action="append",
        required=True,
        metavar="KEY",
        help="Subject key, e.g. english_language; repeat for more.",
    )
    queue.add_argument(
        "--class",
        dest="classes",
        action="append",
        default=[],
        metavar="LEVEL",
        help="Only this class (jss1 ... ss3); repeat for more. Default: all.",
    )
    queue.add_argument(
        "--dry-run", action="store_true", help="Count only; change nothing."
    )
    args = parser.parse_args(argv)

    from .directory import Directory

    data_dir = Path(args.data_dir)
    directory = Directory(data_dir / "directory.db", data_dir / "institutions")
    directory.initialize()

    try:
        directory.get_institution(args.institution)
    except KeyError:
        print(f"No institution called {args.institution!r}.", file=sys.stderr)
        return 2

    database = directory.institution_database(args.institution)
    database.initialize()

    if args.command == "queue":
        return _queue(database, args)

    summary = import_library(
        database,
        root=Path(args.root),
        dry_run=args.dry_run,
        skip_subjects=set(args.skip_subject),
    )

    for item in summary.files:
        if item.status == "not_confirmed":
            print(f"NOT IMPORTED {item.path}: {'; '.join(item.problems)}")

    print(
        f"{'Checked' if args.dry_run else 'Imported'} {summary.count('imported')}, "
        f"already in {summary.count('already')}, "
        f"skipped {summary.count('skipped')}, "
        f"not imported {summary.count('not_confirmed')}. "
        f"Topics reused {summary.total('reused')}, "
        f"queued for writing {summary.total('queued')}, "
        f"waiting for later {summary.total('unsupported')}."
    )
    return 1 if summary.count("not_confirmed") else 0


def _queue(database: Database, args) -> int:
    from .content_jobs import ContentJobRepository
    from .school_content import MATHEMATICS

    subjects = set(args.subject)

    if MATHEMATICS in subjects:
        print("Mathematics is queued automatically.", file=sys.stderr)
        return 2

    repository = ContentJobRepository(database)
    jobs = repository.queue_waiting(
        subjects, set(args.classes) or None, dry_run=args.dry_run
    )

    if not jobs:
        from .content_jobs import UNSUPPORTED

        waiting = sorted(
            {
                job.brief.get("subject_key", "")
                for job in repository.all()
                if job.status == UNSUPPORTED
            }
            - {""}
        )
        print("Nothing to queue. Subjects waiting: " + (", ".join(waiting) or "none"))
        return 0

    counts: dict[tuple[str, str], int] = {}

    for job in jobs:
        key = (job.class_level, job.brief.get("subject_key", ""))
        counts[key] = counts.get(key, 0) + 1

    for (class_level, subject), count in sorted(counts.items()):
        print(f"{class_level} {subject}: {count} topics")

    print(
        f"{'Would queue' if args.dry_run else 'Queued'} {len(jobs)} topics for writing."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
