"""Tinsel's content generator. Runs on a PC or in a cloud session, never in
the API: learners never wait on a model.

    # Draft one topic of an existing bundle into build/generated/ for review
    python -m tools.generate topic --bundle curricula/nerdc/jss1-mathematics \\
        --topic jss1_fractions --source tools/generate/sources/nerdc-jss1-mathematics.md

    # Propose topics, concepts and prerequisites from a scheme of work
    python -m tools.generate outline --subject jss1_mathematics \\
        --source tools/generate/sources/nerdc-jss1-mathematics.md

    # Have a second model review a generated topic (reword or drop only;
    # drops are topped up by the drafting model and reviewed in turn)
    python -m tools.generate review --bundle curricula/nerdc/jss1-mathematics \\
        --generated build/generated/jss1-mathematics/topics/03-fractions.toml \\
        --source tools/generate/sources/nerdc-jss1-mathematics.md

    # Check that a runner answers
    python -m tools.generate ping --runner cloudflare

    # Write the topics schools are waiting for (GitHub Actions or a PC).
    # Needs TINSEL_API_URL and TINSEL_WORKER_TOKEN. Model lists are tried in
    # order: "cloudflare:@cf/google/gemma-4-26b-a4b-it,ollama:gemma4:26b"
    python -m tools.generate worker --max-jobs 2 --draft auto --review auto

    # Write one topic of a scheme of work here, without the server (the
    # worker's steps; any subject), to try prompts and measure cost
    python -m tools.generate scheme-topic \\
        --scheme curricula/schemes/jss1/english-studies.txt --topic 1

    # Back up the training-data log as a versioned zip
    python -m tools.generate export --out backups/generation-2026-12-11.zip

Runners: ``cloudflare`` (needs CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN),
``ollama`` (a local copy of the same model; OLLAMA_HOST, default
localhost:11434) or ``auto`` (Cloudflare, then Ollama).
"""

from __future__ import annotations

import argparse
import datetime
import os
import sys
from pathlib import Path

from .datalog import DEFAULT_ROOT, GenerationLog
from .runners import RunnerError, runner_from_name

DEFAULT_OUT = Path("build") / "generated"


