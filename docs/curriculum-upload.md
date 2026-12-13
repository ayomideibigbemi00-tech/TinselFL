# Curriculum upload

Status: **all 3 stages built**: reading and splitting; upload, correction
and confirmation by a school admin; reuse of Tinsel's own topics and a
generation worker for the rest (Mathematics only).

A school admin uploads the school's scheme of work. Tinsel splits it into
class, subject, term, week and topic. The admin confirms the split, Tinsel
reuses the content it already has for matching topics and generates the rest,
and everything is stored in that school's own database.

## Stages

1. **Read and split** (`src/tinsel_edu/scheme_import/`, built).
2. **Upload and confirm** (built, see below).
3. **Reuse and generate** (built, see below). E chose GitHub Actions on a
   schedule (every 30 minutes) plus a "Run now" button for Tinsel admins.

## What stage 1 does

```
.docx / text PDF / pasted text
        │  extract.py: text lines; table rows as "cell | cell | cell"
        ▼
split.py: headings set class, subject and term for what follows
        │  weeks from "Week 3:" lines or a Week column; exam and break
        │  weeks kept apart from topics; every problem becomes an Issue
        ▼
reference.py: fill in missing classes by comparing topics with Tinsel's
              NERDC classes; question labels that look wrong; match topics
              to Tinsel's existing topics for reuse
```

No model is used, so this is instant and free, and the same file always gives
the same split.

```python
from tinsel_edu.scheme_import import default_reference, match_topics, read_scheme

reference = default_reference()  # Tinsel's NERDC bundles
extracted, split = read_scheme(data, "scheme.docx", reference)
split.sections  # class_level, class_source, subject, term, topics, breaks
split.issues  # must_fix / check / note, each in plain words
split.skipped  # lines that fit nowhere (titles, introductions, links)
split.can_confirm  # False while any must_fix issue is open
match_topics(split, reference)  # scheme topic -> Tinsel topic to reuse
```

### Formats

| Upload | Supported | Notes |
| --- | --- | --- |
| Word (.docx) | Yes | Paragraphs, line breaks, tabs and tables (also nested). |
| PDF with text | Yes | Layout mode keeps table columns apart. Needs `pypdf`. |
| Pasted text | Yes | Tabs from a copied web or Word table become cells. |
| Old Word (.doc) | No | The admin is asked to save it as .docx. |
| Scanned PDF, photos | No | Detected and explained. OCR is a later stage. |
| Excel | No | Not seen in the schemes checked so far. |

Limits: 10 MB per file, 300 PDF pages. Word files that declare a DOCTYPE are
refused (it blocks XML entity attacks); nothing in a file is executed.

### Labels it understands

Checked against real published Nigerian schemes, which spell the same thing
many ways, sometimes in one document:

- Classes: `JSS 1`, `JSS1`, `JSSI`, `J.S.S. 1`, `JS 1`, `Junior Secondary
  School One`, `Basic 7`–`Basic 9`, `SS 1`, `SSS1`, `S.S.S. II`, `Senior
  Secondary 3`, `Year 7`–`Year 12`, `Grade 7`–`Grade 12`. Primary and nursery
  classes are skipped with a note. A range (`JSS 1–3`) is a title, not a class.
- Terms: `FIRST TERM`, `1ST TERM`, `Term 2`, `Term Two`, `TERM III`, the
  typo `SECOND TERN`, and `Autumn`/`Spring`/`Summer` terms.
- Weeks: `Week 1:`, `WK 3`, `Weeks 3-4`, `11– 13`, or a Week column.
- No-teaching weeks: revision, exams, mid-term break, closing, C.A. tests.
- Subjects: about 50, with their common short forms (`Maths`, `C.R.S.`,
  `PHE`, `Agric`, `CCA`) and the 2025 trade subjects. An unknown subject is
  kept and flagged. Headings like `SCHEME OF WORK FOR X JSS 2` or
  `JSS1 X FIRST TERM` name a subject even when Tinsel doesn't know it.

### How mistakes are caught

