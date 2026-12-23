# TinselFL-Edu

TinselFL-Edu is a **Privacy-Preserving Personalised Learning, Federated Learning, and On-Device Edge AI** platform built for secondary schools (NERDC JSS1–SS3).

Each school stores its learners' records in an isolated local SQLite database. The adaptive engine estimates concept mastery, recommends prerequisite-aware next steps, selects adaptive questions, and reports qualitative progress — while the **Federated Learning (`tinsel_fl`)** and **On-Device Edge AI (`tinsel_fl.edge_ai`)** layers let schools collaboratively calibrate question difficulty with formal $(\varepsilon, \delta)$-Differential Privacy and run sub-millisecond quantized knowledge-tracing models completely offline.

## Architecture at a glance

| Layer | Location | Highlights |
| --- | --- | --- |
| **Core Learning Engine** | `src/tinsel_edu/` | Zero runtime dependencies, Python 3.12+, per-institution SQLite (WAL mode), Bayesian mastery estimation, prerequisite-aware recommendations, adaptive question selection, prompt-aware unit-tolerant grading |
| **FastAPI Backend** | `apps/api/` | Clerk RS256 JWT auth (fail-closed), strict Pydantic schemas, learner/teacher/school-admin/Tinsel-admin portals, curriculum upload & scheme splitting, encrypted nightly backups |
| **Web Application** | `apps/web/` | React 19 + TypeScript + Vite SPA, light/dark mode, centered sign-in/sign-up, learner Dashboard, Learn, Progress, Concept study paths, and Teacher / School Admin / Platform portals |
| **NERDC Curricula** | `curricula/` | JSS1–SS3 Mathematics (214 concepts, 3,434 verified questions, 10 worked examples + 16 questions per concept), dynamic question templates, schemes of work & automated content worker |
| **Federated Learning & DP** | `src/tinsel_fl/` | Rasch difficulty calibration across schools, exact **zCDP** $(\varepsilon, \delta)$-DP composition (`record` & `learner` units), local fallback, paired downstream picking benchmarks, **School-in-a-Box** edge worker + coordinator HTTP API + Docker Compose (`deploy/fl/`) |
| **On-Device Edge AI** | `src/tinsel_fl/edge_ai/` | Compact 42K-param Causal Self-Attention Knowledge Tracing (`EdgeDKT`) trained in PyTorch on GPU → exported to ONNX FP32 → quantized to **INT8 (63.4 KB, 0.149 ms p50 CPU latency, 0.7776 ROC-AUC)** |

See [`docs/benchmarks.md`](docs/benchmarks.md) for the full portfolio & research benchmark summary.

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

Larger curricula live as TOML data files under [`curricula/`](curricula/README.md).
Tinsel Independent's NERDC-aligned Mathematics runs from JSS1 to SS3 (214
concepts, 3,434 questions, draft). Every class has 10 worked examples and 16
questions per concept, easiest first. Each class is its own bundle and pulls in
the classes before it, so loading SS3 loads all six:

```powershell
python -m tinsel_edu.seed --institution tinsel_independent --curriculum curricula/nerdc/sss3-mathematics
```

[`curricula/ROADMAP.md`](curricula/ROADMAP.md) tracks every subject bundle from
JSS1 to SSS3.

Topics and concepts keep the curriculum's teaching order (class, then topic file,
then the order inside the file); lists and first recommendations follow it.
Databases seeded before this order existed still work and list alphabetically;
to get the teaching order, delete the institution's `.db` file and seed again
(this also deletes its learners' answers).

Short answers are compared after trimming spaces, normalizing superscripts (`2³` ↔ `2^3`), and ignoring case. Plain numbers also match by value (`28800`, `28,800`, `₦28,800`, `-₦500`, `28800.00`), while fixed-width codes like 3-figure bearings (`090`) and 5-bit binary codes (`00111`) preserve leading zeros. When a question prompt asks for a specific unit (`in metres`, `in degrees`, `in cm²`, `in naira`, etc.), answers carrying that matching unit (`52 m`, `89°`, `14 cm²`) are accepted while mismatched units (`52 cm` for `in metres`) are rejected. Fractions and expressions still match their canonical form (`2/4` is not accepted for `1/2`).

## Run the API locally

Every request (except `/health` and `/ready`) must come from a signed-in caller.
For local work, use development sign-in, where the caller names themselves in a
header. Never enable it on a server anyone else can reach.

```powershell
$env:TINSEL_AUTH_MODE = "development"
python -m tinsel_edu.seed --institution tinsel_independent --curriculum curricula/nerdc/sss3-mathematics   # optional: all of Maths, JSS1 to SS3
python -m uvicorn tinsel_api.main:app --app-dir apps/api --reload
```

Then send `X-Tinsel-Dev-User: ada` with each request. On first sign-in, `ada`
gets an account (whose ID is `ada` in development mode) and an active student
membership in Tinsel Independent, so `/api/v1/learners/ada/next-activity` works
straight away.

### Sign-in with Clerk

The default mode is `clerk`. The login screens are hosted by Clerk (free tier);
the API only checks Clerk session tokens and never stores passwords.

| Variable | Purpose |
|---|---|
| `TINSEL_AUTH_MODE` | `clerk` (default) or `development` |
| `TINSEL_CLERK_ISSUER` | Your Clerk instance URL, e.g. `https://your-app.clerk.accounts.dev`. Without it every request is refused (fails closed). |
| `TINSEL_CLERK_JWT_KEY` | Optional PEM public key of the Clerk instance (Clerk dashboard, API keys). When set, tokens are checked with it and Clerk's key endpoint is never called (needed on PythonAnywhere's free plan) |
| `TINSEL_CLERK_AUTHORIZED_PARTIES` | Optional comma-separated list of web origins allowed to use tokens, e.g. `http://localhost:5173` |

