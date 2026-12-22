"""Run the simulated-schools difficulty experiment and print a report.

    python -m tinsel_fl.experiment --seeds 5 --output report.md
    python -m tinsel_fl.experiment --seeds 5 --min-answers 10 --epsilon 2.0 --downstream
    python -m tinsel_fl.experiment --seeds 3 --dp-sweep --downstream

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
from .evaluation import APPROACHES, FEDERATED, WorldReport, evaluate_world
from .federated import DEFAULT_MIN_ANSWERS
from .privacy import DEFAULT_DELTA, DEFAULT_DP_ROUNDS, PrivacyBudget, PrivacyUnit
from .simulation import SimulationConfig, simulate

DEFAULT_CURRICULUM = Path("curricula/nerdc/jss1-mathematics")
DEFAULT_DP_SWEEP: tuple[float | None, ...] = (0.5, 1.0, 2.0, 4.0, 8.0, None)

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
    local_fallback: bool = True,
    privacy_budget: PrivacyBudget | None = None,
    max_rounds: int | None = None,
    include_downstream: bool = False,
) -> list[WorldReport]:
    """Simulate and evaluate one world per seed."""

    curriculum = load_curriculum(curriculum_dir).curriculum
    base = config or SimulationConfig()
    runs = []

    for seed in seeds:
        world = simulate(
            curriculum.concepts, curriculum.questions, replace(base, seed=seed)
        )
        runs.append(
            evaluate_world(
                world,
                prior_sd=prior_sd,
                min_answers=min_answers,
                noise_sd=noise_sd,
                local_fallback=local_fallback,
                privacy_budget=privacy_budget,
                max_rounds=max_rounds,
                include_downstream=include_downstream,
                downstream_config=base,
            )
        )

    return runs


def run_dp_sweep(
    curriculum_dir: Path,
    seeds: Sequence[int],
    epsilons: Sequence[float | None] = DEFAULT_DP_SWEEP,
    delta: float = DEFAULT_DELTA,
    dp_unit: PrivacyUnit = "learner",
    dp_rounds: int = DEFAULT_DP_ROUNDS,
    prior_sd: float = DEFAULT_PRIOR_SD,
    config: SimulationConfig | None = None,
    min_answers: int = DEFAULT_MIN_ANSWERS,
    local_fallback: bool = True,
    include_downstream: bool = False,
) -> list[tuple[float | None, list[WorldReport]]]:
    """Evaluate federated calibration across a grid of privacy budgets."""

    from .evaluation import (
        SchoolReport,
        calibrate_federated,
        calibrate_locally,
        difficulties_in_use,
        difficulties_with_fallback,
        score_school,
    )
    from .simulation import simulate_downstream

    curriculum = load_curriculum(curriculum_dir).curriculum
    base = config or SimulationConfig()
    worlds = [
        simulate(curriculum.concepts, curriculum.questions, replace(base, seed=seed))
        for seed in seeds
    ]
    # Precompute each school's local calibration once across the sweep.
    locals_by_world = [
        [
            calibrate_locally(school, world.authored_difficulty, prior_sd).difficulties
            for school in world.schools
        ]
        for world in worlds
    ]
    results: list[tuple[float | None, list[WorldReport]]] = []

    for epsilon in epsilons:
        budget = (
            PrivacyBudget(epsilon=epsilon, delta=delta, unit=dp_unit)
            if epsilon is not None
            else None
        )
        world_reports: list[WorldReport] = []

        for world, school_locals in zip(worlds, locals_by_world, strict=True):
            authored = world.authored_difficulty
            truth = world.true_difficulty
            fed_result = calibrate_federated(
                world,
                prior_sd=prior_sd,
                min_answers=min_answers,
                privacy_budget=budget,
                max_rounds=dp_rounds if budget is not None else None,
            )
            fed_shared = fed_result.difficulties
            fed_no_fallback = difficulties_in_use(authored, fed_shared)
            school_reports: list[SchoolReport] = []

            for index, (school, local_cal) in enumerate(
                zip(world.schools, school_locals, strict=True)
            ):
                fed_diff = (
                    difficulties_with_fallback(authored, local_cal, fed_shared)
                    if local_fallback
                    else fed_no_fallback
                )
                eval_seed = world.seed * 1009 + index + 1
                downstream = (
                    simulate_downstream(
                        world,
                        school.spec,
                        fed_diff,
                        config=base,
                        seed=eval_seed,
                    )
                    if include_downstream
                    else None
                )
                school_reports.append(
                    SchoolReport(
                        school_id=school.spec.school_id,
                        learners=school.spec.learners,
                        answers=len(school.interactions),
                        questions_used=len(
                            {row.question_id for row in school.interactions}
                        ),
                        scores={
                            FEDERATED: score_school(
                                school,
                                fed_diff,
                                truth,
                                authored,
                                downstream=downstream,
                            )
                        },
                    )
                )

            world_reports.append(
                WorldReport(
                    schools=school_reports,
                    federated_rounds=fed_result.rounds,
                    federated_numbers_shared=fed_result.numbers_shared,
                    privacy=fed_result.privacy,
                )
            )

        results.append((epsilon, world_reports))

    return results


def _mean(values: Sequence[float | None]) -> float | None:
    present = [value for value in values if value is not None]

    return statistics.fmean(present) if present else None


def _cell(value: float | None, percent: bool = False) -> str:
    if value is None:
        return "-"

    return f"{value:.0%}" if percent else f"{value:.3f}"


def _extract_metric(score, attribute: str) -> float | None:
    if attribute.startswith("downstream."):
        if score.downstream is None:
            return None
        return getattr(score.downstream, attribute.split(".", 1)[1])

    return getattr(score, attribute)


def render(
    runs: Sequence[WorldReport],
    seeds: Sequence[int],
    min_answers: int = DEFAULT_MIN_ANSWERS,
    noise_sd: float = 0.0,
    local_fallback: bool = True,
) -> str:
    """Render a markdown report averaging each school over every seed."""

    schools = [report.school_id for report in runs[0].schools]
    rounds = statistics.fmean(run.federated_rounds for run in runs)
    shared = statistics.fmean(run.federated_numbers_shared for run in runs)
    privacies = [run.privacy for run in runs if run.privacy is not None]
    privacy = max(privacies, key=lambda p: p.epsilon) if privacies else None
    fallback_note = (
        "local fallback for held-back questions"
        if local_fallback
        else "authored fallback for held-back questions"
    )
    if privacy is not None:
        privacy_note = (
            f"formal ({privacy.epsilon:.2f}, {privacy.delta:g})-DP "
            f"({privacy.unit}-level, zCDP rho={privacy.rho:.4f}, "
            f"noise multiplier z={privacy.noise_multiplier:.2f})"
        )
    else:
        privacy_note = f"noise sd {noise_sd:g}"

    lines = [
        "# Simulated schools: question difficulty, four approaches",
        "",
        (
            f"Seeds: {', '.join(str(seed) for seed in seeds)}. Each number is "
            "the average over the seeds. Lower error is better; higher recall, "
            "precision, in-zone rate and agreement are better."
        ),
        "",
        (
            f"Federated: a school shares a question only after {min_answers} "
            f"answers ({fallback_note}); {privacy_note}. Average {rounds:.0f} "
            f"rounds and {shared:,.0f} numbers sent by all schools together. "
            "No raw answers are shared."
        ),
        "",
    ]

    sections: list[tuple[str, str, bool]] = [
        (
            "Difficulty error (mean gap from true d, 0 to 1 scale)",
            "difficulty_error",
            False,
        ),
        ("Mislabelled questions spotted (recall)", "mislabel_recall", True),
        ("Flags that were right (precision)", "mislabel_precision", True),
        ("Mastery error (estimator vs true mastery)", "mastery_error", False),
        ("Agreement on mastered or not (0.70 line)", "mastered_agreement", True),
    ]

    if runs[0].schools[0].scores[FEDERATED].downstream is not None:
        sections.extend(
            [
                (
                    "Downstream question picking error (mean |target d - true d|)",
                    "downstream.picking_error",
                    False,
                ),
                (
                    "Downstream in-zone rate (true P(correct) in [0.35, 0.85])",
                    "downstream.in_zone_rate",
                    True,
                ),
                (
                    "Downstream mastery error (fresh cohort)",
                    "downstream.mastery_error",
                    False,
                ),
                (
                    "Downstream mastered agreement (fresh cohort)",
                    "downstream.mastered_agreement",
                    True,
                ),
            ]
        )

    for title, attribute, percent in sections:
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
                        [
                            _extract_metric(report.scores[name], attribute)
                            for report in reports
                        ]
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


def render_dp_sweep(
    sweep: Sequence[tuple[float | None, Sequence[WorldReport]]],
    seeds: Sequence[int],
    min_answers: int = DEFAULT_MIN_ANSWERS,
    delta: float = DEFAULT_DELTA,
    dp_unit: PrivacyUnit = "learner",
    local_fallback: bool = True,
) -> str:
    """Render a privacy-vs-accuracy Markdown comparison table."""

    has_downstream = sweep[0][1][0].schools[0].scores[FEDERATED].downstream is not None
    headers = [
        "Privacy budget (ε)",
        "Noise z",
        "Rounds",
        "Mean diff error",
        "Small school error",
        "Large school error",
        "Mislabel recall",
    ]
    align = ["---", "---:", "---:", "---:", "---:", "---:", "---:"]
    if has_downstream:
        headers.extend(["Picking error", "In-zone rate"])
        align.extend(["---:", "---:"])

    lines = [
        f"# Differential Privacy vs. Accuracy ({dp_unit}-level, δ={delta:g})",
        "",
        (
            "Simulated schools and learners. "
            f"Seeds: {', '.join(str(seed) for seed in seeds)}; "
            f"min_answers={min_answers}; "
            f"local_fallback={'on' if local_fallback else 'off'}."
        ),
        "",
        *(
            [
                (
                    "Warning: record-level is not a sound guarantee here, "
                    "because one answer also moves its learner's refit ability."
                ),
                "",
            ]
            if dp_unit == "record"
            else []
        ),
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(align) + " |",
    ]

    for epsilon, reports in sweep:
        label = "∞ (no DP)" if epsilon is None else f"ε = {epsilon:g}"
        privacy = reports[0].privacy
        z_str = "-" if privacy is None else f"{privacy.noise_multiplier:.2f}"
        rounds = statistics.fmean(r.federated_rounds for r in reports)
        all_errors = [
            school.scores[FEDERATED].difficulty_error
            for r in reports
            for school in r.schools
        ]
        small_errors = [
            r.schools[0].scores[FEDERATED].difficulty_error for r in reports
        ]
        large_errors = [
            r.schools[-1].scores[FEDERATED].difficulty_error for r in reports
        ]
        recalls = [
            school.scores[FEDERATED].mislabel_recall
            for r in reports
            for school in r.schools
        ]
        row = [
            label,
            z_str,
            f"{rounds:.0f}",
            _cell(_mean(all_errors)),
            _cell(_mean(small_errors)),
            _cell(_mean(large_errors)),
            _cell(_mean(recalls), percent=True),
        ]
        if has_downstream:
            pick_errs = [
                school.scores[FEDERATED].downstream.picking_error
                for r in reports
                for school in r.schools
                if school.scores[FEDERATED].downstream is not None
            ]
            zones = [
                school.scores[FEDERATED].downstream.in_zone_rate
                for r in reports
                for school in r.schools
                if school.scores[FEDERATED].downstream is not None
            ]
            row.extend([_cell(_mean(pick_errs)), _cell(_mean(zones), percent=True)])

        lines.append("| " + " | ".join(row) + " |")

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
    parser.add_argument(
        "--no-local-fallback",
        action="store_true",
        help="fall back to authored d instead of local d for held-back questions",
    )
    parser.add_argument(
        "--downstream",
        action="store_true",
        help="re-run a paired cohort to measure adaptive question picking",
    )
    parser.add_argument("--epsilon", type=float, default=None)
    parser.add_argument("--delta", type=float, default=DEFAULT_DELTA)
    parser.add_argument(
        "--dp-unit",
        choices=("record", "learner"),
        default="learner",
        help="learner (default) is the sound guarantee; record is for comparison only",
    )
    parser.add_argument("--dp-rounds", type=int, default=DEFAULT_DP_ROUNDS)
    parser.add_argument(
        "--dp-sweep",
        action="store_true",
        help="sweep epsilon values and print a privacy-vs-accuracy table",
    )
    parser.add_argument("--output", type=Path, help="write the report here too")
    args = parser.parse_args(argv)

    if args.seeds < 1:
        parser.error("--seeds must be at least 1")

    if args.min_answers < 1:
        parser.error("--min-answers must be at least 1")

    if args.noise_sd < 0:
        parser.error("--noise-sd cannot be negative")

    if args.epsilon is not None and args.noise_sd > 0:
        parser.error("Use either --epsilon or --noise-sd, not both")

    seeds = list(range(args.first_seed, args.first_seed + args.seeds))
    local_fallback = not args.no_local_fallback

    if args.dp_sweep:
        sweep = run_dp_sweep(
            args.curriculum,
            seeds,
            delta=args.delta,
            dp_unit=args.dp_unit,
            dp_rounds=args.dp_rounds,
            prior_sd=args.prior_sd,
            min_answers=args.min_answers,
            local_fallback=local_fallback,
            include_downstream=args.downstream,
        )
        report = render_dp_sweep(
            sweep,
            seeds,
            min_answers=args.min_answers,
            delta=args.delta,
            dp_unit=args.dp_unit,
            local_fallback=local_fallback,
        )
    else:
        budget = (
            PrivacyBudget(epsilon=args.epsilon, delta=args.delta, unit=args.dp_unit)
            if args.epsilon is not None
            else None
        )
        runs = run(
            args.curriculum,
            seeds,
            args.prior_sd,
            min_answers=args.min_answers,
            noise_sd=args.noise_sd,
            local_fallback=local_fallback,
            privacy_budget=budget,
            max_rounds=args.dp_rounds if budget is not None else None,
            include_downstream=args.downstream,
        )
        report = render(
            runs,
            seeds,
            args.min_answers,
            args.noise_sd,
            local_fallback=local_fallback,
        )

    sys.stdout.write(report + "\n")

    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
