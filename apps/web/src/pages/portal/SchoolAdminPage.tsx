import { useCallback, useState, type FormEvent } from "react";
import { Link } from "react-router";

import type { ClassLevel, InviteCode, StaffMember } from "../../api/types";
import { CLASS_LABEL, CLASS_LEVELS } from "../../lib/classes";
import { dateLabel } from "../../lib/time";
import { useLearner } from "../../session/learner";
import { useLoad } from "./useLoad";

/** School admins: the school at a glance, teachers and their classes, codes. */
export function SchoolAdminPage() {
  const { api, role, institutionId } = useLearner();
  const isAdmin = role === "school_admin";
  const loadOverview = useCallback(() => api.schoolOverview(), [api]);
  const loadStaff = useCallback(() => api.staff(), [api]);
  const loadCodes = useCallback(() => api.inviteCodes(), [api]);
  const overview = useLoad(loadOverview, isAdmin);
  const staff = useLoad(loadStaff, isAdmin);
  const codes = useLoad(loadCodes, isAdmin);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function act(action: () => Promise<unknown>, reload: () => Promise<void>) {
    setBusy(true);
    setError(null);

    try {
      await action();
      await reload();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  if (!isAdmin) {
    return (
      <main className="page page-narrow">
        <div className="page-head">
          <h1>School admin</h1>
          <p className="muted">
            Switch to a school where you are a school admin to manage it.
          </p>
        </div>
      </main>
    );
  }

  const info = overview.data;
  const loadError = overview.error ?? staff.error ?? codes.error;

  return (
    <main className="page" key={institutionId}>
      <div className="page-head">
        <p className="eyebrow">School admin</p>
        <h1>{info?.name ?? "Your school"}</h1>
        <p className="muted">
          People, classes and invite codes. Students' learning stays in this
          school's own records.
        </p>
      </div>

      {(error || loadError) && (
        <div className="notice notice-error" role="alert">
          {error ?? loadError}
        </div>
      )}

      {info && (
        <section className="stat-grid" aria-label="School in numbers">
          <Stat label="Students" value={info.students} />
          <Stat label="Teachers" value={info.teachers} />
          <Stat
            label="Asking to join"
            value={info.pending_requests}
            to="/classes"
            alert={info.pending_requests > 0}
          />
          <Stat
            label="Class changes to confirm"
            value={info.class_changes}
            to="/classes"
            alert={info.class_changes > 0}
          />
        </section>
      )}

      {info && (
        <section className="card" aria-labelledby="by-class-heading">
          <div className="card-head">
            <h2 id="by-class-heading">Students by class</h2>
            <Link to="/classes">Manage students</Link>
          </div>
          <ul className="by-class">
            {CLASS_LEVELS.map((level) => (
              <li key={level}>
                <Link to={`/teach/${level}`}>
                  <b>{info.students_by_class[level] ?? 0}</b>
                  <span>{CLASS_LABEL[level]}</span>
                </Link>
              </li>
            ))}
          </ul>
          {info.unassigned_students > 0 && (
            <p className="warn-tag">
              {info.unassigned_students} without a class yet. Set them on the
              Students page.
            </p>
          )}
          {info.suspended_students > 0 && (
            <p className="muted">
              {info.suspended_students} suspended, not counted above.{" "}
              <Link to="/classes">See who</Link>
            </p>
          )}
        </section>
      )}

      <section className="card" aria-labelledby="curriculum-heading">
        <div className="card-head">
          <h2 id="curriculum-heading">Curriculum</h2>
          <Link to="/school-admin/curriculum">Upload your scheme of work</Link>
        </div>
        <p className="muted">
          Tinsel splits your scheme of work into classes, subjects and topics,
          and you check the split before anything is made from it.
        </p>
        <p className="muted">
          Teachers can then upload their own{" "}
          <Link to="/teach/notes">lesson notes</Link>, which become the lessons
          for their topics.
        </p>
      </section>

      <section className="card" aria-labelledby="activity-heading">
        <div className="card-head">
          <h2 id="activity-heading">Activity log</h2>
          <Link to="/school-admin/activity">See the log</Link>
        </div>
        <p className="muted">
          Who viewed or changed a student's record, and when. To delete a
          student's data, use <Link to="/classes">Students</Link>.
        </p>
      </section>

      <section className="card" aria-labelledby="staff-heading">
        <h2 id="staff-heading">Teachers and their classes</h2>
        <p className="muted">
          A teacher sees the learning records of the classes ticked here. School
          admins see every class.
        </p>
        {staff.data === null && !staff.error && <p className="muted">Loading…</p>}
        {staff.data && (
          <ul className="concept-list">
            {staff.data.map((member) => (
              <StaffRow
                key={member.membership_id}
                member={member}
                busy={busy}
                onChange={(levels) =>
                  void act(
                    () => api.setTeacherClasses(member.membership_id, levels),
                    staff.reload,
                  )
                }
              />
            ))}
          </ul>
        )}
        <p className="muted small">
          To add a teacher, create a teacher invite code below. They sign in to
          Tinsel and enter it on My school.
        </p>
      </section>

      <InviteCodes
        codes={codes.data}
        busy={busy}
        onCreate={(codeRole, days) =>
          void act(() => api.createInviteCode(codeRole, days), codes.reload)
        }
        onRevoke={(code) => void act(() => api.revokeInviteCode(code), codes.reload)}
      />
    </main>
  );
}

function Stat({
  label,
  value,
  to,
  alert = false,
}: {
  label: string;
  value: number;
  to?: string;
  alert?: boolean;
}) {
  const body = (
    <>
      <b>{value}</b>
      <span>{label}</span>
    </>
  );

  return to ? (
    <Link to={to} className={`stat${alert ? " stat-alert" : ""}`}>
      {body}
    </Link>
  ) : (
    <div className="stat">{body}</div>
  );
}

function StaffRow({
  member,
  busy,
  onChange,
}: {
  member: StaffMember;
  busy: boolean;
  onChange: (levels: ClassLevel[]) => void;
}) {
  const name = member.display_name || member.email || "Unnamed";

  return (
    <li className="staff-row">
      <span className="concept-row-main">
        <span className="concept-row-name">{name}</span>
        <span className="muted">
          {member.role === "school_admin" ? "School admin · sees every class" : "Teacher"}
        </span>
      </span>
      {member.role === "teacher" && (
        <span className="chip-row" role="group" aria-label={`Classes for ${name}`}>
          {CLASS_LEVELS.map((level) => {
            const on = member.classes.includes(level);
            return (
              <button
                key={level}
                type="button"
                className="chip-toggle"
                aria-pressed={on}
                disabled={busy}
                onClick={() =>
                  onChange(
                    on
                      ? member.classes.filter((item) => item !== level)
                      : [...member.classes, level],
                  )
                }
              >
                {CLASS_LABEL[level]}
              </button>
            );
          })}
        </span>
      )}
    </li>
  );
}

function InviteCodes({
  codes,
  busy,
  onCreate,
  onRevoke,
}: {
  codes: InviteCode[] | null;
  busy: boolean;
  onCreate: (role: InviteCode["role"], days: number) => void;
  onRevoke: (code: string) => void;
}) {
  const [codeRole, setCodeRole] = useState<InviteCode["role"]>("student");
  const [days, setDays] = useState(30);

  function submit(event: FormEvent) {
    event.preventDefault();
    onCreate(codeRole, days);
  }

  return (
    <section className="card" aria-labelledby="codes-heading">
      <h2 id="codes-heading">Invite codes</h2>
      <p className="muted">
        Whoever enters a code on My school joins straight away, as a student or
        a teacher.
      </p>
      <form className="inline-form" onSubmit={submit}>
        <label className="field">
          <span>Code for</span>
          <select
            value={codeRole}
            onChange={(event) => setCodeRole(event.target.value as InviteCode["role"])}
          >
            <option value="student">Students</option>
            <option value="teacher">Teachers</option>
          </select>
        </label>
        <label className="field">
          <span>Works for</span>
          <select value={days} onChange={(event) => setDays(Number(event.target.value))}>
            <option value={7}>7 days</option>
            <option value={30}>30 days</option>
            <option value={90}>90 days</option>
          </select>
        </label>
        <button className="button" disabled={busy}>
          Create code
        </button>
      </form>
      {codes === null && <p className="muted">Loading…</p>}
      {codes !== null && codes.length === 0 && (
        <p className="muted">No codes in use. Create one above.</p>
      )}
      {codes !== null && codes.length > 0 && (
        <ul className="concept-list">
          {codes.map((code) => (
            <li key={code.code} className="gap-row code-row">
              <span className="concept-row-main">
                <span className="invite-code">{code.code}</span>
                <span className="muted">
                  For {code.role === "student" ? "students" : "teachers"} · until{" "}
                  {dateLabel(code.expires_at)} · used {code.uses}
                  {code.max_uses !== null ? ` of ${code.max_uses}` : ""}{" "}
                  {code.uses === 1 ? "time" : "times"}
                </span>
              </span>
              <button
                className="button button-secondary button-small"
                disabled={busy}
                aria-label={`Revoke code ${code.code}`}
                onClick={() => onRevoke(code.code)}
              >
                Revoke
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
