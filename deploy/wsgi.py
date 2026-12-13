"""Run the Tinsel API as a WSGI app (PythonAnywhere's free plan).

PythonAnywhere's free web apps speak WSGI; FastAPI speaks ASGI, so a2wsgi
bridges the two. PythonAnywhere's own ASGI hosting is still a beta.

The host's WSGI file only needs:

    import sys
    sys.path.insert(0, "/home/<username>/TinselFL/deploy")
    from wsgi import application

Configuration comes from /home/<username>/TinselFL/deploy/pythonanywhere.env
(KEY=value lines, git-ignored), because PythonAnywhere's free web apps have
no settings page for environment variables. Clerk's PEM public key may instead
be pasted as-is into deploy/clerk.pem (also git-ignored), and the backup
public key into deploy/backup-public-key.pem (docs/backups.md).
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = Path(__file__).resolve().parent / "pythonanywhere.env"
KEY_FILE = Path(__file__).resolve().parent / "clerk.pem"
BACKUP_KEY_FILE = Path(__file__).resolve().parent / "backup-public-key.pem"


def _load_env(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()

        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


_load_env(ENV_FILE)

if KEY_FILE.exists():
    os.environ.setdefault(
        "TINSEL_CLERK_JWT_KEY", KEY_FILE.read_text(encoding="utf-8-sig").strip()
    )

if BACKUP_KEY_FILE.exists():
    os.environ.setdefault(
        "TINSEL_BACKUP_PUBLIC_KEY",
        BACKUP_KEY_FILE.read_text(encoding="utf-8-sig").strip(),
    )

if os.getenv("TINSEL_AUTH_MODE", "clerk").strip().lower() == "development":
    raise RuntimeError(
        "TINSEL_AUTH_MODE=development lets anyone sign in as anyone. "
        "Hosted servers must use clerk."
    )

# Institution databases live in data/ relative to the working directory.
os.chdir(ROOT)
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "apps" / "api")]

from a2wsgi import ASGIMiddleware
from tinsel_api.dependencies import get_directory
from tinsel_api.main import app

# a2wsgi does not run FastAPI's startup hook, so do its work here.
get_directory()

application = ASGIMiddleware(app)
