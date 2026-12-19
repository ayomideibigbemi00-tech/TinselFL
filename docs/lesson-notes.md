# Teachers' lesson notes

Status: **built** (reading, topic matching, using a note as the lesson, the
worker writing around a note, the teacher's page). Photos and handwritten
notes are **planned**, not built (see below).

Nigerian teachers already write a lesson note for every topic they teach.
Tinsel uses those notes **alongside** the school's curriculum (E's decision,
19 December 2026): a teacher uploads the note for a topic, it becomes that
topic's lesson, and Tinsel's AI writes only what is missing (worked examples
and questions). Topics with no note keep Tinsel's own or generated content.
Tinsel Independent is unchanged.

## How it works

```
note (.docx / text PDF / pasted text)
   │  tinsel_edu.lesson_notes.read_note: same reader as schemes of work;
   │  header lines (Subject, Class, Week, Topic, Sub-topic) are read and
   │  period details (Date, Duration, Instructional materials, References…)
   │  are left out of what learners see
   ▼
suggest_topics: the confirmed curriculum topics of the teacher's classes,
   best first (the note's own Class/Subject/Week lines, then TF-IDF over
   the note and the topic). The teacher confirms or picks another topic.
   ▼
use_note
   ├─ topic already has content (Tinsel's own, or written earlier):
   │     the note's paragraphs are shared out over the topic's concepts in
   │     teaching order (assign_paragraphs, no model); each concept that gets
   │     some shows the teacher's words as its lesson. Tinsel's lessons are
   │     hidden, never deleted; worked examples and questions stay.
   └─ topic not written yet (queued, waiting subject, or failed):
         the note goes into the topic's content job and the job is queued,
         for ANY subject. The worker makes the note the lesson and writes
         only worked examples and questions.
```

### The worker with a note (`tools/generate/worker.py`)

- The outline prompt sees the note (up to 8,000 characters) and is told to
  base the concepts on it, in its order.
- `teacher_lessons` shares the note out over the outline's concepts with the
  same `assign_paragraphs` (no model): the lessons are the teacher's words,
  copied by code, never written or reworded by a model.
- Mathematics: `generate_concept` starts from those lessons and asks only
  for worked examples and questions; the reviewer never touches lessons.
- Other subjects: `write_general_concept(fixed_lessons=…)`. Every question
  must quote a sentence of the lessons, so questions are grounded in the
  teacher's own note. The fact and fairness review and the blind answer
  check see the note only as what questions may quote; they cannot drop it.
- A concept the note doesn't cover gets lessons written as usual.

### What learners see

The note's stretch for a concept is cut into lesson cards of about 1,500
characters at paragraph (or sentence) breaks, titled "Your teacher's notes:
<concept>". The text is the teacher's, line breaks kept.

### Storage

All in the school's own database (`tinsel_edu.database`):

- `lesson_notes`: the note's text as paragraphs (not the file), what its
  header said, who uploaded it, its status (`draft`, `waiting`, `in_use`,
  `withdrawn`), the topic, and the training opt-in (off unless ticked).
- `lesson_note_content`: which lesson cards came from which note, and
  whether they are active. `LearningContentRepository` hides a withdrawn
  note's cards, and while a concept has an active note, its other lessons.
  Note cards sit at lesson positions from 10,000 so a content refresh never
  collides with them.

Older databases get both tables automatically (`CREATE TABLE IF NOT EXISTS`).

### Rules

- Teachers and school admins of the school may upload. A teacher may use a
  note only for topics of the classes they teach and sees only their own
  notes; a school admin sees and manages all. Students get 403.
- One active note per concept: a newer note for the same topic withdraws the
  older one, whoever wrote it.
- Withdrawing a note brings Tinsel's lessons back. A note the worker wrote a
  topic around can't be withdrawn (it is the topic's only lesson); a new note
  for the topic replaces it.
- A topic being written right now can't take a note (try again later).
- A waiting note follows its topic when a newer scheme upload replaces it.
- Teacher review of the generated examples and questions stays optional.

## API

Under `/api/v1/school/lesson-notes`, acting on the caller's own active
membership (never a school named in the request):

| Route | What it does |
| --- | --- |
| `POST ""` | `{filename, content_base64}` or `{text}`, plus `training_allowed`. Reads the note and returns it with topic suggestions. Nothing is used yet. |
| `GET ""` | The caller's notes (all notes for a school admin). |
| `GET /topics` | Confirmed curriculum topics the caller may add a note to. |
| `GET /{note_id}` | A note, its suggestions (if not in use) and its topic's concepts. |
| `POST /{note_id}/use` | `{job_id, concept_id?}`: use the note for a topic; `concept_id` puts the whole note on one concept. |
| `POST /{note_id}/withdraw` | Take the note back. |

Web app: Teacher > Lesson notes (`/teach/notes`), also linked from the
school admin page.

## Formats

| Note | Supported |
| --- | --- |
| Word (.docx), PDF with text, pasted text | Yes, up to 10 MB and about 30,000 characters (one topic). |
| Photos, scans, handwritten notes | **Planned.** Refused with advice: open the photo on the phone and use "copy text" (Google Lens on Android, Live Text on iPhone), then paste. |

Planned for photos: keep the image, read it with an open-weight vision model
in the worker (never on the API server, which has one web worker on the
free plan), and show the teacher the text to correct before it is used.

## Cost

A note saves the model the lessons and, for other subjects, gives every
question a source to quote. The examples, questions, review and blind check
still use the free Cloudflare allowance, so expect a few noted topics a day
on the free tier. This is an estimate; it will be measured on the first real
notes.

## Testing

`tests/test_lesson_notes.py` (reading, matching, sharing out, using and
withdrawing), `tests/api/test_lesson_notes_api.py`, the note tests in
`tests/test_generate_worker.py` and `tests/test_generate_general.py`, and
`apps/web/src/pages/portal/LessonNotesPage.test.tsx`.
