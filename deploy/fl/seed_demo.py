"""Seed three simulated school SQLite databases for the Docker Compose FL demo."""

from pathlib import Path

from tinsel_edu.curriculum_files import load_curriculum
from tinsel_fl.simulation import SchoolSpec, SimulationConfig, simulate
from tinsel_fl.sqlite_source import seed_simulated_school_dbs


def main() -> None:
    curriculum = load_curriculum(Path("curricula/nerdc/jss1-mathematics")).curriculum
    config = SimulationConfig(
        schools=(
            SchoolSpec("school-a", 30, -0.4),
            SchoolSpec("school-b", 60, 0.1),
            SchoolSpec("school-c", 120, 0.3),
        ),
        answers_per_learner=25,
        seed=2026,
    )
    world = simulate(curriculum.concepts, curriculum.questions, config)
    out_dir = Path("data/fl_demo/institutions")
    paths = seed_simulated_school_dbs(world, out_dir)
    Path("data/fl_demo/edge").mkdir(parents=True, exist_ok=True)
    for path in paths:
        print(f"Seeded {path}")


if __name__ == "__main__":
    main()
