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
The student and school web app is a separate application (`apps/web`, last section).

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
learning content, content completions, responses, interactions, question reports,
curriculum uploads, lesson notes and the school's audit log.

`learning_content` holds teaching material per concept: `lesson` and
`worked_example` rows, ordered by `position` within each kind. A concept's lessons
are always returned before its worked examples, so a lesson is followed by
examples of the same concept. `python -m tinsel_edu.seed` loads a demo curriculum
(simulated data standing in for a school's uploaded curriculum) into an empty
database. With `--curriculum <dir>` it loads a curriculum bundle from TOML data
files instead (`tinsel_edu.curriculum_files`, format in `curricula/README.md`).
The loader rejects duplicate IDs, unknown references, prerequisite cycles,
concepts without a lesson, worked example or question, and numeric answers that
do not match their `check` expression.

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

The institution is resolved per request from the signed-in caller's active
membership (section 3). The API never trusts an institution ID on its own.

## 3. Accounts, sign-in and institution isolation

Each institution's records live in a separate database file. Who a caller is and
which institutions they belong to live in a separate central directory.

**Identity (Clerk, hosted).** Clerk runs sign-up, login, password resets and
email verification on its free tier. The API verifies Clerk session tokens
itself (RS256 against the instance's JWKS, checking `exp`, `nbf`, `iss`, and
`azp` when configured), so it stores no passwords and calls Clerk on no request.
`TINSEL_AUTH_MODE=development` swaps in a header-named user for local work and
tests. Without `TINSEL_CLERK_ISSUER`, clerk mode refuses every request.

**Directory (`src/tinsel_edu/directory.py`, `data/directory.db`).**

| Table | Holds |
|---|---|
| `institutions` | schools (`pending`, `active`, `suspended`) and the built-in `tinsel_independent` |
| `accounts` | one per login-provider user, plus the Tinsel admin flag |
| `memberships` | account, institution, role (`student`, `teacher`, `school_admin`), status (`pending`, `active`, `rejected`, `suspended`); who suspended a student, in which role, and when |
| `invite_codes` | school codes for students or teachers, with expiry and use limits |
| `teacher_classes` | the classes each teacher teaches, and so whose records they see |
| `student_deletions` | whose data was deleted and when (opaque IDs), so a restored backup can delete them again |

No learning data is stored in the directory.

**Request flow.** Verify the caller, find or create their account, then take the
institution from `X-Tinsel-Institution` (default Tinsel Independent) only if
the caller holds an active membership in that active institution; otherwise 403.
Learner routes also require `learner_id` to be the caller's own account ID.

**Defaults chosen for the prototype** (each can be changed):

- Every new account gets an active student membership in Tinsel Independent and
  can start learning immediately.
- Schools are onboarded first: a school applies, a Tinsel admin approves, and the
  applicant becomes its school admin.
- Joining a school: invite codes are the main route (teachers issue student
  codes, school admins issue student or teacher codes); a join request that a
  teacher or school admin approves is the fallback.
- While a request is pending, the learner keeps learning in Tinsel Independent.
- Progress is kept per institution. Independent progress is not copied into a
  school when a learner joins.
- Schools can suspend a student: school admins any student, teachers students in
  the classes they teach (by confirmed class, else the class asked for). Only a
  school admin can lift a school admin's suspension. A suspended student loses
  the school's space but keeps Tinsel Independent; nothing is deleted, and
  reinstating restores the same membership and class. Tinsel admins do not
  suspend individual students. Older directories are upgraded in place on
  start-up (the memberships table is rebuilt to allow the new status).
- Tinsel admins are flagged with a script (`Directory.make_platform_admin`).
  Their page (`/platform`) shows counts per school, never learning records.
- A school admin can delete a student's data from their school, and Tinsel can
  delete a student's whole account from the server's command line. Each school's
  database keeps an audit log of who viewed or changed a student's record. Both
  are described in `docs/student-records.md`.

**Not done yet.** Data export; deleting an account from inside the app (it is a
command on the server); a rate limit that works across several server processes
(today's is in memory, per account); versioned directory migrations.

**Age and consent.** Tinsel is used through schools and its students are under
18. The product decision (December 2026) is that Tinsel has no parental-consent
step. How the Nigeria Data Protection Act 2023 applies to a school's use of it
has not had a legal review.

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
| GET | `/api/v1/learners/{learner_id}/mastery-history` | Mastery bands at weekly points (up to 8), replayed from saved answers |
| GET | `/api/v1/learners/{learner_id}/performance-trend` | Learner performance trend |
| GET | `/api/v1/learners/{learner_id}/recommendations` | Next concept recommendation |
| GET | `/api/v1/learners/{learner_id}/next-question` | Adaptive next question |
| GET | `/api/v1/learners/{learner_id}/next-activity` | Next lesson, example or question (`path`, optional `concept_id`) |
| POST | `/api/v1/learners/{learner_id}/content/{content_id}/complete` | Record a completed lesson or example |
| POST | `/api/v1/learners/{learner_id}/answers` | Grade and persist an answer |
| GET | `/api/v1/school/activity` | The school's audit log (school admins) |
| POST | `/api/v1/school/students/{membership_id}/delete-data` | Delete a student's data from the school (school admins) |

This lists the learning routes and the student-record routes. The teacher,
school admin, Tinsel admin, curriculum, lesson-note, question-report, content
worker and backup routes are in the API's own reference at `/docs`.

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

1. Keep concepts that still have questions open to the learner (see section 6).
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

**Classes** (`class_levels.py`). A learner chooses their class (JSS1 to SS3);
subjects record the class they are taught in. With a class, recommendations
start there instead of at JSS1, and the thresholds above are unchanged:

- The pool is the learner's class, plus earlier-class concepts on the class's
  own prerequisite chains: those the learner has practised, and the
  prerequisites of any pool concept they are struggling with (at least 3
  answers and mastery below 0.40). Practice on an earlier concept that the
  class does not build on (a JSS1 topic tried by an SS2 learner) stays out of
  the pool, so it never replaces the class's own work.
- An earlier-class prerequisite the learner has never attempted is *presumed*
  met (`presumed_mastered` in `recommend_next_concept`), and not counted when
  ordering by prerequisite count. Once attempted, its real mastery counts.
  Prerequisites in the learner's own class are never presumed.
- Struggling withdraws the presumption for that concept's earlier-class
  prerequisites, so the learner is sent back one step at a time.
- Without a class, or when the class has no concepts in this institution, the
  whole curriculum is used exactly as before. If every question in the class's
  scope is answered, the whole curriculum is used, still presuming earlier
  classes.

In Tinsel Independent a chosen class applies at once. In a school it is a
request (`requested_class_level`) that a teacher or school admin confirms or
declines; approving a join request confirms the class sent with it. Until then
the learner is taught at the class they asked for.

**Adaptive questions** (`adaptive.py`): the target difficulty moves by +0.10
(accuracy of at least 80%) or -0.10 (at most 40%) over the last 5 attempts on the
concept, once there are at least 3, clamped to 0.1-0.9. The unanswered question
closest to the target is selected.

**Grading** (`grader.py`, `answer_units.py`): answers are trimmed,
whitespace-collapsed and compared without case; plain numbers match by value.
A typed (`short_answer`) answer is also read against the question's own words:

- **Units.** The unit the prompt asks for may follow the number: "12 m/s" is
  right for "in m/s", and "12 km/h" or "12 m" is wrong. If the prompt names no
  unit it is worked out from the quantity asked for (an area of a shape in cm is
  in cm²). An equal amount in another unit (1.2 km for 1200 m) is wrong.
- **Stated rounding.** "Correct to 1 decimal place" with the answer 23.4 also
  takes 23.38, which rounds to it, but not 23, 23.3 or 23.5.
- **No stated rounding.** If the working itself is approximate (π, √, sin, cos,
  tan, logs, compound interest), the stored answer rounded to at least three
  significant figures is right: 380 or 379.9 for 379.94. Exact sums stay exact:
  17 is wrong for 12.4 + 4.7.
- **Fractions** match as written if the prompt asks for a form ("a fraction in
  lowest terms"). Otherwise an equal fraction, mixed number or decimal (to two
  places or more) is right.
- **Questions about rounding** ("Round ...", "estimate ...", a bare sum "correct
  to 1 decimal place") need the exact rounded answer.

Multiple-choice and true/false answers get none of this. The rules read English
maths wording, so a prompt that never says what it wants falls back to the plain
number. `tests/test_grading_whole_bank.py` marks every typed question in the
curriculum with right answers, wrong units and wrong numbers. Answers already
marked are not re-marked.

## 6. Learning paths and the repeat rule

`learning_service.py` decides *what to do* on a concept; the recommender still
decides *which* concept. Completing a lesson or example is recorded in
`content_completions` and never counts as mastery evidence.

**Paths** (`learning_paths.py`) are data, so stages can be reordered or new paths
added without changing the selection code:

| Path | Stages |
| --- | --- |
| `lessons_first` (default) | lesson, worked examples, questions |
| `evaluation_first` | evaluation (10 questions, easiest to hardest), lesson and worked examples if any evaluation answer was wrong, questions |

A stage is skipped when it is done or has nothing to offer. When every stage is
done and no question is open, the learner reviews the concept's worked examples.

The evaluation is the learner's first 10 answers on the concept (fewer if it has
fewer questions), whenever and on whichever path they were given, so reading the
lesson first does not skip it. Its questions do not adapt: they are spread evenly
along the concept's questions ranked by difficulty, so the first is the easiest
and the last the hardest. A learner who answers every evaluation question
correctly goes straight on to practice questions. The next-activity response
reports `evaluation` progress (`total`, `answered`, `correct`, and `items`: each
evaluation answer's question, difficulty and whether it was right, never the
answer key) on this path. The web app labels every question Easy (< 0.4), Medium
(< 0.7) or Hard, and ends the evaluation with a results screen: score, results
per difficulty level, the concept's mastery band, strengths, questions missed,
unmastered prerequisites and what comes next.

**Learner choice.** A learner may pick any concept. If a direct prerequisite is
unattempted or below 0.70 mastery, the activity is still served, with a
`prerequisite_warning` listing those prerequisites, on either path.

**Repeat rule.** An answered question is closed to that learner. It reopens once
the learner has completed every worked example of its concept at or after their
latest answer to it. The learner-facing API enforces this (409 on a closed
question); `AssessmentService.submit_answer` still accepts deliberate retakes
unless called with `require_open=True`.

**No dead end.** If the recommender finds no eligible concept because
prerequisites are unmet, the learner is sent to the deepest unmastered
prerequisite (`source = "prerequisite_review"`). With its questions used up,
that means reviewing its worked examples, which reopens its questions.

## 7. Known gaps (audit, December 2026)

- Prerequisite cycles cannot be created through `ConceptRepository.add`
  (prerequisites must already exist and there is no update method), and the seed
  validates cycles, but raw SQL can still insert one.
- The default database directory is relative to the process working directory.
- New questions are not generated when a concept's questions run out; reviewing
  worked examples and reopening questions is the interim behaviour.

## 8. Development and quality checks

Supported Python version: 3.12 or newer.

Development dependencies include pytest, HTTPX (for FastAPI's test client), and Ruff.
FastAPI and Uvicorn are installed through the optional `api` extra.

```powershell
python -m pip install -e ".[dev,api]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

## 9. Planned development sequence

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

A first research simulation lives in `src/tinsel_fl`, a separate package that
the core engine and API never import. It compares question-difficulty
calibration on simulated schools; see `docs/federated-learning.md`.

## Student web app (`apps/web`)

A separate React and TypeScript app (Vite) that talks only to the API. It holds
no learning logic: it shows what the API decides. Sign-in goes through Clerk in
production and a name field in development mode; every request carries the
Clerk token (or development header) and, when the learner has picked a school,
`X-Tinsel-Institution`. Learners see mastery as bands (`/mastery-map`), never
as numbers; the bands use the recommender's thresholds. In development the web
app proxies `/api` to the API; a hosted web app needs `TINSEL_CORS_ORIGINS`.
