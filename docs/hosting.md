# Hosting a tester build

Status: **chosen for the tester round (E, 2026-12-09): free tools only, no
payment card.** It covers a small round of testers (tens of learners), not a
launch. The API's rate limit is in memory, per signed-in account, which only works
with one server process. All curriculum content is an unreviewed AI draft.

| Part | Host | Why |
|---|---|---|
| API (`apps/api`) | PythonAnywhere free plan | No card. Does not sleep. Its 512 MB disk keeps the SQLite databases between restarts (Maths is about 2.5 MB) |
| Web app (`apps/web`) | Cloudflare Workers (static assets) | No card. Free static hosting; `apps/web/wrangler.jsonc` serves `dist/` and sends every other route to `index.html` |
| Sign-in | Clerk development instance | Works on any web address with no domain of our own. Up to 100 users; shows a "development" label |

## Trade-offs

- **Monthly click.** A free PythonAnywhere web app stops after a month unless
  someone presses "Run until 1 month from today" on its Web tab.
- **One worker.** Requests are served one at a time. Fine for a tester round; see
  "How many people at once" below.
- **Limited outbound internet.** Free accounts can only reach allow-listed
  sites, and Clerk's key endpoint isn't one. So the API checks sign-ins with the
  Clerk instance's PEM public key from `TINSEL_CLERK_JWT_KEY` and never calls
  Clerk.
- **WSGI, not ASGI.** PythonAnywhere's ASGI hosting is a beta, so
  `deploy/wsgi.py` wraps FastAPI with `a2wsgi` and runs as an ordinary free web
  app.
- **Manual API updates.** The website rebuilds and redeploys on every push to `main`; the API
  updates only after `git pull` and Reload on PythonAnywhere.
- **Backups.** Nightly and encrypted, to a private GitHub repository; see
  `docs/backups.md`. Free web apps cannot run scheduled tasks, so GitHub
  Actions fetches the backup from the API.

## How many people at once

Checked 2026-12-10 against the providers' own pages; these are estimates, not
load tests.

- **Clerk development instance: 100 accounts in total.** This is the first
  hard limit, and it counts everyone who has ever signed up, not who is online.
  A production instance (Hobby plan: 50,000 monthly retained users, free) needs
  a domain of our own.
- **PythonAnywhere free: one web worker, so one API request at a time.** Web
  apps don't use the 100 CPU-second console allowance. After the query fix a
  dashboard needs about four API calls, each tens of milliseconds locally
  (slower on the shared host). A learner answering a question every 20 seconds
  keeps the worker busy a few percent of the time, so roughly 30 to 60 learners
  actively answering at once before waits become noticeable, and a class of
  30 all opening the dashboard in the same second waits a few seconds. Bandwidth
  is "low" and unpublished; responses are gzip-compressed.
- **Cloudflare Workers free:** static files (the whole web app) are free and
  unlimited. Not a limit at this size.

## When something goes wrong

If a request fails with an error nobody planned for, the learner sees
"Something went wrong on Tinsel's side. Reference: XXXXXXXX." The same
reference appears in two places:

- the **Recent errors** card on the Tinsel admin page (`/platform`): time,
  request (route template, never real IDs), error type and the line of
  Tinsel's code where it happened;
- the server log with the full traceback (on PythonAnywhere: Web tab, error
  log). Search it for the reference.

The summaries are kept in `data/api-errors.db` (newest 500), beside
`directory.db`. They hold no error messages or request data, and are not part
of the backups. Code: `apps/api/tinsel_api/error_log.py`.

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
   TINSEL_CORS_ORIGINS=https://tinsel-edu.<subdomain>.workers.dev
   TINSEL_CLERK_AUTHORIZED_PARTIES=https://tinsel-edu.<subdomain>.workers.dev
   # Optional: the content worker (docs/content-generation.md, "Worker")
   TINSEL_WORKER_TOKEN=<long random token, also a GitHub secret>
   TINSEL_GITHUB_TOKEN=<fine-grained token, Actions read and write>
   ```
3. Web tab: add a web app with **Manual configuration**, choose the virtualenv,
   and replace the WSGI file's contents with the three lines in
   `deploy/wsgi.py`'s docstring. Reload, then check `/ready`.
4. Cloudflare (Workers & Pages › Create application › Import a repository /
   From Git repository): pick the repository, name the Worker `tinsel-edu`
   (it must match `name` in `apps/web/wrangler.jsonc`), root directory
   `apps/web`, build command `npm ci && npm run build`, deploy command
   `npx wrangler deploy`, and build variables
   `VITE_API_URL=https://<username>.pythonanywhere.com` and
   `VITE_CLERK_PUBLISHABLE_KEY` (the development instance's `pk_test_...`).
   `apps/web/.node-version` pins Node 22 (the version CI tests).
   The site is then at `https://tinsel-edu.<subdomain>.workers.dev`.
   Cloudflare Pages would also work, but its "create" option no longer shows
   in new dashboards, so the repository uses a Worker with static assets.

### Updating the API

In a PythonAnywhere Bash console, run `cd ~/TinselFL && git pull`, then press
Reload on the Web tab. When lessons, worked examples or questions have changed,
also run this before Reload, once per institution that holds the curriculum
(the demo school too). It updates them in place and keeps every learner's
progress; answers already given keep their marks:

```
workon <virtualenv> && python -m tinsel_edu.seed --institution tinsel_independent --curriculum curricula/nerdc/sss3-mathematics --refresh-content
python -m tinsel_edu.seed --institution demo_school --curriculum curricula/nerdc/sss3-mathematics --refresh-content
```

A refresh also adds new questions to existing concepts. A new concept still
needs a full seed into an empty database.

### The demo school and staff roles

To add the simulated demo school (safe to run again), and give people roles
once they have signed in to the live site at least once:

```
cd ~/TinselFL && workon <virtualenv>
python -m tinsel_edu.demo_school seed
python -m tinsel_edu.demo_school accounts
python -m tinsel_edu.demo_school grant --email <email> --role school_admin
python -m tinsel_edu.demo_school grant --email <email> --role platform_admin
```

Then press Reload on the Web tab.

Never set `TINSEL_AUTH_MODE=development` or `VITE_AUTH_MODE=development` on a
hosted build. `deploy/wsgi.py` refuses to start in development mode.
