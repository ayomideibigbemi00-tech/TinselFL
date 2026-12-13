import { useCallback, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import type {
  ClassLevel,
  ContentStatus,
  SchemeIssue,
  SchemeSection,
  SchemeUpload,
  SectionEdit,
} from "../../api/types";
import { CLASS_LABEL, CLASS_LEVELS } from "../../lib/classes";
import { dateLabel } from "../../lib/time";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { useLoad } from "./useLoad";

const MAX_FILE_BYTES = 10 * 1024 * 1024;

const ISSUE_HEADINGS: Record<SchemeIssue["level"], string> = {
  must_fix: "Must fix before confirming",
  check: "Please check",
  note: "For your information",
};

const CONTENT_STATUS: Record<ContentStatus, string> = {
  reused: "Ready: Tinsel's own lessons and questions",
  queued: "Waiting for Tinsel to write lessons and questions",
  running: "Tinsel is writing lessons and questions now",
  done: "Ready: lessons and questions written for your school",
  failed: "Tinsel couldn't write this yet; Tinsel staff can see it and try again",
  unsupported:
    "Waiting: Tinsel will write this subject's lessons in a later batch",
  superseded: "Replaced by a newer upload of the same topic",
};

const SOURCE_TAG: Record<SchemeSection["class_source"], string> = {
  label: "From the scheme",
  guessed: "Guessed by Tinsel",
  missing: "Not known",
  chosen: "Chosen by you",
};

/** "3" or "11–13" for a run of week numbers. */
function weekLabel(weeks: number[]): string {
  if (weeks.length <= 1) {
    return weeks.join("");
  }

  return `${weeks[0]}–${weeks[weeks.length - 1]}`;
}

/** Read a file as base64 (without the "data:...;base64," prefix). */
function readBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result);
      resolve(text.slice(text.indexOf(",") + 1));
    };
    reader.onerror = () => reject(new Error("Could not read the file"));
    reader.readAsDataURL(file);
  });
}

/** School admins upload and confirm; teachers only read confirmed uploads. */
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
        <h1>Curriculum</h1>
        <p className="muted">
          Switch to a school where you are a teacher or school admin to see its
          curriculum.
        </p>
      </div>
    </main>
  );
}