def _source(args: argparse.Namespace) -> tuple[str, dict]:
    path = Path(args.source)
    record = {
        "path": str(path),
        "owner": args.source_owner,
        "licence": args.source_licence,
        "training_allowed": args.training_allowed,
    }
    return path.read_text(encoding="utf-8"), record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.generate")
    parser.add_argument("--log", type=Path, default=DEFAULT_ROOT)
    commands = parser.add_subparsers(dest="command", required=True)

    def runner_options(command: argparse.ArgumentParser) -> None:
        command.add_argument("--runner", default="auto")
        command.add_argument("--model", default=None)

    def source_options(command: argparse.ArgumentParser) -> None:
        command.add_argument("--source", required=True)
        command.add_argument("--source-owner", default="Tinsel (NERDC themes)")
        command.add_argument(
            "--source-licence", default="Tinsel's own summary of public themes"
        )
        command.add_argument(
            "--training-allowed",
            choices=("yes", "no", "unknown"),
            default="unknown",
            help="May this source be used to train Tinsel's own model later?",
        )

    topic = commands.add_parser("topic", help="draft one topic of a bundle")
    topic.add_argument("--bundle", type=Path, required=True)
    topic.add_argument("--topic", required=True)
    topic.add_argument("--concept", action="append", dest="concepts")
    topic.add_argument("--rounds", type=int, default=3)
    topic.add_argument("--out", type=Path, default=DEFAULT_OUT)
    runner_options(topic)
    source_options(topic)

    outline = commands.add_parser("outline", help="propose concepts from a scheme")
    outline.add_argument("--subject", required=True)
    outline.add_argument("--requires", type=Path, action="append", default=[])
    outline.add_argument("--out", type=Path, default=DEFAULT_OUT / "outline")
    runner_options(outline)
    source_options(outline)

    review = commands.add_parser("review", help="second-model review of a topic")
    review.add_argument("--bundle", type=Path, required=True)
    review.add_argument("--generated", type=Path, required=True)
    review.add_argument("--out", type=Path, default=DEFAULT_OUT / "reviewed")
    review.add_argument("--concept", action="append", dest="concepts")
    review.add_argument("--review-model", default=None)
    review.add_argument(
        "--no-top-up",
        action="store_true",
        help="leave concepts short instead of drafting replacements",
    )
    runner_options(review)
    source_options(review)

    compare = commands.add_parser("compare", help="compare drafting models")
    compare.add_argument("--bundle", type=Path, required=True)
    compare.add_argument("--topic", required=True)
    compare.add_argument("--concept", action="append", dest="concepts", required=True)
    compare.add_argument(
        "--candidate", action="append", dest="candidates", required=True
    )
    compare.add_argument("--review-model", default=None)
    compare.add_argument("--rounds", type=int, default=1)
    compare.add_argument("--out", type=Path, default=DEFAULT_OUT / "compare")
    compare.add_argument("--runner", default="cloudflare", choices=("cloudflare",))
    compare.add_argument("--model", default=None, help=argparse.SUPPRESS)
    source_options(compare)

    ping = commands.add_parser("ping", help="check that a runner answers")
    runner_options(ping)

    worker = commands.add_parser("worker", help="write topics schools are waiting for")
    worker.add_argument("--api", default=os.environ.get("TINSEL_API_URL", ""))
    worker.add_argument("--max-jobs", type=int, default=2)
    worker.add_argument(
        "--draft", default=os.environ.get("TINSEL_DRAFT_MODELS", "auto")
    )
    worker.add_argument(
        "--review", default=os.environ.get("TINSEL_REVIEW_MODELS", "auto")
    )
    worker.add_argument(
        "--until",
        default=None,
        metavar="HH:MM",
        help="keep working until this local time (e.g. 06:30 the next "
        "morning), waiting when nothing is queued; for a PC left on overnight",
    )
    worker.add_argument("--idle-minutes", type=float, default=15.0)

    trial = commands.add_parser(
        "scheme-topic", help="write one topic of a scheme of work, without the server"
    )
    trial.add_argument("--scheme", type=Path, required=True)
    trial.add_argument("--topic", type=int, required=True, help="from 1")
    trial.add_argument("--out", type=Path, default=DEFAULT_OUT / "schemes")
    trial.add_argument("--draft", default=os.environ.get("TINSEL_DRAFT_MODELS", "auto"))
    trial.add_argument(
        "--review", default=os.environ.get("TINSEL_REVIEW_MODELS", "auto")
    )

    export = commands.add_parser("export", help="back up the training-data log")
    export.add_argument("--out", type=Path, required=True)

    args = parser.parse_args(argv)
    log = GenerationLog(args.log)

    if args.command == "export":
        manifest = log.export(args.out)
        print(f"Wrote {args.out}: {manifest['files']}")
        return 0

    if args.command == "worker":
        return _worker(args)

    if args.command == "scheme-topic":
        return _scheme_topic(args, log)

    try:
        runner = runner_from_name(args.runner, args.model)

        if args.command == "ping":
            reply = runner.complete(
                "Reply with one word.", "Say ready.", max_tokens=200
            )
            print(f"{reply.runner} ({reply.model}) answered in {reply.seconds:.1f}s")
            return 0

        text, source = _source(args)

        if args.command == "compare":
            from .compare import cloudflare_candidate, compare_models
            from .review import reviewer_from_name

            _, report = compare_models(
                [cloudflare_candidate(m) for m in args.candidates],
                reviewer_from_name("cloudflare", args.review_model),
                log,
                bundle=args.bundle,
                topic_id=args.topic,
                concept_ids=args.concepts,
                source_text=text,
                source=source,
                out_dir=args.out,
                rounds=args.rounds,
            )
            print(report)
            return 0

        if args.command == "review":
            from .review import review_topic, reviewer_from_name

            target, report = review_topic(
                reviewer_from_name(args.runner, args.review_model),
                None if args.no_top_up else runner_from_name(args.runner, args.model),
                log,
                bundle=args.bundle,
                generated=args.generated,
                source_text=text,
                source=source,
                out_dir=args.out,
                concept_ids=args.concepts,
            )
            print(report)
            print(f"Reviewed topic written to {target} (not into curricula/).")
            return 0 if "Not usable yet" not in report else 1

        if args.command == "outline":
            from .outline import generate_outline

            written, problems = generate_outline(
                runner,
                log,
                source_text=text,
                source=source,
                subject_id=args.subject,
                requires=args.requires,
                out_dir=args.out,
            )

            for problem in problems:
                print(f"problem: {problem}", file=sys.stderr)

            for path in written:
                print(f"wrote {path}")

            return 1 if problems else 0

        from .pipeline import Targets, generate_topic

        target, report = generate_topic(
            runner,
            log,
            bundle=args.bundle,
            topic_id=args.topic,
            source_text=text,
            source=source,
            out_dir=args.out,
            concept_ids=args.concepts,
            targets=Targets(),
            max_rounds=args.rounds,
        )
        print(report)
        print(f"Topic written to {target} (not into curricula/).")
        return 0 if "Not usable yet" not in report else 1
    except RunnerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def models_from_spec(spec: str, *, review: bool = False):
    """A comma-separated list tried in order. Each entry is ``auto``,
    ``cloudflare`` or ``ollama``, optionally with a model after a colon."""

    from .review import reviewer_from_name
    from .runners import FallbackRunner

    make = reviewer_from_name if review else runner_from_name
    runners = []

    for entry in (part.strip() for part in spec.split(",")):
        if not entry:
            continue

        kind, _, model = entry.partition(":")
        runners.append(make(kind.strip(), model.strip() or None))

    if not runners:
        raise RunnerError("No models given")

    return runners[0] if len(runners) == 1 else FallbackRunner(runners)


