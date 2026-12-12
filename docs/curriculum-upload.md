# Curriculum upload

Status: **stage 1 of 3 built** (reading and splitting). Nothing is uploaded
through the API or the web app yet, and nothing is written to any database.

A school admin uploads the school's scheme of work. Tinsel splits it into
class, subject, term, week and topic. The admin confirms the split, Tinsel
reuses the content it already has for matching topics and generates the rest,
and everything is stored in that school's own database.

## Stages

1. **Read and split** (`src/tinsel_edu/scheme_import/`, this stage).
2. **Upload and confirm** (planned). An upload endpoint for school admins
   (institution from the caller's active membership, never from the request),
   a screen showing the split with its flags, corrections (class, subject,
   term, rename, drop), and Confirm. The confirmed outline goes into the
   school's own database only. The training-data opt-in is a tickbox on the
   upload, off unless ticked.
3. **Reuse and generate** (planned). Topics that match Tinsel's NERDC content
   reuse it. The rest go through `tools/generate` (outline, then lessons,
   worked examples and questions, code checks and the review model). Where
   that runs is E's decision: GitHub Actions on a schedule (recommended),
   E's PC, or PythonAnywhere in small steps.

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
