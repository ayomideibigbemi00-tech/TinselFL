# TinselFL-Edu

Tinsel is an intelligent personalised-learning platform. Its learning engine uses
learner assessment history to estimate concept mastery, recommend learning activities,
select adaptive questions, and report progress.

The current repository contains the Python learning engine and a FastAPI backend.
The student-facing web application has not been started yet.

## Current implementation

- Python 3.12 or newer.
- SQLite with one database file per institution.
- Repository and service layers around the educational data.
- Mastery estimation and prerequisite-aware concept recommendations.
- Adaptive question selection.
- Answer grading and atomic persistence of responses and interactions.
- Learner progress reports and performance trends.
- FastAPI endpoints for curriculum discovery and learner assessment workflows.
- Pytest and Ruff checks.

The core educational package has no runtime dependencies. FastAPI and Uvicorn are
optional API dependencies.

## Development setup

From the repository root, create and activate a virtual environment, then install
the development and API extras:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,api]"
```

Python 3.12 or newer is supported; `py -3.14` is only an example for the current
development environment.

## Verify the project

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

## Load the demo curriculum

New databases are empty. To load the demo arithmetic curriculum (place value,
multiplication facts, short division and long division, each with a lesson,
worked examples and questions) into an empty institution database:

```powershell
python -m tinsel_edu.seed                          # tinsel_demo
python -m tinsel_edu.seed --institution school_001
```

The seed is simulated data that stands in for a school's uploaded curriculum. It
only runs on a database with no curriculum and writes everything in one
transaction.

## Run the API locally

The API currently selects one institution per running process through the
`TINSEL_INSTITUTION_ID` environment variable. If it is not set, the development
institution `tinsel_demo` is used.

```powershell
$env:TINSEL_INSTITUTION_ID = "tinsel_demo"
python -m uvicorn tinsel_api.main:app --app-dir apps/api --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API documentation.

### Current API routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Process liveness |
| GET | `/ready` | Database readiness |
| GET | `/api/v1/fields` | List academic fields |
| GET | `/api/v1/subjects` | List subjects |
| GET | `/api/v1/subjects/{subject_id}/topics` | List a subject's topics |
| GET | `/api/v1/topics/{topic_id}/concepts` | List a topic's concepts |
| GET | `/api/v1/concepts/{concept_id}/content` | A concept's lesson, then its worked examples |
| GET | `/api/v1/learners/{learner_id}/progress` | Get learner progress |
| GET | `/api/v1/learners/{learner_id}/performance-trend` | Get learner performance trend |
| GET | `/api/v1/learners/{learner_id}/recommendations` | Recommend a concept |
| GET | `/api/v1/learners/{learner_id}/next-question` | Select the next question |
| GET | `/api/v1/learners/{learner_id}/next-activity` | Next lesson, worked example or question on a learning path |
| POST | `/api/v1/learners/{learner_id}/content/{content_id}/complete` | Record a completed lesson or worked example |
| POST | `/api/v1/learners/{learner_id}/answers` | Grade and save an answer |

## Institution isolation and security status

Each institution has a separate SQLite database file. The institution identifier is
validated before it is used to construct a database path. API requests resolve the
institution from server configuration; clients cannot select an institution by
sending an institution ID in the request.

This is an early development API, **not a production authentication or
authorisation system**. It currently runs against one configured institution per
process and does not authenticate learners or verify that a caller is allowed to
access a particular `learner_id`. Do not expose it publicly or use real learner
records until authentication, membership-based institution resolution, and
learner-level authorisation have been implemented and tested.

## Product and architecture direction

The initial experience is an individual student portal with Tinsel's blue-and-white
identity. The architecture must continue to support multiple institutions and
institution-specific curricula.

Curriculum ingestion, the student-facing web application, and federated-learning
coordination are later development phases. Federated learning is not part of the
current implementation: the working non-federated learning baseline comes first.