/** School admins: upload a scheme of work and see earlier uploads. */
export function CurriculumPage() {
  const { api, isAdmin, isStaff, institutionId } = useStaff();
  const navigate = useNavigate();
  const loadUploads = useCallback(() => api.schemeUploads(), [api]);
  const uploads = useLoad(loadUploads, isStaff);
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
      setError("The file is larger than 10 MB. Split it, or paste the text.");
      return;
    }

    if (mode === "text" && !text.trim()) {
      setError("Paste the scheme of work first.");
      return;
    }

    setBusy(true);

    try {
      const upload =
        mode === "file" && file
          ? await api.uploadScheme({
              filename: file.name,
              content_base64: await readBase64(file),
              training_allowed: training,
            })
          : await api.uploadScheme({ text, training_allowed: training });
      navigate(`/school-admin/curriculum/${upload.upload_id}`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "The upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page" key={institutionId}>
      <div className="page-head">
        <p className="eyebrow">
          {isAdmin ? (
            <Link to="/school-admin">School admin</Link>
          ) : (
            <Link to="/teach">Teacher</Link>
          )}
        </p>
        <h1>Curriculum</h1>
        <p className="muted">
          {isAdmin
            ? "Upload your scheme of work. Tinsel splits it into classes, subjects, terms and topics for you to check. It stays in your school's own records."
            : "Your school's scheme of work, as confirmed by a school admin. Lessons and questions are made from it."}
        </p>
      </div>

      {(error || uploads.error) && (
        <div className="notice notice-error" role="alert">
          {error ?? uploads.error}
        </div>
      )}

      {isAdmin && (
        <section className="card" aria-labelledby="upload-heading">
          <h2 id="upload-heading">Upload a scheme of work</h2>
          <p className="muted">
            A Word file (.docx), a PDF with real text, or text pasted from a web page.
            One class or the whole school in one file is fine. Scanned pages and photos
            can't be read yet.
          </p>
          <div
            className="chip-row"
            role="group"
            aria-label="Upload a file or paste text"
          >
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
                <span>Scheme of work file</span>
                <input
                  type="file"
                  accept=".docx,.pdf,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                />
              </label>
            ) : (
              <label className="field">
                <span>Scheme of work text</span>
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
              Tinsel may use this scheme to improve its own teaching model (never any
              student's data)
            </label>
            <p>
              <button className="button" disabled={busy}>
                {busy ? "Reading…" : "Upload and split"}
              </button>
            </p>
          </form>
        </section>
      )}

      <section className="card" aria-labelledby="uploads-heading">
        <h2 id="uploads-heading">Uploads</h2>
        {uploads.data === null && !uploads.error && <p className="muted">Loading…</p>}
        {uploads.data !== null && uploads.data.length === 0 && (
          <p className="muted">
            {isAdmin
              ? "Nothing uploaded yet."
              : "Nothing confirmed yet. A school admin uploads and confirms the scheme of work."}
          </p>
        )}
        {uploads.data !== null && uploads.data.length > 0 && (
          <ul className="concept-list">
            {uploads.data.map((upload) => (
              <li key={upload.upload_id} className="gap-row">
                <span className="concept-row-main">
                  <Link
                    className="concept-row-name"
                    to={`/school-admin/curriculum/${upload.upload_id}`}
                  >
                    {upload.filename || "Untitled"}
                  </Link>
                  <span className="muted">
                    {dateLabel(upload.uploaded_at)} ·{" "}
                    {upload.classes.map((level) => CLASS_LABEL[level]).join(", ") ||
                      "no classes yet"}{" "}
                    · {upload.topics} topics
                  </span>
                </span>
                {upload.status === "confirmed" ? (
                  <span className="muted">Confirmed</span>
                ) : upload.must_fix > 0 ? (
                  <span className="warn-tag">{upload.must_fix} to fix</span>
                ) : (
                  <span className="muted">Ready to confirm</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}

/** One upload: the split, its problems, corrections and Confirm. */
export function CurriculumUploadPage() {
  const { api, isAdmin, isStaff } = useStaff();
  const { uploadId = "" } = useParams();
  const loadUpload = useCallback(() => api.schemeUpload(uploadId), [api, uploadId]);
  const loaded = useLoad(loadUpload, isStaff);
  const [upload, setUpload] = useState<SchemeUpload | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isStaff) {
    return <NotStaff />;
  }

  const current = upload ?? loaded.data;

  async function change(action: () => Promise<SchemeUpload>) {
    setBusy(true);
    setError(null);

    try {
      setUpload(await action());
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  const edit = (item: SectionEdit) =>
    void change(() => api.editSchemeUpload(uploadId, [item]));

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

  const draft = current.status === "draft";
  const documentIssues = current.issues.filter((issue) => issue.section === null);
  const reused = current.section_list
    .flatMap((section) => section.topics)
    .filter((topic) => topic.reuse_topic_id).length;

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">
          <Link to="/school-admin/curriculum">Curriculum</Link>
        </p>
        <h1>{current.filename || "Upload"}</h1>
        <p className="muted">
          {current.sections} sections · {current.topics} topics ·{" "}
          {current.classes.map((level) => CLASS_LABEL[level]).join(", ") ||
            "no classes yet"}
          {reused > 0 && ` · ${reused} topics Tinsel already teaches`}
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {draft && isAdmin ? (
        <section className="card" aria-labelledby="confirm-heading">
          <h2 id="confirm-heading">Check and confirm</h2>
          <p className="muted">
            Fix anything marked "must fix", check anything Tinsel guessed, then confirm.
            Lessons and questions are made from confirmed uploads only.
          </p>
          <button
            className="button"
            disabled={busy || !current.can_confirm}
            onClick={() => void change(() => api.confirmSchemeUpload(uploadId))}
          >
            Confirm this split
          </button>
        </section>
      ) : (
        <div className="notice" role="status">
          {isAdmin
            ? `Confirmed on ${dateLabel(current.confirmed_at)}. Upload a new file to make changes.`
            : `Confirmed by a school admin on ${dateLabel(current.confirmed_at)}.`}
        </div>
      )}

      {documentIssues.length > 0 && <IssueList issues={documentIssues} />}

      {current.section_list.map((section) => (
        <SectionCard
          key={`${section.index}-${section.label}`}
          section={section}
          issues={current.issues.filter((issue) => issue.section === section.index)}
          busy={busy}
          editable={draft && isAdmin}
          onEdit={edit}
        />
      ))}

      {current.skipped.length > 0 && (
        <section className="card">
          <details>
            <summary>
              {current.skipped.length} lines were not used (titles, notes,
              introductions)
            </summary>
            <ul className="muted small">
              {current.skipped.map((item) => (
                <li key={item.line}>
                  Line {item.line}: {item.text}
                </li>
              ))}
            </ul>
          </details>
        </section>
      )}
    </main>
  );
}

function IssueList({ issues }: { issues: SchemeIssue[] }) {
  return (
    <>
      {(["must_fix", "check", "note"] as const).map((level) => {
        const items = issues.filter((issue) => issue.level === level);

        if (items.length === 0) {
          return null;
        }

        return (
          <div
            key={level}
            className={`notice${level === "must_fix" ? " notice-error" : ""}`}
            role={level === "must_fix" ? "alert" : undefined}
          >
            <b>{ISSUE_HEADINGS[level]}</b>
            <ul>
              {items.map((issue, position) => (
                <li key={`${issue.code}-${position}`}>{issue.message}</li>
              ))}
            </ul>
          </div>
        );
      })}
    </>
  );
}

function SectionCard({
  section,
  issues,
  busy,
  editable,
  onEdit,
}: {
  section: SchemeSection;
  issues: SchemeIssue[];
  busy: boolean;
  editable: boolean;
  onEdit: (edit: SectionEdit) => void;
}) {
  const [subject, setSubject] = useState(section.subject);
  const headingId = `section-${section.index}`;
  const mustFix = issues.some((issue) => issue.level === "must_fix");
  const toCheck = issues.some((issue) => issue.level === "check");
  const reused = section.topics.filter((topic) => topic.reuse_topic_id).length;

  return (
    <section className="card" aria-labelledby={headingId}>
      {/* Sections with something to fix or check start open. */}
      <details className="scheme-section" open={mustFix || toCheck}>
        <summary>
          <h2 id={headingId}>{section.label}</h2>
          <span className="muted">
            {section.topics.length} {section.topics.length === 1 ? "topic" : "topics"}
            {reused > 0 && ` · ${reused} Tinsel already teaches`}
          </span>
          {mustFix && <span className="warn-tag">Must fix</span>}
          {!mustFix && toCheck && <span className="warn-tag">Please check</span>}
        </summary>
        <IssueList issues={issues} />
        {editable && (
          <form
            className="inline-form scheme-controls"
            onSubmit={(event) => {
              event.preventDefault();

              if (subject.trim() && subject.trim() !== section.subject) {
                onEdit({ section: section.index, subject });
              }
            }}
          >
            <label className="field">
              <span>Class ({SOURCE_TAG[section.class_source]})</span>
              <select
                value={section.class_level}
                disabled={busy}
                onChange={(event) =>
                  onEdit({
                    section: section.index,
                    class_level: event.target.value as ClassLevel,
                  })
                }
              >
                {section.class_level === "" && <option value="">Choose a class</option>}
                {CLASS_LEVELS.map((level) => (
                  <option key={level} value={level}>
                    {CLASS_LABEL[level]}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Term</span>
              <select
                value={section.term}
                disabled={busy}
                onChange={(event) =>
                  onEdit({ section: section.index, term: Number(event.target.value) })
                }
              >
                <option value={0}>No term</option>
                <option value={1}>First term</option>
                <option value={2}>Second term</option>
                <option value={3}>Third term</option>
              </select>
            </label>
            <label className="field">
              <span>Subject</span>
              <input
                value={subject}
                maxLength={80}
                disabled={busy}
                onChange={(event) => setSubject(event.target.value)}
              />
            </label>
            {subject.trim() !== section.subject && (
              <button
                className="button button-small"
                disabled={busy || !subject.trim()}
              >
                Save subject
              </button>
            )}
            <button
              type="button"
              className="button button-secondary button-small"
              disabled={busy}
              aria-label={`Remove ${section.label}`}
              onClick={() => onEdit({ section: section.index, drop: true })}
            >
              Remove section
            </button>
          </form>
        )}
        <ul className="concept-list">
          {section.topics.map((topic, position) => (
            <li key={`${topic.line}-${position}`} className="gap-row scheme-topic-row">
              <span className="concept-row-main">
                <span className="concept-row-name">
                  {topic.weeks.length > 0 && (
                    <span className="muted">Week {weekLabel(topic.weeks)}: </span>
                  )}
                  {topic.title}
                </span>
                {topic.details.length > 0 && (
                  <span className="muted">{topic.details.join(" · ")}</span>
                )}
                {topic.reuse_topic_id && (
                  <span className="muted small">
                    Tinsel already teaches this: {topic.reuse_topic_name}
                  </span>
                )}
                {topic.content_status &&
                  !(topic.content_status === "reused" && topic.reuse_topic_id) && (
                    <span className="muted small">
                      {CONTENT_STATUS[topic.content_status]}
                    </span>
                  )}
              </span>
              {editable && (
                <button
                  className="link-button"
                  disabled={busy}
                  aria-label={`Remove topic ${topic.title}`}
                  onClick={() =>
                    onEdit({ section: section.index, drop_topics: [position] })
                  }
                >
                  Remove
                </button>
              )}
            </li>
          ))}
        </ul>
        {section.breaks.length > 0 && (
          <p className="muted small">
            No teaching:{" "}
            {section.breaks
              .map((item) =>
                item.weeks.length
                  ? `week ${weekLabel(item.weeks)} ${item.text}`
                  : item.text,
              )
              .join(" · ")}
          </p>
        )}
      </details>
    </section>
  );
}