| Issue | Level | Meaning |
| --- | --- | --- |
| `no_class` | must fix | No class in the scheme, and no safe guess. |
| `no_subject` | must fix | Topics under a class with no subject heading. |
| `nothing_found` | must fix | No classes, subjects or topics at all. |
| `class_guessed` | check | Class filled in from the topics. |
| `class_mismatch` | check | Labelled class, but the topics look like another class. |
| `unknown_subject` | check | A subject name Tinsel doesn't know. |
| `duplicate_section` | check | The same class, subject and term twice. |
| `weeks_out_of_order` | check | Weeks go backwards. |
| `too_many_weeks` | check | More than 14 teaching weeks: terms may have run together. |
| `outside_terms` | check | Topics outside any term where the subject has terms. |
| `file_note` | check | Some PDF pages had no text (possibly scanned). |
| `weeks_missing` | note | A week number has no entry. |
| `primary_class` | note | A primary or nursery part was skipped. |

Skipped lines are listed, so nothing disappears silently.

### Guessing a class

When "FIRST TERM" starts again with no class named, a new block begins. Its
class is guessed by TF-IDF cosine similarity between the block's topics and
each class's topics in Tinsel's NERDC bundles. A guess is made only with at
least 3 topics, a score of at least 0.12, and a lead of 1.25 times over the
next class; otherwise the admin chooses. Only Mathematics has a reference
today, so other subjects with no class label always ask. Each new subject
bundle adds a reference for free.

## What stage 2 does

- **API** (`apps/api/tinsel_api/curriculum_uploads.py`). School admins
  upload, correct and confirm; teachers can only list and read confirmed
  uploads (drafts are 404 to them); students get 403. The school is the
  caller's active membership, never a school named in the request:
  - `POST /api/v1/school/curriculum/uploads`: `{filename, content_base64}`
    for a file or `{text}` for pasted text, plus `training_allowed`. Reads
    and splits at once (no model) and returns the split.
  - `GET /api/v1/school/curriculum/uploads` and `.../uploads/{id}`.
  - `POST .../uploads/{id}/edits`: `{edits: [{section, class_level, subject,
    term, drop, drop_topics, rename_topics}]}`. Section numbers refer to the
    split before the request. Every section's issues are worked out again
    afterwards (`reference.review`), so a fixed problem disappears and a new
    duplicate shows up.
  - `POST .../uploads/{id}/confirm`: refused (409) while anything is marked
    "must fix". A confirmed upload can't change; upload again instead.
  - Each topic carries `reuse_topic_id`/`reuse_topic_name` when Tinsel's own
    NERDC topic matches it (stage 3 will reuse those instead of generating).
- **Storage**: table `scheme_uploads` in the school's own database
  (`tinsel_edu.scheme_uploads`): extracted text lines, the split as JSON,
  who uploaded and confirmed, and the training opt-in (off unless ticked).
  The file itself is not kept. Older school databases get the table
  automatically (`CREATE TABLE IF NOT EXISTS`).
- **Web app**: School admin > Curriculum (`/school-admin/curriculum`);
  teachers reach a read-only view from their Classes page. Upload
  a file or paste text, then check the split: one card per class, subject and
  term, open when it has something to fix or check, with class, term and
  subject controls and Remove for sections and topics. Confirm is enabled
  once nothing is marked "must fix".

## What stage 3 does

```
confirm ──> plan_upload (school_content.py), at once, no model:
              matching Tinsel topic ─> copied into the school (with the
                                       prerequisite chain behind it)  reused
              other Mathematics    ─> content job                    queued
              other subjects       ─>                                unsupported
                (queued when a Tinsel admin switches the subject on:
                 python -m tinsel_edu.scheme_library queue --subject KEY)
worker (GitHub Actions every 30 min, or "Run now", or a PC with Ollama):
   claim ─> outline ─> draft ─> code checks ─> second-model review ─> send back
server: loads the topic with the seed's own loader inside a copy of Tinsel's
        bundles (Maths) or a bundle of its own (other subjects: multiple
        choice and true/false only), checking answers, standards and
        prerequisites, then copies it into the school ─> done
```