The client sends `Authorization: Bearer <Clerk session token>`. Keys are fetched
from `<issuer>/.well-known/jwks.json` and cached. Keep Clerk secret keys out of
git; the API needs none.

### Choosing an institution

A request acts for Tinsel Independent unless it sends
`X-Tinsel-Institution: <school id>`. The header is only a choice between the
caller's own memberships: if the directory does not hold an active membership for
that school, the request gets 403. A learner can only read and write their own
learning record (`learner_id` must be their account ID).

Open `http://127.0.0.1:8000/docs` for the interactive API documentation.

## Run the student web app

The student web app lives in `apps/web` (React, TypeScript, Vite). See
[apps/web/README.md](apps/web/README.md). To let a web app on another origin
call the API, set `TINSEL_CORS_ORIGINS` to a comma-separated list of origins;
by default no cross-origin access is allowed.

### Current API routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Process liveness |
| GET | `/ready` | Platform directory readiness |
| GET | `/api/v1/fields` | List academic fields |
| GET | `/api/v1/subjects` | List subjects |
| GET | `/api/v1/subjects/{subject_id}/topics` | List a subject's topics |
| GET | `/api/v1/topics/{topic_id}/concepts` | List a topic's concepts |
| GET | `/api/v1/concepts/{concept_id}/content` | A concept's lesson, then its worked examples |
| GET | `/api/v1/learners/{learner_id}/progress` | Get learner progress |
| GET | `/api/v1/learners/{learner_id}/mastery-history` | The learner's mastery bands at weekly points (up to 8) |
| GET | `/api/v1/learners/{learner_id}/performance-trend` | Get learner performance trend |
| GET | `/api/v1/learners/{learner_id}/recommendations` | Recommend a concept (optional `field_id` keeps to one subject) |
| GET | `/api/v1/learners/{learner_id}/next-question` | Select the next question |
| GET | `/api/v1/learners/{learner_id}/next-activity` | Next lesson, worked example or question on a learning path |
| POST | `/api/v1/learners/{learner_id}/content/{content_id}/complete` | Record a completed lesson or worked example |
| POST | `/api/v1/learners/{learner_id}/answers` | Grade and save an answer |
| GET | `/api/v1/learners/{learner_id}/mastery-map` | Every concept with the learner's mastery band |
| GET | `/api/v1/me` | The signed-in account and its memberships |
| GET | `/api/v1/schools` | Onboarded schools a learner can ask to join |
| POST | `/api/v1/schools/apply` | Apply to onboard a school (applicant becomes its admin) |
| POST | `/api/v1/schools/{id}/approve` | Approve a school (Tinsel admin) |
| POST | `/api/v1/schools/{id}/join-requests` | Ask to join a school as a student (optional `class_level`) |
| GET | `/api/v1/schools/{id}/join-requests` | Pending requests (teacher, school admin) |
| POST | `/api/v1/schools/{id}/join-requests/{membership_id}` | Approve or reject a request |
| POST | `/api/v1/me/memberships/{membership_id}/class` | Choose your class (at once in Tinsel Independent; a request in a school) |
| GET | `/api/v1/schools/{id}/students` | Students and join requests with their classes (teacher, school admin) |
| POST | `/api/v1/schools/{id}/students/{membership_id}/class-request` | Confirm or decline a requested class |
| POST | `/api/v1/schools/{id}/students/{membership_id}/class` | Set a student's class |
| POST | `/api/v1/invite-codes` | Issue an invite code for the current school |
| POST | `/api/v1/me/invite-codes/redeem` | Join a school with an invite code |
| GET | `/api/v1/teaching/scope` | Your staff role here and the classes you can see |
| GET | `/api/v1/teaching/classes` | Your classes with band totals (teacher: linked classes; school admin: all) |
| GET | `/api/v1/teaching/classes/{class_level}` | Students by concept as bands, hardest concepts, foundations to revisit |
| GET | `/api/v1/teaching/students/{membership_id}` | One student's bands, next step and recent answers |
| GET | `/api/v1/school/overview` | Counts for the current school (school admin) |
| GET | `/api/v1/school/staff` | Teachers and school admins, with teachers' classes (school admin) |
| POST | `/api/v1/school/staff/{membership_id}/classes` | Link a teacher to classes (school admin) |
| GET | `/api/v1/school/invite-codes` | Codes that still work (school admin) |
| POST | `/api/v1/school/invite-codes/{code}/revoke` | Stop a code working (school admin) |
| POST | `/api/v1/school/students/{membership_id}/suspend` | Suspend a student (school admin: anyone; teacher: their classes) |
| POST | `/api/v1/school/students/{membership_id}/reinstate` | Lift a suspension (only a school admin lifts a school admin's) |
| GET | `/api/v1/platform/institutions` | Every institution with member counts (Tinsel admin) |
| POST | `/api/v1/platform/institutions/{id}/status` | Approve, suspend or reinstate a school (Tinsel admin) |

## Teacher, school admin and Tinsel admin portals

Teachers see only the classes a school admin links them to; school admins see
every class in their school. Both see mastery as bands, never numbers, and only
for the school they are acting for. Tinsel admins see member counts per school
and can approve, suspend or reinstate schools; they do not see learning records.

A simulated demo school fills these screens with data (invented names, answers
written through the real mastery estimator):

```
python -m tinsel_edu.demo_school seed                                   # safe to run again
python -m tinsel_edu.demo_school accounts                               # who has signed in
python -m tinsel_edu.demo_school grant --email you@example.com --role school_admin
python -m tinsel_edu.demo_school grant --email you+teacher@example.com --role teacher --classes jss1,jss2
python -m tinsel_edu.demo_school grant --email you@example.com --role platform_admin
```

`grant` needs the person to have signed in once. Teachers can also join with a
teacher invite code from the School admin page.

## Institution isolation and security status

Each institution has a separate SQLite database file. A central directory
(`data/directory.db`) records schools, accounts, memberships and invite codes, and
holds no learning data. Each request is identified (Clerk token, or the
development header), and its institution comes from the caller's active
membership, never from an ID the client sends on its own.

This is still a prototype. POST requests are rate limited in memory, per signed-in account
(`TINSEL_RATE_LIMIT_PER_MINUTE`, default 120; 30 for school applications and invite
codes), which suits the single-process tester server only.

Each school's database keeps an audit log of who viewed or changed a student's
record, and a student's data can be deleted from one school or everywhere (see
`docs/student-records.md`). Before real students use it, see
`docs/development-status.md`.

