import { useCallback, useEffect, useMemo, useState } from "react";

import type { ClassLevel, Student } from "../api/types";
import { CLASS_LABEL, CLASS_LEVELS } from "../lib/classes";
import { INDEPENDENT, useLearner } from "../session/learner";

const UNNAMED = "Unnamed student";
const NO_CLASS = "none";

/**
 * Teachers and school admins: who is in each class, join requests, and class
 * changes waiting for a decision. Students are shown by name, never by ID.
 */
export function ClassesPage() {
  const { api, institutionId, role } = useLearner();
  const [students, setStudents] = useState<Student[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState<ClassLevel | "all">("all");

  const managesSchool =
    institutionId !== INDEPENDENT && (role === "teacher" || role === "school_admin");

  const load = useCallback(async () => {
    try {
      setStudents(await api.students(institutionId));
      setError(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not load students");
    }
  }, [api, institutionId]);

  useEffect(() => {
    if (managesSchool) {
      void load();
    }
  }, [load, managesSchool]);

  async function act(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);

    try {
      await action();
      await load();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  const joinRequests = useMemo(
    () => (students ?? []).filter((item) => item.status === "pending"),
    [students],
  );
  const classRequests = useMemo(
    () =>
      (students ?? []).filter(
        (item) => item.status === "active" && item.requested_class_level,
      ),
    [students],
  );
  const byClass = useMemo(() => {
    const groups = new Map<string, Student[]>();

    for (const item of students ?? []) {
      if (item.status !== "active") {
        continue;
      }

      const key = item.class_level || NO_CLASS;
      groups.set(key, [...(groups.get(key) ?? []), item]);
    }

    return groups;
  }, [students]);

  if (!managesSchool) {
    return (
      <main className="page page-narrow">
        <div className="page-head">
          <h1>Students</h1>
          <p className="muted">
            Switch to a school where you are a teacher or school admin to see its
            students.
          </p>
        </div>
      </main>
    );
  }

  const name = (item: Student) => item.display_name || UNNAMED;
  const shownClasses = [
    ...CLASS_LEVELS.filter((level) => filter === "all" || filter === level),
    ...(filter === "all" ? [NO_CLASS] : []),
  ];

  return (
    <main className="page">
      <div className="page-head">
        <h1>Students</h1>
        <p className="muted">
          Join requests, class changes, and who is in each class. Students
          choose their class and you confirm it. You can also set a
          student's class yourself.
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {students === null && !error && <p className="muted">Loading…</p>}

      {joinRequests.length > 0 && (
        <section className="card" aria-labelledby="join-heading">
          <h2 id="join-heading">Asking to join</h2>
          <ul className="plain-list">
            {joinRequests.map((item) => (
              <li key={item.membership_id} className="row-between">
                <span>
                  {name(item)}
                  <span className="muted">
                    {" "}
                    ·{" "}
                    {item.requested_class_level
                      ? `says ${CLASS_LABEL[item.requested_class_level]}`
                      : "no class given"}
                  </span>
                </span>
                <span className="actions">
                  <button
                    className="button"
                    disabled={busy}
                    aria-label={`Approve ${name(item)}`}
                    onClick={() =>
                      void act(() =>
                        api.decideJoinRequest(institutionId, item.membership_id, true),
                      )
                    }
                  >
                    Approve
                  </button>
                  <button
                    className="button button-secondary"
                    disabled={busy}
                    aria-label={`Decline ${name(item)}`}
                    onClick={() =>
                      void act(() =>
                        api.decideJoinRequest(institutionId, item.membership_id, false),
                      )
                    }
                  >
                    Decline
                  </button>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {classRequests.length > 0 && (
        <section className="card" aria-labelledby="class-requests-heading">
          <h2 id="class-requests-heading">Class changes to confirm</h2>
          <ul className="plain-list">
            {classRequests.map((item) => (
              <li key={item.membership_id} className="row-between">
                <span>
                  {name(item)}
                  <span className="muted">
                    {" "}
                    ·{" "}
                    {item.class_level
                      ? `${CLASS_LABEL[item.class_level]} to `
                      : "asks for "}
                    {CLASS_LABEL[item.requested_class_level as ClassLevel]}
                  </span>
                </span>
                <span className="actions">
                  <button
                    className="button"
                    disabled={busy}
                    aria-label={`Confirm class for ${name(item)}`}
                    onClick={() =>
                      void act(() =>
                        api.decideClassRequest(institutionId, item.membership_id, true),
                      )
                    }
                  >
                    Confirm
                  </button>
                  <button
                    className="button button-secondary"
                    disabled={busy}
                    aria-label={`Decline class for ${name(item)}`}
                    onClick={() =>
                      void act(() =>
                        api.decideClassRequest(institutionId, item.membership_id, false),
                      )
                    }
                  >
                    Decline
                  </button>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {students && (
        <>
          <div className="tabs" role="tablist" aria-label="Classes">
            {(["all", ...CLASS_LEVELS] as const).map((level) => (
              <button
                key={level}
                role="tab"
                className="tab"
                aria-selected={filter === level}
                onClick={() => setFilter(level)}
              >
                {level === "all" ? "All classes" : CLASS_LABEL[level]}
              </button>
            ))}
          </div>

          {shownClasses.map((key) => {
            const members = byClass.get(key) ?? [];
            const title =
              key === NO_CLASS ? "No class yet" : CLASS_LABEL[key as ClassLevel];

            if (filter === "all" && members.length === 0) {
              return null;
            }

            return (
              <section
                key={key}
                className="card"
                aria-labelledby={`class-${key}`}
              >
                <h2 id={`class-${key}`}>
                  {title} <span className="muted">({members.length})</span>
                </h2>
                {members.length === 0 ? (
                  <p className="muted">No students in this class yet.</p>
                ) : (
                  <ul className="plain-list">
                    {members.map((item) => (
                      <li key={item.membership_id} className="row-between">
                        <span>{name(item)}</span>
                        <label className="field field-inline">
                          <span className="visually-hidden">
                            Class for {name(item)}
                          </span>
                          <select
                            value={item.class_level}
                            disabled={busy}
                            onChange={(event) => {
                              const level = event.target.value as ClassLevel;
                              void act(() =>
                                api.assignClass(
                                  institutionId,
                                  item.membership_id,
                                  level,
                                ),
                              );
                            }}
                          >
                            {!item.class_level && (
                              <option value="" disabled>
                                Set class
                              </option>
                            )}
                            {CLASS_LEVELS.map((level) => (
                              <option key={level} value={level}>
                                {CLASS_LABEL[level]}
                              </option>
                            ))}
                          </select>
                        </label>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}

          {students.filter((item) => item.status === "active").length === 0 && (
            <p className="muted">
              No students yet. Share an invite code, or approve students who ask
              to join.
            </p>
          )}
        </>
      )}
    </main>
  );
}
