# TinselFL-Edu Development Status

_Last verified: 2026-12-23_

## Verified baseline

- Python: **1,886 passed, 1 skipped** (the optional Edge AI test, which needs
  PyTorch), on Python 3.13, Linux.
- Web app: **133 unit tests** and **10 browser end-to-end tests** (5 flows, on a
  phone and a desktop size) passed.
- `ruff check .` and `ruff format --check .`: clean.
- CI (`.github/workflows/ci.yml`) runs the Python tests and Ruff on Python 3.12
  and 3.14, the web app's type check, tests and build, and the end-to-end
  tests, for pushes to `main` and for pull requests.
- Questions are sent to learners without `correct_answer`; it is returned only
  after they have answered.

Known gaps from the December 2026 audit are listed in `docs/architecture.md`.

## What is built

**Learning engine** (`src/tinsel_edu`, plain Python and SQLite)

- Curriculum, questions, fresh-number question templates and grading. Typed
  answers may carry the unit the question asks for and sensible rounding; a
  wrong unit is wrong.
- Mastery estimation, prerequisite-aware recommendations, adaptive question
  selection, evaluations, progress, performance trends and week-by-week mastery bands.
- Lessons with worked examples, and two learning paths (lessons first,
  evaluation first).
- Mathematics for JSS1 to SS3, aligned to NERDC themes. It is AI-drafted and no
  maths teacher has reviewed it yet. No other subject is live.

**API** (`apps/api`, FastAPI): the learning, school, teaching, curriculum,
lesson-note, question-report, content-worker and backup endpoints.

**Web app** (`apps/web`, React)

- Students: sign-in, dashboard, choosing a concept, lessons, practice and
  evaluations, a progress page (mastery now and week by week), joining a
  school, reporting a question.
- Teachers: their classes, a report per class, a page per student, confirming
  classes and join requests, suspending students, reported questions, lesson
  notes.
- School admins: all of that for every class, plus staff and the classes they
  teach, invite codes, curriculum upload, the activity log, and deleting a
  student's data.
- Tinsel admins: schools and their status, content generation, errors, and
  Tinsel Independent's question reports.

**Live tester build:** the web app on Cloudflare Workers and the API on
PythonAnywhere, both on free plans (`docs/hosting.md`). It has not been load
tested, and sign-in uses a Clerk development instance (100 accounts at most).

## Current boundaries

- Sign-in through Clerk (or development mode), with the institution resolved
  from the caller's active membership in the central directory.
- Institution data is stored in separate SQLite database files.
- Learners see only their own record. Teachers see the classes a school admin
  linked them to, school admins their whole school, Tinsel admins no school's
  learning records.
- Student records (`docs/student-records.md`): every school has an audit log of
  who viewed or changed a student's record. A school admin can delete a
  student's data from the school; Tinsel can delete a whole account with a
  command on the server. Encrypted backups made before a deletion keep the data
  until they expire (about 12 months), and a restore deletes it again.
- Students are under 18 and use Tinsel through their school. By product
  decision there is no parental-consent step in Tinsel. How the Nigeria Data
  Protection Act 2023 applies has not had a legal review.
- Curriculum upload: reading and splitting a scheme of work into classes,
  and the school admin's upload, correction and confirm screen with storage
  in the school's own database, are built (see `docs/curriculum-upload.md`).
  A worker then writes the Maths topics Tinsel has no content for; topics in
  other subjects wait until a Tinsel admin queues them (see
  `docs/content-generation.md`).
- Teachers' lesson notes: a teacher uploads a typed note (Word, text PDF or
  pasted text) for a curriculum topic; it becomes the topic's lesson and the
  worker writes only the missing worked examples and questions (see
  `docs/lesson-notes.md`). Photos and handwritten notes are not read yet.
- Federated learning: simulation and prototype only (`src/tinsel_fl`, see
  `docs/federated-learning.md`). It compares question-difficulty calibration
  local-only, centralised and federated on simulated schools, with an
  optional learner-level differential-privacy mode, plus a School-in-a-Box
  coordinator and edge worker tested on simulated school databases and an
  Edge AI knowledge-tracing prototype (`docs/edge-ai.md`). With the privacy
  guarantee switched on, calibration is currently worse than authored labels.
  Use of real school data and secure aggregation are not built.
- Backups: nightly, encrypted per database, stored in a private GitHub
  repository, with a restore command (see `docs/backups.md`). Set up on the
  live server on 2026-12-23. Opening a real backup with the private key is
  still to be checked.
- Versioned database migrations have not yet been introduced. Older databases
  are upgraded in place on start (additive columns, one table rebuild), and
  each is copied aside first when a change is needed (`docs/backups.md`,
  "Copies before upgrades").

- Pilot readiness (December 2026): learners report a question as wrong,
  unclear or shown badly (`tinsel_edu.question_reports`, stored in the
  institution's database with a copy of what the learner saw). School staff
  read and close reports on **Reported questions** (teachers: their classes;
  the class is shown, never the learner); Tinsel admins see Tinsel
  Independent's reports only. Every signed-in page has a **Send feedback**
  link (`VITE_FEEDBACK_URL`, else an email). Browser end-to-end tests of the
  pilot's main student and teacher path run in CI (`apps/web/e2e`). The
  tester guide and an optional note for parents are in `docs/pilot/`.

## Before real students use it

- A maths teacher checks the lessons and questions.
- E confirms that a downloaded backup opens with the private key
  (`docs/backups.md`, step 6).

## Next development sequence

1. Done: accounts, sign-in, memberships and institution isolation.
2. Done: student web app, teacher, school admin and Tinsel admin screens,
   hosting, backups.
3. Done: curriculum upload, content generation, lesson notes.
4. Done: audit log and deletion of a student's data; fairer marking of typed
   answers.
5. Done: a fuller progress page (mastery week by week).
6. Next: a small pilot with real students (January 2027); versioned database
   migrations; data export.
7. Research: confirm the one-round privacy result, then test on public student
   data (`docs/federated-learning.md`).
