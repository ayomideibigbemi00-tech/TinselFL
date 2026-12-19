import { useCallback, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import type {
  ContentStatus,
  CurriculumTopic,
  LessonNote,
  LessonNoteStatus,
} from "../../api/types";
import { CLASS_LABEL } from "../../lib/classes";
import { readBase64 } from "../../lib/files";
import { dateLabel } from "../../lib/time";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { useLoad } from "./useLoad";

const MAX_FILE_BYTES = 10 * 1024 * 1024;

const NOTE_STATUS: Record<LessonNoteStatus, string> = {
  draft: "Not used yet",
  waiting: "Waiting for Tinsel",
  in_use: "Learners see it",
  withdrawn: "Withdrawn",
};

const TOPIC_STATUS: Record<ContentStatus, string> = {
  reused: "has Tinsel's lessons",
  done: "written for your school",
  queued: "waiting to be written",
  running: "being written now",
  failed: "not written yet",
  unsupported: "not written yet",
  superseded: "replaced by a newer upload",
};

/** What using a note for this topic does. */
function outcomeText(topic: CurriculumTopic): string {
  if (topic.content_status === "reused" || topic.content_status === "done") {
    return "Your note becomes this topic's lesson now. Its worked examples and questions stay.";
  }

  if (topic.content_status === "running") {
    return "Tinsel is writing this topic right now. Try again in an hour.";
  }

  return "Tinsel writes worked examples and questions to go with your note. Your note is the lesson.";
}

function topicLabel(topic: CurriculumTopic): string {
  const term = topic.term ? `, term ${topic.term}` : "";
  return `${topic.class_label || "No class"} ${topic.subject}${term}: ${topic.title}`;
}

function useStaff() {
  const learner = useLearner();
  return {
    ...learner,
    isStaff: isSchoolStaff(learner.role, learner.institutionId),
    isAdmin: learner.role === "school_admin",
  };
}

function NotStaff() {
  return (
    <main className="page page-narrow">
      <div className="page-head">
        <h1>Lesson notes</h1>
        <p className="muted">
          Switch to a school where you are a teacher or school admin to upload lesson
          notes.
        </p>
      </div>
    </main>
  );
}

function Eyebrow({ isAdmin }: { isAdmin: boolean }) {
  return (
    <p className="eyebrow">
      {isAdmin ? (
        <Link to="/school-admin">School admin</Link>
      ) : (
        <Link to="/teach">Teacher</Link>
      )}
    </p>
  );
}

/** Teachers and school admins: upload a lesson note and see earlier ones. */
export function LessonNotesPage() {
  const { api, isAdmin, isStaff, institutionId } = useStaff();
  const navigate = useNavigate();
  const loadNotes = useCallback(() => api.lessonNotes(), [api]);
  const notes = useLoad(loadNotes, isStaff);
  const [mode, setMode] = useState<"file" | "text">("file");
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [training, setTraining] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isStaff) {
    return <NotStaff />;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);

    if (mode === "file" && !file) {
      setError("Choose a file first.");
      return;
    }

    if (mode === "file" && file && file.size > MAX_FILE_BYTES) {
      setError("The file is larger than 10 MB. Upload one note per topic.");
      return;
    }

    if (mode === "text" && !text.trim()) {
      setError("Paste the lesson note first.");
      return;
    }

    setBusy(true);

    try {
      const note =
        mode === "file" && file
          ? await api.uploadLessonNote({
              filename: file.name,
              content_base64: await readBase64(file),
              training_allowed: training,
            })
          : await api.uploadLessonNote({ text, training_allowed: training });
      navigate(`/teach/notes/${note.note_id}`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "The upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page" key={institutionId}>
      <div className="page-head">
        <Eyebrow isAdmin={isAdmin} />
        <h1>Lesson notes</h1>
        <p className="muted">
          Upload the lesson note you already wrote for a topic. Tinsel finds the topic
          in your school's curriculum, shows your note to learners as the lesson, and
          adds worked examples and questions where they are missing.
        </p>
      </div>

      {(error || notes.error) && (
        <div className="notice notice-error" role="alert">
          {error ?? notes.error}
        </div>
      )}

      <section className="card" aria-labelledby="note-upload-heading">
        <h2 id="note-upload-heading">Upload a lesson note</h2>
        <p className="muted">
          One topic per note: a Word file (.docx), a PDF with real text, or pasted text.
          For a handwritten note or a photo, open the photo on your phone and use "copy
          text" (Google Lens on Android, Live Text on iPhone), then paste it here.
        </p>
        <div className="chip-row" role="group" aria-label="Upload a file or paste text">
          <button
            type="button"
            className="chip-toggle"
            aria-pressed={mode === "file"}
            onClick={() => setMode("file")}
          >
            File
          </button>
          <button
            type="button"
            className="chip-toggle"
            aria-pressed={mode === "text"}
            onClick={() => setMode("text")}
          >
            Paste text
          </button>
        </div>
        <form onSubmit={(event) => void submit(event)}>
          {mode === "file" ? (
            <label className="field">
              <span>Lesson note file</span>
              <input
                type="file"
                accept=".docx,.pdf,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </label>
          ) : (
            <label className="field">
              <span>Lesson note text</span>
              <textarea
                rows={10}
                value={text}
                onChange={(event) => setText(event.target.value)}
              />
            </label>
          )}
          <label className="field-inline">
            <input
              type="checkbox"
              checked={training}
              onChange={(event) => setTraining(event.target.checked)}
            />{" "}
            Tinsel may use this note to improve its own teaching model (never any
            student's data)
          </label>
          <p>
            <button className="button" disabled={busy}>
              {busy ? "Reading…" : "Upload note"}
            </button>
          </p>
        </form>
      </section>

      <section className="card" aria-labelledby="notes-heading">
        <h2 id="notes-heading">{isAdmin ? "Your school's notes" : "Your notes"}</h2>
        {notes.data === null && !notes.error && <p className="muted">Loading…</p>}
        {notes.data !== null && notes.data.length === 0 && (
          <p className="muted">No lesson notes yet.</p>
        )}
        {notes.data !== null && notes.data.length > 0 && (
          <ul className="concept-list">
            {notes.data.map((note) => (
              <li key={note.note_id} className="gap-row">
                <span className="concept-row-main">
                  <Link className="concept-row-name" to={`/teach/notes/${note.note_id}`}>
                    {note.title}
                  </Link>
                  <span className="muted">
                    {dateLabel(note.uploaded_at)}
                    {note.topic && ` · ${topicLabel(note.topic)}`}
                  </span>
                </span>
                <span className={note.status === "draft" ? "warn-tag" : "muted"}>
                  {NOTE_STATUS[note.status]}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}

/** One note: choose its topic, see where it is used, or withdraw it. */
export function LessonNotePage() {
  const { api, isAdmin, isStaff } = useStaff();
  const { noteId = "" } = useParams();
  const loadNote = useCallback(() => api.lessonNote(noteId), [api, noteId]);
  const loaded = useLoad(loadNote, isStaff);
  const [note, setNote] = useState<LessonNote | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isStaff) {
    return <NotStaff />;
  }

  const current = note ?? loaded.data;

  async function change(action: () => Promise<LessonNote>) {
    setBusy(true);
    setError(null);

    try {
      setNote(await action());
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  if (!current) {
    return (
      <main className="page">
        {loaded.error ? (
          <div className="notice notice-error" role="alert">
            {loaded.error}
          </div>
        ) : (
          <p className="muted">Loading…</p>
        )}
      </main>
    );
  }

  const found = [
    current.class_level && CLASS_LABEL[current.class_level],
    current.subject,
    current.week ? `week ${current.week}` : "",
  ].filter(Boolean);
  const choosing = current.status === "draft" || current.status === "withdrawn";
  const covered = current.concepts.filter((concept) => concept.note_lessons > 0);

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">
          <Link to="/teach/notes">Lesson notes</Link>
        </p>
        <h1>{current.title}</h1>
        <p className="muted">
          {current.filename || "Pasted text"} · uploaded {dateLabel(current.uploaded_at)}
          {found.length > 0 && ` · the note says ${found.join(", ")}`}
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {choosing ? (
        <ChooseTopic
          note={current}
          busy={busy}
          onUse={(jobId) => void change(() => api.useLessonNote(current.note_id, jobId))}
        />
      ) : (
        <section className="card" aria-labelledby="note-use-heading">
          <h2 id="note-use-heading">
            {current.status === "waiting"
              ? "Waiting for Tinsel"
              : "Learners see this note as the lesson"}
          </h2>
          {current.topic && <p>{topicLabel(current.topic)}</p>}
          <p className="muted">
            {current.status === "waiting" && current.topic?.content_status === "failed"
              ? "Tinsel couldn't write worked examples and questions for this topic yet. Tinsel staff can see it and try again; you can also withdraw the note."
              : current.status === "waiting"
              ? "Tinsel is writing worked examples and questions to go with your note. It usually takes less than a day; learners see the topic once it is ready."
              : covered.length > 0
                ? "Tinsel shared your note out over the topic's concepts, in your note's order. Concepts your note doesn't cover keep Tinsel's lessons."
                : "Tinsel wrote this topic's worked examples and questions around your note."}
          </p>
          {covered.length > 0 && (
            <ul className="concept-list">
              {current.concepts.map((concept) => (
                <li key={concept.concept_id} className="gap-row">
                  <span className="concept-row-name">{concept.name}</span>
                  <span className="muted">
                    {concept.note_lessons > 0
                      ? `Your note (${concept.note_lessons} ${concept.note_lessons === 1 ? "card" : "cards"})`
                      : "Tinsel's lesson"}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {(current.status === "waiting" || covered.length > 0) && (
            <p>
              <button
                className="button button-secondary"
                disabled={busy}
                onClick={() =>
                  void change(() => api.withdrawLessonNote(current.note_id))
                }
              >
                Withdraw this note
              </button>
            </p>
          )}
          {current.status === "in_use" && covered.length === 0 && (
            <p className="muted small">
              To change this lesson, upload a new note for the same topic.
            </p>
          )}
        </section>
      )}

      <section className="card">
        <details open={choosing}>
          <summary>What Tinsel read from your note ({current.paragraphs.length} parts)</summary>
          {current.paragraphs.map((paragraph, index) => (
            <p key={index} className="pre-line">
              {paragraph}
            </p>
          ))}
        </details>
      </section>

      {isAdmin && current.training_allowed && (
        <p className="muted small">
          The teacher allowed Tinsel to use this note to improve its own teaching model.
        </p>
      )}
    </main>
  );
}

function ChooseTopic({
  note,
  busy,
  onUse,
}: {
  note: LessonNote;
  busy: boolean;
  onUse: (jobId: string) => void;
}) {
  const { api } = useLearner();
  const loadTopics = useCallback(() => api.lessonNoteTopics(), [api]);
  const topics = useLoad(loadTopics, true);
  const [chosen, setChosen] = useState(note.suggestions[0]?.job_id ?? "");
  const all = topics.data ?? [];
  const byId = new Map(
    [...note.suggestions, ...all].map((topic) => [topic.job_id, topic] as const),
  );
  const selected = byId.get(chosen);
  const others = all.filter(
    (topic) => !note.suggestions.some((item) => item.job_id === topic.job_id),
  );

  if (topics.data !== null && all.length === 0 && note.suggestions.length === 0) {
    return (
      <section className="card">
        <h2>No curriculum topics yet</h2>
        <p className="muted">
          A note is used for a topic of your school's confirmed curriculum. Ask a school
          admin to upload and confirm the scheme of work for your classes first.
        </p>
      </section>
    );
  }

  return (
    <section className="card" aria-labelledby="choose-heading">
      <h2 id="choose-heading">Which topic is this note for?</h2>
      {note.suggestions.length > 0 && (
        <fieldset className="choice-list">
          <legend className="muted">Tinsel's best matches, best first</legend>
          {note.suggestions.map((topic) => (
            <label key={topic.job_id} className="field-inline">
              <input
                type="radio"
                name="topic"
                checked={chosen === topic.job_id}
                onChange={() => setChosen(topic.job_id)}
              />{" "}
              {topicLabel(topic)}{" "}
              <span className="muted">({TOPIC_STATUS[topic.content_status]})</span>
            </label>
          ))}
        </fieldset>
      )}
      {others.length > 0 && (
        <label className="field">
          <span>Or choose another topic</span>
          <select
            value={note.suggestions.some((item) => item.job_id === chosen) ? "" : chosen}
            onChange={(event) => setChosen(event.target.value)}
          >
            <option value="">Choose a topic…</option>
            {others.map((topic) => (
              <option key={topic.job_id} value={topic.job_id}>
                {topicLabel(topic)} ({TOPIC_STATUS[topic.content_status]})
              </option>
            ))}
          </select>
        </label>
      )}
      {selected && <p className="muted">{outcomeText(selected)}</p>}
      <button
        className="button"
        disabled={busy || !selected || selected.content_status === "running"}
        onClick={() => selected && onUse(selected.job_id)}
      >
        Use this note
      </button>
    </section>
  );
}
