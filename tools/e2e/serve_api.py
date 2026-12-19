"""Start a throwaway Tinsel API for the browser end-to-end tests.

    python tools/e2e/serve_api.py [--port 8765]

Everything is simulated and lives in a new temporary folder, deleted when the
server stops: JSS1 Mathematics in Tinsel Independent, the demo school (with
JSS1 Mathematics and its simulated students), a school admin "Head Teacher"
and a JSS1 maths teacher "Mrs Bello". Developer sign-in is on, so the tests
sign in by name. Never point this at real data.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CURRICULUM = ROOT / "curricula/nerdc/jss1-mathematics"

# Names the tests sign in with (apps/web/e2e/people.ts).
SCHOOL_ADMIN_NAME = "Head Teacher"
TEACHER_NAME = "Mrs Bello"


def prepare(folder: Path) -> None:
    """Seed the simulated school and Independent into ``folder``/data."""

    from tinsel_edu.curriculum_files import load_curricula
    from tinsel_edu.demo_school import DEMO_SCHOOL_ID, grant, seed_demo_school
    from tinsel_edu.directory import (
        INDEPENDENT_INSTITUTION_ID,
        SCHOOL_ADMIN,
        TEACHER,
        Directory,
    )
    from tinsel_edu.seed import seed_institution

    os.chdir(folder)
    directory = Directory()
    directory.initialize()

    independent = directory.institution_database(INDEPENDENT_INSTITUTION_ID)
    independent.initialize()
    seed_institution(independent, load_curricula([CURRICULUM]).curriculum)
    seed_demo_school(directory, CURRICULUM)

    for name, role, classes in (
        (SCHOOL_ADMIN_NAME, SCHOOL_ADMIN, ()),
        (TEACHER_NAME, TEACHER, ("jss1",)),
    ):
        email = f"{name.lower().replace(' ', '.')}@e2e.test"
        # The same account developer sign-in gives this name.
        directory.sign_in("development", name, name, email, name)
        grant(directory, email, role, DEMO_SCHOOL_ID, classes)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)

    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "apps/api")]
    folder = Path(tempfile.mkdtemp(prefix="tinsel-e2e-"))

    try:
        prepare(folder)
        os.environ["TINSEL_AUTH_MODE"] = "development"

        import uvicorn

        uvicorn.run(
            "tinsel_api.main:app", host="127.0.0.1", port=args.port, log_level="warning"
        )
    finally:
        os.chdir(ROOT)
        shutil.rmtree(folder, ignore_errors=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