## Federated Learning, School-in-a-Box & On-Device Edge AI

`src/tinsel_fl` is a modular layer on top of `tinsel_edu` (the live product API never imports it). **All of it has only run on simulated schools and learners**; nothing here touches real learner data.

### 1. Federated Difficulty Calibration & $(\varepsilon, \delta)$-DP ([`docs/federated-learning.md`](docs/federated-learning.md))

```powershell
# Downstream adaptive question-picking benchmark (paired fresh cohort, local fallback)
python -m tinsel_fl.experiment --seeds 3 --downstream

# Learner-level (epsilon, delta)-DP sweep with zCDP composition
python -m tinsel_fl.experiment --seeds 3 --dp-sweep --downstream
```

- Without privacy noise, federated calibration cuts adaptive picking error (`mean |target d - true d|`) by **13–21%** against authored labels across the 8 simulated schools (`0.230 → 0.201` for 25 learners, `0.200 → 0.164` for 600), close to centralised pooling, without sharing raw answers.
- With a sound learner-level DP guarantee, every budget tested (ε = 0.5 to 8) currently makes difficulties **worse** than authored labels. Private calibration needs more work (secure aggregation, fewer rounds) before it is useful; see the docs.

### 2. School-in-a-Box Edge Sync (`deploy/fl/`)

Each simulated school container mounts only its own SQLite database read-only and syncs only clipped, DP-noised per-question `(gradient, curvature, answers)` aggregates over HTTP to the coordinator. Each school has its own token and refuses a coordinator that asks for weaker privacy than its policy allows:

```powershell
python deploy/fl/seed_demo.py
docker compose -f deploy/fl/docker-compose.fl.yml up --build -d coordinator
docker compose -f deploy/fl/docker-compose.fl.yml up edge-school-a edge-school-b edge-school-c
docker compose -f deploy/fl/docker-compose.fl.yml down
```

### 3. On-Device Edge AI: PyTorch → Quantized ONNX INT8 ([`docs/edge-ai.md`](docs/edge-ai.md))

A compact 1-layer Causal Self-Attention Knowledge Tracing model (`EdgeDKT`, 42,177 parameters) trained on simulated learners on an NVIDIA RTX A2000 (4 GB VRAM) in **3.17s**, exported to ONNX FP32, and dynamically quantized to INT8. It is a prototype: not yet compared with the current mastery estimator, and not connected to the product.

| Runtime | Size (KB) | p50 (ms) | p95 (ms) | ROC-AUC | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| PyTorch FP32 (CPU) | 170.9 | 0.677 | 0.777 | 0.7775 | 70.95% |
| ONNX Runtime FP32 (CPU) | 173.5 | 0.149 | 0.167 | 0.7775 | 70.95% |
| **ONNX Runtime INT8 (CPU)** | **63.4 (2.74× smaller)** | **0.149** | **0.172** | **0.7776** | **70.78%** |

Full methodology and reproduction steps live in [`docs/benchmarks.md`](docs/benchmarks.md).
