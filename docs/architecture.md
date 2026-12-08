# TinselFL-Edu Architecture

## 1. Product direction

Tinsel is an intelligent personalised-learning platform. It should be able to use
Tinsel's own curriculum or a school's supplied curriculum to build a complete
learning experience: structured content, assessments, learner mastery estimates,
personalised recommendations, adaptive questions, and progress reporting.

The first product experience is an individual student portal. The architecture
must support multiple institutions and institution-specific curricula from the
beginning, without a major rewrite.

The product identity remains Tinsel, using a blue-and-white visual system. The
student portal may take structural inspiration from established school portals,
but must remain distinctly Tinsel-branded.

## 2. Current implementation

The current repository contains a Python educational core and a FastAPI application.
There is no student-facing web frontend in this baseline.

### Educational core: `src/tinsel_edu/`

The core has no runtime dependencies and contains:

- Curriculum structures for academic fields, subjects, topics, and concepts.
- SQLite repositories for curriculum, questions, learner responses, and interactions.
- Assessment grading and atomic persistence of responses and interactions.
- Bayesian-style smoothed mastery estimation.
- Prerequisite-aware concept recommendation.
- Adaptive question selection.
- Learner progress reports and performance trends.

The core is accessed through service and repository boundaries rather than embedding
SQL or learning logic in API route handlers.

### Persistence

`Database` manages one SQLite database file per institution. The default development
directory is `data/institutions/`, and the default API institution is `tinsel_demo`.

Institution identifiers are validated before being used to construct database
filenames. Foreign-key enforcement is enabled on every SQLite connection. The schema
contains academic fields, subjects, topics, concepts, concept prerequisites, questions,
learning content, responses, and interactions.

`learning_content` holds teaching material per concept: `lesson` and
`worked_example` rows, ordered by `position` within each kind. A concept's lessons
are always returned before its worked examples, so a lesson is followed by
examples of the same concept. `python -m tinsel_edu.seed` loads a demo curriculum
(simulated data standing in for a school's uploaded curriculum) into an empty
database.

A learner response and its corresponding learning interaction are saved in one
transaction. If either write fails, both writes roll back.

### API: `apps/api/tinsel_api/`

The FastAPI application currently provides:

- Process liveness and database readiness checks.
- Curriculum discovery endpoints.
- Teaching content (lessons and worked examples) per concept.
- Learner progress and performance-trend endpoints.
- Concept recommendation and next-question endpoints.
- Answer submission.

Request and response schemas are defined separately in `schemas.py`. Public question
responses are constructed explicitly and never include the stored correct answer.

The institution is currently selected from the server-side
`TINSEL_INSTITUTION_ID` environment variable. The API does not accept a tenant ID
from the request body or URL.

## 3. Institution isolation and current security boundary

Each institution's records live in a separate database file. Repositories and
assessment services for a request are constructed against the database selected by
the server-side institution dependency. Assessment services reject repositories
that point to different database files or a mismatched institution identifier.

This provides a development foundation for institution data separation. It is not
yet a complete multi-tenant identity or authorisation system:

- One configured institution is selected per running API process.
- Learners are not authenticated.
- The API does not yet prove that a caller owns or is authorised to access a
  requested `learner_id`.
- Institution membership and authenticated tenant resolution are future work.

The API must not be exposed publicly or used with real learner data until
authentication, institution membership checks, learner-level authorisation, and
their isolation tests are implemented.

## 4. Current API routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Process liveness |
| GET | `/ready` | Database readiness |
| GET | `/api/v1/fields` | List academic fields |
| GET | `/api/v1/subjects` | List subjects |
| GET | `/api/v1/subjects/{subject_id}/topics` | List topics in a subject |
| GET | `/api/v1/topics/{topic_id}/concepts` | List concepts in a topic |
| GET | `/api/v1/concepts/{concept_id}/content` | Lesson, then worked examples, for a concept |
| GET | `/api/v1/learners/{learner_id}/progress` | Learner progress |
| GET | `/api/v1/learners/{learner_id}/performance-trend` | Learner performance trend |
| GET | `/api/v1/learners/{learner_id}/recommendations` | Next concept recommendation |
| GET | `/api/v1/learners/{learner_id}/next-question` | Adaptive next question |
| POST | `/api/v1/learners/{learner_id}/answers` | Grade and persist an answer |

## 5. Learning model reference

These values are implemented and tested. Change them only after evaluating an
alternative against the current behaviour.

**Mastery** (`mastery.py`), per learner and concept:

```
mastery = (weighted_correct + prior_strength * prior_mean)
          / (weighted_attempts + prior_strength)
```

A correct answer to a question of difficulty `d` adds weight `0.5 + d` to both
sums. An incorrect answer adds `1.5 - d` to `weighted_attempts` only. Hard
questions answered correctly and easy questions answered wrongly are the most
informative. Defaults: `prior_strength = 2.0`, `prior_mean = 0.5`.

**Recommendation** (`recommender.py`) uses only the learner's own interactions:

1. Keep concepts that still have unanswered questions.
2. Exclude concepts whose direct prerequisites are unattempted or below
   `PREREQUISITE_MASTERY_THRESHOLD` (0.70).
3. With no attempts, or every attempted concept at or above
   `STRONG_MASTERY_THRESHOLD` (0.70), choose the unattempted concept with the
   fewest direct and indirect prerequisites. Otherwise choose the attempted
   concept with the lowest mastery.
4. Target difficulty: 0.30 below `LOW_MASTERY_THRESHOLD` (0.40), 0.50 below
   0.70, otherwise 0.70.

When nothing qualifies, `NoEligibleConceptError` reports the unmet
prerequisites. An invalid concept is never returned.

**Adaptive questions** (`adaptive.py`): the target difficulty moves by +0.10
(accuracy of at least 80%) or -0.10 (at most 40%) over the last 5 attempts on the
concept, once there are at least 3, clamped to 0.1-0.9. The unanswered question
closest to the target is selected.

**Grading** (`grader.py`): trimmed, whitespace-collapsed, case-insensitive exact
match.

## 6. Known gaps (audit, December 2026)

- A learner can become stuck: when a weak prerequisite has no unanswered
  questions left, the dependent concepts stay blocked and recommendations return
  409.
- Answers to already-answered questions are accepted and counted again.
- `ConceptRepository.add` does not reject prerequisite cycles; a cycle blocks every
  concept in it.
- The default database directory is relative to the process working directory.
- Lessons and worked examples are stored and served, but completion is not yet
  tracked and they are not yet part of the learner's activity sequence.

## 7. Development and quality checks

Supported Python version: 3.12 or newer.

Development dependencies include pytest, HTTPX (for FastAPI's test client), and Ruff.
FastAPI and Uvicorn are installed through the optional `api` extra.

```powershell
python -m pip install -e ".[dev,api]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

## 8. Planned development sequence

1. Finish hardening the learning API and its request/response contracts.
2. Strengthen institution isolation and establish authenticated, membership-based
   institution resolution and learner-level authorisation.
3. Build the Tinsel-branded student-facing interface and connect it to the API.
4. Add curriculum ingestion and transform uploaded curricula into structured
   learning content and assessments.
5. Simulate multiple institutions as federated clients.
6. Implement federated recommendation improvement, aggregation, and evaluation of
   privacy, security, and performance.

Federated learning is deliberately deferred until the non-federated product baseline
and institution boundaries are dependable. Raw learner data should remain local to
each institution; future federated coordination should exchange model updates or
aggregates rather than raw learner records.
