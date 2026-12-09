# Hosting a tester build

Status: **chosen for the tester round (E, 2026-12-09): free tools only, no
payment card.** It covers a small round of testers (tens of learners), not a
launch. The API has no rate limiting and all curriculum content is an
unreviewed AI draft.

| Part | Host | Why |
|---|---|---|
| API (`apps/api`) | PythonAnywhere free plan | No card. Does not sleep. Its 512 MB disk keeps the SQLite databases between restarts (Maths is about 2.5 MB) |
| Web app (`apps/web`) | Cloudflare Pages | No card. Free static hosting; `public/_redirects` sends every route to `index.html` |
| Sign-in | Clerk development instance | Works on any web address with no domain of our own. Up to 100 users; shows a "development" label |

## Trade-offs

- **Monthly click.** A free PythonAnywhere web app stops after a month unless
  someone presses "Run until 1 month from today" on its Web tab.
- **One worker.** Requests are served one at a time. Fine for a few testers.
- **Limited outbound internet.** Free accounts can only reach allow-listed
  sites, and Clerk's key endpoint isn't one. So the API checks sign-ins with the
  Clerk instance's PEM public key from `TINSEL_CLERK_JWT_KEY` and never calls
  Clerk.
- **WSGI, not ASGI.** PythonAnywhere's ASGI hosting is a beta, so
  `deploy/wsgi.py` wraps FastAPI with `a2wsgi` and runs as an ordinary free web
  app.
- **Manual updates.** The website redeploys on every push to `main`; the API
  updates only after `git pull` and Reload on PythonAnywhere.
- **Backups.** Download `data/directory.db` and `data/institutions/*.db` from
  the Files tab now and then.

## Options ruled out

- **Fly.io**: its free allowance needs a payment card. `Dockerfile`, `fly.toml`
  and `deploy/start.sh` stay in the repository for a later paid host.
- **Render free**: wipes the disk whenever the service sleeps (after 15 idle
  minutes) or redeploys. Persistent disks are paid.
- **Hugging Face Spaces (free CPU)**: the disk is wiped on every restart.
- **Koyeb, Oracle Cloud Free**: need a payment card.
- **A hosted database (e.g. Turso)**: would replace the one-SQLite-file-per-
  institution design. Not needed for a tester round.

## Steps

The step-by-step guide for E is in the project thread. In short:

1. On PythonAnywhere (Bash console):
   `git clone https://github.com/ayomideibigbemi00-tech/TinselFL.git`, create a
   virtualenv, `pip install -e ".[api,pythonanywhere]"`, and seed Maths with
   `python -m tinsel_edu.seed --institution tinsel_independent --curriculum curricula/nerdc/sss3-mathematics`.
2. Paste the Clerk instance's PEM public key into `deploy/clerk.pem` and create
   `deploy/pythonanywhere.env` (both git-ignored):
   ```
   TINSEL_CLERK_ISSUER=https://actual-bee-7744.clerk.accounts.dev
   TINSEL_CORS_ORIGINS=https://<pages-project>.pages.dev
   TINSEL_CLERK_AUTHORIZED_PARTIES=https://<pages-project>.pages.dev
   ```
3. Web tab: add a web app with **Manual configuration**, choose the virtualenv,
   and replace the WSGI file's contents with the three lines in
   `deploy/wsgi.py`'s docstring. Reload, then check `/ready`.
4. Cloudflare Pages: root directory `apps/web`, build `npm ci && npm run build`,
   output `dist`, variables `NODE_VERSION=22`,
   `VITE_API_URL=https://<username>.pythonanywhere.com` and
   `VITE_CLERK_PUBLISHABLE_KEY` (the development instance's `pk_test_...`).

Never set `TINSEL_AUTH_MODE=development` or `VITE_AUTH_MODE=development` on a
hosted build. `deploy/wsgi.py` refuses to start in development mode.
