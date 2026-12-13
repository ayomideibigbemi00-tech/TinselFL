"""Run the simulated-schools difficulty experiment and print a report.

    python -m tinsel_fl.experiment --seeds 5 --output report.md
    python -m tinsel_fl.experiment --seeds 5 --min-answers 10 --noise-sd 1.0

Each seed builds a fresh simulated world (new learners, new hidden truths)
from the same curriculum, and the report gives each school's average over the
seeds. Results describe the simulation's invented assumptions (see
``simulation``), not real schools.
"""

import argparse
import statistics
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from tinsel_edu.curriculum_files import load_curriculum

from .calibration import DEFAULT_PRIOR_SD
from .evaluation import APPROACHES, WorldReport, evaluate_world
from .federated import DEFAULT_MIN_ANSWERS
from .simulation import SimulationConfig, simulate

DEFAULT_CURRICULUM = Path("curricula/nerdc/jss1-mathematics")

_LABELS = {
    "authored": "Authored",
    "local": "Local only",
    "centralised": "Centralised",
    "federated": "Federated",
}


def run(
    curriculum_dir: Path,
    seeds: Sequence[int],
    prior_sd: float = DEFAULT_PRIOR_SD,
    config: SimulationConfig | None = None,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
) -> list[WorldReport]:
    """Simulate and evaluate one world per seed."""

    curriculum = load_curriculum(curriculum_dir).curriculum
    base = config or SimulationConfig()
    runs = []

    for seed in seeds:
        world = simulate(
            curriculum.concepts, curriculum.questions, replace(base, seed=seed)
        )
        runs.append(evaluate_world(world, prior_sd, min_answers, noise_sd))

    return runs


def _mean(values: Sequence[float | None]) -> float | None:
    present = [value for value in values if value is not None]

    return statistics.fmean(present) if present else None


def _cell(value: float | None, percent: bool = False) -> str:
    if value is None:
        return "-"

    return f"{value:.0%}" if percent else f"{value:.3f}"


def render(
    runs: Sequence[WorldReport],
    seeds: Sequence[int],
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
) -> str:
    """Render a markdown report averaging each school over every seed."""

    schools = [report.school_id for report in runs[0].schools]
    rounds = statistics.fmean(run.federated_rounds for run in runs)
    shared = statistics.fmean(run.federated_numbers_shared for run in runs)
    lines = [
        "# Simulated schools: question difficulty, four approaches",
        "",
        (
            f"Seeds: {', '.join(str(seed) for seed in seeds)}. Each number is "
            "the average over the seeds. Lower error is better; higher recall, "
            "precision and agreement are better."
        ),
        "",
        (
            f"Federated: a school shares a question only after {min_answers} "
            f"answers; noise sd {noise_sd:g}. Average {rounds:.0f} rounds and "
            f"{shared:,.0f} numbers sent by all schools together. No raw answers "
            "are shared."
        ),
        "",
    ]

    sections = (
        ("Difficulty error (mean gap from true d, 0 to 1 scale)", "difficulty_error"),
        ("Mislabelled questions spotted (recall)", "mislabel_recall"),
        ("Flags that were right (precision)", "mislabel_precision"),
        ("Mastery error (estimator vs true mastery)", "mastery_error"),
        ("Agreement on mastered or not (0.70 line)", "mastered_agreement"),
    )

    for title, attribute in sections:
        percent = attribute != "difficulty_error" and attribute != "mastery_error"
        lines += [
            f"## {title}",
            "",
            "| School | Learners | Answers | "
            + " | ".join(_LABELS[name] for name in APPROACHES)
            + " |",
            "| --- | ---: | ---: | " + " | ".join("---:" for _ in APPROACHES) + " |",
        ]

        for index, school_id in enumerate(schools):
            reports = [run.schools[index] for run in runs]
            cells = [
                _cell(
                    _mean(
                        [getattr(report.scores[name], attribute) for report in reports]
                    ),
                    percent,
                )
                for name in APPROACHES
            ]
            answers = round(statistics.fmean(report.answers for report in reports))
            lines.append(
                f"| {school_id} | {reports[0].learners} | {answers} | "
                + " | ".join(cells)
                + " |"
            )

        lines.append("")

    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--curriculum", type=Path, default=DEFAULT_CURRICULUM)
    parser.add_argument("--seeds", type=int, default=1, help="number of worlds")
    parser.add_argument("--first-seed", type=int, default=2026)
    parser.add_argument("--prior-sd", type=float, default=DEFAULT_PRIOR_SD)
    parser.add_argument("--min-answers", type=int, default=DEFAULT_MIN_ANSWERS)
    parser.add_argument("--noise-sd", type=float, default=0.0)
    parser.add_argument("--output", type=Path, help="write the report here too")
    args = parser.parse_args(argv)

    if args.seeds < 1:
        parser.error("--seeds must be at least 1")

    if args.min_answers < 1:
        parser.error("--min-answers must be at least 1")

    if args.noise_sd < 0:
        parser.error("--noise-sd cannot be negative")

    seeds = list(range(args.first_seed, args.first_seed + args.seeds))
    runs = run(
        args.curriculum,
        seeds,
        args.prior_sd,
        min_answers=args.min_answers,
        noise_sd=args.noise_sd,
    )
    report = render(runs, seeds, args.min_answers, args.noise_sd)
    sys.stdout.write(report + "\n")

    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
