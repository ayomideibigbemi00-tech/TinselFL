import { useCallback, useEffect, useMemo, useState } from "react";

import type { ClassLevel, Student } from "../api/types";
import { DeleteStudentForm } from "../components/DeleteStudentForm";
import { CLASS_LABEL, CLASS_LEVELS } from "../lib/classes";
import { dateLabel } from "../lib/time";
import { INDEPENDENT, useLearner } from "../session/learner";

const UNNAMED = "Unnamed student";
const NO_CLASS = "none";

/**
 * Teachers and school admins: who is in each class, join requests, and class
 * changes waiting for a decision. Students are shown by name, never by ID.
 *
 * Staff can also suspend a student: school admins anyone, teachers students
 * in the classes they teach. School admins can delete a student's data. The
 * server enforces the same rules.
 */
export function ClassesPage() {
  const { api, institutionId, role } = useLearner();
  const [students, setStudents] = useState<Student[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState<ClassLevel | "all">("all");
  // Classes a teacher teaches (who they may suspend); null until loaded.
  const [taught, setTaught] = useState<ClassLevel[] | null>(null);
  const [confirming, setConfirming] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [deletedNotice, setDeletedNotice] = useState<string | null>(null);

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
    if (!managesSchool) {
      setStudents(null);
      setError(null);
      return;
    }

    let cancelled = false;
    setStudents(null);
    setError(null);

    api
      .students(institutionId)
      .then((items) => {
        if (!cancelled) {
          setStudents(items);
          setError(null);
        }
      })
      .catch((exc: unknown) => {
        if (!cancelled) {
          setError(exc instanceof Error ? exc.message : "Could not load students");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, institutionId, managesSchool]);

  useEffect(() => {
    if (!managesSchool || role !== "teacher") {
      setTaught(null);
      return;
    }

    let cancelled = false;
    setTaught(null);

    api
      .teachingScope()
      .then((scope) => {
        if (!cancelled) {
          setTaught(scope.classes);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setTaught([]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, institutionId, managesSchool, role]);

  async function act(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    setConfirming(null);
    setDeletedNotice(null);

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
  const suspended = useMemo(
    () => (students ?? []).filter((item) => item.status === "suspended"),
    [students],
  );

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
  const classOf = (item: Student) => item.class_level || item.requested_class_level;
  const maySuspend = (item: Student) =>
    role === "school_admin" ||
    (taught ?? []).includes(classOf(item) as ClassLevel);
  const mayReinstate = (item: Student) =>
    maySuspend(item) &&
    !(role === "teacher" && item.suspended_by_role === "school_admin");
  const mayDelete = role === "school_admin";
  const startDeleting = (item: Student) => {
    setConfirming(null);
    setDeletedNotice(null);
    setDeleting(item.membership_id);
  };
  const deleteForm = (item: Student) => (
    <DeleteStudentForm
      name={name(item)}
      busy={busy}
      onCancel={() => setDeleting(null)}
      onDelete={() =>
        void act(async () => {
          const result = await api.deleteStudentData(item.membership_id);
          setDeleting(null);
          setDeletedNotice(
            `${name(item)}'s data in this school was deleted.` +
              (result.copies_cleaned
                ? ""
                : " One older copy on Tinsel's server still needs cleaning. Please tell Tinsel."),
          );
        })
      }
    />
  );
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
          student's class yourself, or suspend a student.
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {deletedNotice && (
        <div className="notice" role="status">
          {deletedNotice}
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
                      <li key={item.membership_id} className="row-between row-wrap">
                        <span>{name(item)}</span>
                        {deleting === item.membership_id ? (
                          deleteForm(item)
                        ) : confirming === item.membership_id ? (
                          <span className="actions actions-center">
                            <span className="muted">
                              Suspend {name(item)}? They lose access to this
                              school but keep learning on their own. Nothing is
                              deleted.
                            </span>
                            <button
                              className="button button-danger"
                              disabled={busy}
                              onClick={() =>
                                void act(() => api.suspendStudent(item.membership_id))
                              }
                            >
                              Suspend
                            </button>
                            <button
                              className="button button-secondary"
                              disabled={busy}
                              onClick={() => setConfirming(null)}
                            >
                              Cancel
                            </button>
                          </span>
                        ) : (
                          <span className="actions actions-center">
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
                            {maySuspend(item) && (
                              <button
                                className="button button-secondary"
                                disabled={busy}
                                aria-label={`Suspend ${name(item)}`}
                                onClick={() => setConfirming(item.membership_id)}
                              >
                                Suspend
                              </button>
                            )}
                            {mayDelete && (
                              <button
                                className="link-button"
                                disabled={busy}
                                aria-label={`Delete ${name(item)}'s data`}
                                onClick={() => startDeleting(item)}
                              >
                                Delete data
                              </button>
                            )}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}

          {suspended.length > 0 && (
            <section className="card" aria-labelledby="suspended-heading">
              <h2 id="suspended-heading">
                Suspended <span className="muted">({suspended.length})</span>
              </h2>
              <p className="muted">
                Suspended students can't use this school's space, but keep
                learning on their own. Their records are kept, and come back
                when you reinstate them.
              </p>
              <ul className="plain-list">
                {suspended.map((item) => (
                  <li key={item.membership_id} className="row-between row-wrap">
                    <span>
                      {name(item)}
                      <span className="muted">
                        {classOf(item) &&
                          ` · ${CLASS_LABEL[classOf(item) as ClassLevel]}`}
                        {" · "}suspended
                        {item.suspended_at > 0 && ` ${dateLabel(item.suspended_at)}`}
                        {item.suspended_by_name && ` by ${item.suspended_by_name}`}
                      </span>
                    </span>
                    {deleting === item.membership_id ? (
                      deleteForm(item)
                    ) : mayReinstate(item) ? (
                      <span className="actions actions-center">
                        <button
                          className="button"
                          disabled={busy}
                          aria-label={`Reinstate ${name(item)}`}
                          onClick={() =>
                            void act(() => api.reinstateStudent(item.membership_id))
                          }
                        >
                          Reinstate
                        </button>
                        {mayDelete && (
                          <button
                            className="link-button"
                            disabled={busy}
                            aria-label={`Delete ${name(item)}'s data`}
                            onClick={() => startDeleting(item)}
                          >
                            Delete data
                          </button>
                        )}
                      </span>
                    ) : (
                      maySuspend(item) && (
                        <span className="muted">
                          Only a school admin can reinstate
                        </span>
                      )
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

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
