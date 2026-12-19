# TinselFL-Edu Development Status

_Last verified: 2026-12-08_

## Verified baseline

- Full test suite: **534 passed** (Python 3.13, Linux).
- `ruff check .`: all checks passed.
- `ruff format --check .`: all files formatted.
- CI (`.github/workflows/ci.yml`) runs pytest, `ruff check` and
  `ruff format --check` on Python 3.12 and 3.14 for pushes to `main` and for pull
  requests.
- Public question schema does not expose `correct_answer`.

Known gaps from the December 2026 audit are listed in `docs/architecture.md`.

## Current implementation

The repository contains the dependency-light Python learning engine, SQLite
persistence, repository and service layers, and a FastAPI API.

Implemented learning capabilities:

- Curriculum structures and repositories.
- Question catalogue and grading.
- Atomic response and interaction persistence.
- Mastery estimation.
- Prerequisite-aware recommendations.
- Adaptive question selection.
- Learner progress and performance trends.

The API exposes curriculum discovery, learner progress, performance trends,
recommendations, next-question selection, and answer submission. Request and
response schemas are explicit, and correct answers are excluded from public
question responses.

## Current boundaries

- Sign-in through Clerk (or development mode), with the institution resolved
  from the caller's active membership in the central directory.
- Institution data is stored in separate SQLite database files.
- Learners can only access their own record; teacher and admin views of other
  learners are not built.
- Age and parental-consent rules for minors are a placeholder only.
- The student web app (`apps/web`) covers sign-in, dashboard, choosing a
  concept, learning paths and joining a school. Teacher and school admin
  screens do not exist yet.
- Curriculum upload: reading and splitting a scheme of work into classes,
  and the school admin's upload, correction and confirm screen with storage
  in the school's own database, are built (see `docs/curriculum-upload.md`);
  generation from confirmed uploads is not.
- Teachers' lesson notes: a teacher uploads a typed note (Word, text PDF or
  pasted text) for a curriculum topic; it becomes the topic's lesson and the
  worker writes only the missing worked examples and questions (see
  `docs/lesson-notes.md`). Photos and handwritten notes are not read yet.
- Federated learning: only a simulation exists (`src/tinsel_fl`, see
  `docs/federated-learning.md`). It compares question-difficulty calibration
  local-only, centralised and federated (per-question statistics only, a
  minimum-answers rule and optional noise) on simulated schools. Any use of
  real school data, a formal privacy guarantee and networking between real
  schools are not built.
- Backups: nightly, encrypted per database, stored in a private GitHub
  repository, with a restore command (see `docs/backups.md`). They need the
  one-time set-up in that document before they run.
- Versioned database migrations have not yet been introduced. Older databases
  are upgraded in place on start (additive columns, one table rebuild), and
  each is copied aside first when a change is needed (`docs/backups.md`,
  "Copies before upgrades").

Do not use real learner data until consent rules, account deletion and audit
logging are in place.

## Next development sequence

1. Done: accounts, sign-in (Clerk), memberships and institution isolation tests.
2. Frontend-ready API: CORS, curriculum tree, mastery map, migrations.
3. Started: the Tinsel student web app, connected to the API. Next: progress
   page, teacher screens, hosting.
4. Implement curriculum ingestion and generation of structured learning content
   and assessments.
5. Started: simulated schools for question-difficulty calibration, with
   local-only, centralised and federated rounds compared. Next: measure the
   effect on question picking, then privacy, security and performance work.

Federated learning remains deferred until the non-federated learning experience and
institution boundaries are dependable.