- **Jobs** (`tinsel_edu.content_jobs`, table `content_jobs` in the school's
  own database): one per topic of a confirmed upload. A job whose models are
  unreachable or whose free allowance is used up goes back to the queue
  without using an attempt; a job whose content fails the checks 3 times is
  `failed` until a Tinsel admin queues it again; a run that dies is noticed
  after 3 hours and queued again. Re-uploading the same topic reuses written
  content and replaces waiting requests (`superseded`).
- **Training data**: every draft, check result and review decision the
  worker made is stored with the job (`content_job_logs`), marked with the
  upload's training opt-in.
- **IDs**: everything a job writes starts with `<class>_x<8 characters of the
  job id>_`, and the server refuses any other ID, so generated content can
  never replace Tinsel's topics or another job's.
- **Worker API** (`apps/api/tinsel_api/content_worker.py`): `POST
  /api/v1/worker/jobs/claim`, `.../{job}/complete`, `.../{job}/fail`, with
  `Authorization: Bearer $TINSEL_WORKER_TOKEN` (at least 32 characters; no
  token on the server means no worker).
- **Tinsel admin** (`/platform`): counts per school, **Run now** (starts the
  GitHub workflow through GitHub's API; needs `TINSEL_GITHUB_TOKEN`), and
  **Try failed topics again**. School admins and teachers see each topic's
  state on the Curriculum page.
- **Known limits**: Mathematics only. Multiple-choice and true/false answers
  checked by a claim are verified by the worker's checks, not again on the
  server (only numeric `check` expressions travel in the topic file).

## Tinsel Independent's own schemes

`curricula/schemes/` holds one scheme of work per subject per class (JSS1 to
SS3, 105 files) in the same plain-text layout, so Tinsel Independent's
curriculum goes through this upload like any school's. See
[curricula/schemes/README.md](../curricula/schemes/README.md).

To load them, run from the repository folder (where the server keeps
`data/`):

```
python -m tinsel_edu.scheme_library import --skip-subject mathematics
```

Each file is read, split, confirmed (by "tinsel", training use allowed) and
planned exactly as a school admin's upload would be. Running it again only
adds files that are new; nothing is copied twice. `--dry-run` checks the
files and changes nothing; `--institution` picks another institution.

Why `--skip-subject mathematics`: Tinsel Independent already has the full,
hand-checked NERDC Mathematics bundles. The topic matcher links only about
two thirds of the Mathematics scheme topics to them (91 of 136; short scheme
lines score low against whole Tinsel topics), so importing Mathematics would
queue about 45 topics, most of which Tinsel already teaches, and the worker
would write duplicates. Matching at concept level was tried and rejected for
now: it also linked wrong pairs (constructions to angles on a line, grouped
data to JSS1 averages).

The other 99 subjects are imported and their topics wait ("not possible
yet") until Tinsel can check content in those subjects. The generation worker
serves Tinsel Independent as well as schools.

## Free-tier limits (checked 12 December 2026)

- Reading and splitting cost nothing and run on the API server.
- Generation uses Cloudflare Workers AI's free 10,000 neurons a day: about
  1,000 to draft and 1,100 to 1,300 to review a four-concept topic, so about
  4 new topics a day. Reused NERDC topics cost nothing.
- PythonAnywhere's free plan has one web worker and, for accounts made after
  15 January 2026, no scheduled tasks, so generation cannot run on the API
  server without freezing it. Its allowlist does include `api.cloudflare.com`.
- New lessons and questions are maths only: other subjects need different
  checks before their content can be generated.

## Testing

`tests/scheme_import/` holds the label, extraction, split and reference
tests. The fixtures copy the layouts of real public schemes (a state page
covering JSS1 to JSS3, a "unified" page with Week | Topic | Content tables
and English strand columns, a PDF table, unlabelled classes, a British "Year"
school) in Tinsel's own words; no scheme text is copied.
`tests/scheme_import/make_pdf_fixture.py` rebuilds the PDF fixture.
