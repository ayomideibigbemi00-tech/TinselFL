import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";

import { ACTIVITY_PAGE } from "../../api/client";
import type { ActivityEntry, ActivityKind } from "../../api/types";
import { classLabel } from "../../lib/classes";
import { dateTimeLabel } from "../../lib/time";
import { useLearner } from "../../session/learner";

const KIND_LABEL: Record<ActivityKind, string> = {
  all: "Everything",
  changes: "Changes",
  views: "Views",
};

const ROLE_LABEL: Record<ActivityEntry["actor_role"], string> = {
  teacher: "Teacher",
  school_admin: "School admin",
  platform_admin: "Tinsel admin",
  command_line: "Tinsel",
};

/** School admins: who viewed or changed students' records, newest first. */
export function ActivityPage() {
  const { api, role } = useLearner();
  const isAdmin = role === "school_admin";
  const [params] = useSearchParams();
  const student = params.get("student") ?? "";
  const [kind, setKind] = useState<ActivityKind>("all");
  const [entries, setEntries] = useState<ActivityEntry[] | null>(null);
  const [more, setMore] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fail = useCallback((exc: unknown) => {
    setError(exc instanceof Error ? exc.message : "Could not load the log");
  }, []);

  useEffect(() => {
    if (!isAdmin) {
      return;
    }

    // Ignore an answer that arrives after the tab or student has changed.
    let cancelled = false;
    setEntries(null);
    setMore(false);
    setError(null);

    api
      .activity(kind, student)
      .then((page) => {
        if (!cancelled) {
          setEntries(page);
          setMore(page.length === ACTIVITY_PAGE);
        }
      })
      .catch((exc: unknown) => {
        if (!cancelled) {
          fail(exc);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, fail, isAdmin, kind, student]);

  async function loadOlder(shown: ActivityEntry[]) {
    setBusy(true);
    setError(null);

    try {
      const page = await api.activity(kind, student, shown[shown.length - 1].entry_id);
      // Drop the page if the tab changed while it loaded.
      setEntries((current) => (current === shown ? [...shown, ...page] : current));
      setMore(page.length === ACTIVITY_PAGE);
    } catch (exc) {
      fail(exc);
    } finally {
      setBusy(false);
    }
  }

  if (!isAdmin) {
    return (
      <main className="page page-narrow">
        <div className="page-head">
          <h1>Activity log</h1>
          <p className="muted">
            Switch to a school where you are a school admin to see its log.
          </p>
        </div>
      </main>
    );
  }

  const studentName = entries?.find((entry) => entry.student_name)?.student_name;

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">
          <Link to="/school-admin">School admin</Link>
        </p>
        <h1>Activity log{student && studentName ? `: ${studentName}` : ""}</h1>
        <p className="muted">
          {student
            ? "Who opened or changed this student's record. Times someone opened a whole class or the student list are only in the full log."
            : "Who viewed or changed a student's record in this school. Entries can't be edited or removed."}
        </p>
        {student && (
          <p>
            <Link to="/school-admin/activity">See the full log</Link>
          </p>
        )}
        <div className="tabs" role="tablist" aria-label="Which activity">
          {(["all", "changes", "views"] as const).map((item) => (
            <button
              key={item}
              role="tab"
              className="tab"
              aria-selected={kind === item}
              disabled={busy}
              onClick={() => setKind(item)}
            >
              {KIND_LABEL[item]}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {entries === null && !error && <p className="muted">Loading…</p>}

      {entries !== null && entries.length === 0 && (
        <div className="card">
          <p className="muted">Nothing here yet.</p>
        </div>
      )}

      {entries !== null && entries.length > 0 && (
        <section className="card" aria-label="Activity">
          <ul className="concept-list">
            {entries.map((entry) => (
              <li key={entry.entry_id} className="gap-row activity-row">
                <span>
                  <b>{entry.actor_name || ROLE_LABEL[entry.actor_role]}</b>{" "}
                  {describe(entry)}
                </span>
                <span className="muted">
                  {entry.actor_name && `${ROLE_LABEL[entry.actor_role]} · `}
                  {dateTimeLabel(entry.occurred_at)}
                </span>
              </li>
            ))}
          </ul>
          {more && (
            <button
              className="button button-secondary"
              disabled={busy}
              onClick={() => void loadOlder(entries)}
            >
              Show older
            </button>
          )}
        </section>
      )}
    </main>
  );
}

/** What happened, to follow the person's name: "opened Ada Obi's record". */
export function describe(entry: ActivityEntry): string {
  const student = entry.student_name || "a deleted student";
  const level = entry.class_level ? classLabel(entry.class_level) : "";

  switch (entry.action) {
    case "viewed_student":
      return `opened ${student}'s record`;
    case "viewed_class":
      return `opened the ${level} class report`;
    case "viewed_student_list":
      return "opened the student list";
    case "approved_join":
      return `let ${student} join${level && ` in ${level}`}`;
    case "declined_join":
      return `declined ${student}'s request to join`;
    case "confirmed_class":
      return `confirmed ${student} in ${level}`;
    case "declined_class":
      return `declined ${student}'s move to ${level}`;
    case "set_class":
      return `put ${student} in ${level}`;
    case "suspended_student":
      return `suspended ${student}`;
    case "reinstated_student":
      return `reinstated ${student}`;
    case "deleted_student":
      return "deleted a student's data";
  }
}
