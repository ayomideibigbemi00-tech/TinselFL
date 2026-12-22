import { useCallback } from "react";
import { Link } from "react-router";

import { BandBar } from "../../components/BandBar";
import { CLASS_LABEL } from "../../lib/classes";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { useLoad } from "./useLoad";

/** Teacher home: the classes they teach, how each is doing, who needs help. */
export function TeachPage() {
  const { api, role, institutionId } = useLearner();
  const staff = isSchoolStaff(role, institutionId);
  const load = useCallback(() => api.teachingClasses(), [api]);
  const { data: classes, error } = useLoad(load, staff);

  if (!staff) {
    return <NotStaff />;
  }

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">{role === "school_admin" ? "School admin" : "Teacher"}</p>
        <h1>Your classes</h1>
        <p className="muted">
          What each class knows, shown as mastery bands. Open a class to see who is
          stuck and which earlier foundations are missing.
        </p>
        <p className="link-row">
          <Link to="/school-admin/curriculum">
            {role === "school_admin" ? "Curriculum uploads" : "Your school's curriculum"}
          </Link>
          <Link to="/teach/reports">Reported questions</Link>
          <Link to="/teach/notes">Lesson notes</Link>
        </p>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {classes === null && !error && <p className="muted">Loading…</p>}

      {classes !== null && classes.length === 0 && (
        <div className="card">
          <h2>No classes yet</h2>
          <p className="muted">
            {role === "school_admin"
              ? "No students have a class yet. Approve join requests and confirm classes on the Students page."
              : "A school admin hasn't linked you to a class yet. Ask them to add your classes on their School admin page."}
          </p>
        </div>
      )}

      {classes !== null && classes.length > 0 && (
        <div className="class-grid">
          {classes.map((item) => (
            <Link
              key={item.class_level}
              to={`/teach/${item.class_level}`}
              className="card class-card"
            >
              <div className="row-between">
                <h2>{CLASS_LABEL[item.class_level]}</h2>
                <span className="muted">
                  {item.students} {item.students === 1 ? "student" : "students"}
                </span>
              </div>
              <BandBar counts={item.band_totals} />
              <ul className="class-card-meta">
                {item.needs_attention > 0 && (
                  <li className="warn-tag">{item.needs_attention} need attention</li>
                )}
                <li>{item.active_this_week} active this week</li>
                {item.awaiting_confirmation > 0 && (
                  <li>{item.awaiting_confirmation} waiting for class confirmation</li>
                )}
              </ul>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}

export function NotStaff() {
  return (
    <main className="page page-narrow">
      <div className="page-head">
        <h1>For teachers and school admins</h1>
        <p className="muted">
          Switch to a school where you are a teacher or school admin, using the
          switcher at the top of the page.
        </p>
      </div>
    </main>
  );
}