def _scheme_topic(args: argparse.Namespace, log: GenerationLog) -> int:
    from .trial import run_trial

    try:
        drafter = models_from_spec(args.draft)
        reviewer = models_from_spec(args.review, review=True)
        target, report = run_trial(
            args.scheme, args.topic, drafter, reviewer, log, args.out
        )
    except (RunnerError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(report)
    print(f"Written to {target.parent} (not into curricula/).")
    return 0 if "Written and accepted" in report else 1


def local_now() -> datetime.datetime:
    """The time on this machine's clock, in its own time zone."""

    return datetime.datetime.now().astimezone()


def stop_time(text: str, now: datetime.datetime) -> datetime.datetime:
    """The next time the clock shows ``HH:MM``: today if it is still ahead,
    otherwise tomorrow (so 06:30 given at 23:00 means the next morning)."""

    try:
        hours, minutes = (int(part) for part in text.strip().split(":"))
        clock = datetime.time(hours, minutes)
    except ValueError:
        raise ValueError(f"--until wants a time like 06:30, not {text!r}") from None

    until = datetime.datetime.combine(now.date(), clock, tzinfo=now.tzinfo)
    return until if until > now else until + datetime.timedelta(days=1)


def _worker(args: argparse.Namespace) -> int:
    from .worker import WorkerClient, run, run_until

    token = os.environ.get("TINSEL_WORKER_TOKEN", "").strip()

    if not args.api or not token:
        print("error: set TINSEL_API_URL and TINSEL_WORKER_TOKEN", file=sys.stderr)
        return 2

    try:
        drafter = models_from_spec(args.draft)
        reviewer = models_from_spec(args.review, review=True)
    except RunnerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    client = WorkerClient(args.api, token)

    if args.until:
        try:
            until = stop_time(args.until, local_now())
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        print(f"Working until {until:%Y-%m-%d %H:%M}.")
        summary = run_until(
            client,
            drafter,
            reviewer,
            until=until,
            idle_minutes=args.idle_minutes,
            say=lambda text: print(f"{local_now():%H:%M} {text}"),
        )
    else:
        summary = run(client, drafter, reviewer, max_jobs=args.max_jobs)

    print(
        f"Claimed {summary.claimed}, done {summary.done}, failed {summary.failed}, "
        f"handed back {summary.handed_back}. Stopped: {summary.stopped or 'job limit'}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
