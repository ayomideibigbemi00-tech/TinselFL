# TinselFL-Edu Development Status

_Last verified: 2026-12-08_

## Verified baseline

- Full test suite: **494 passed** (Python 3.13, Linux).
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

- One institution is selected per API process through
  `TINSEL_INSTITUTION_ID`.
- Institution data is stored in separate SQLite database files.
- The API does not yet authenticate learners or enforce learner-level access
  permissions.
- The student-facing web application does not exist yet.
- Curriculum upload/ingestion is not implemented.
- Federated-learning clients, coordinator, aggregation, and privacy evaluation
  are future work.
- Versioned database migrations have not yet been introduced.

Do not expose the current API publicly or use real learner data until identity,
institution membership, learner-level authorisation, and the associated isolation
tests are implemented.

## Next development sequence

1. Design and implement authenticated institution membership and learner-level
   authorisation without trusting client-supplied institution identifiers.
2. Expand institution-isolation tests around the authenticated request context.
3. Build the blue-and-white Tinsel student experience and connect it to the API.
4. Implement curriculum ingestion and generation of structured learning content
   and assessments.
5. Introduce simulated federated schools and evaluate aggregation, privacy,
   security, and performance.

Federated learning remains deferred until the non-federated learning experience and
institution boundaries are dependable.
