import { useEffect, useMemo, useState, type FormEvent } from "react";

import type { ClassLevel, Institution, Membership } from "../api/types";
import { CLASS_LABEL, CLASS_LEVELS } from "../lib/classes";
import { INDEPENDENT, useLearner } from "../session/learner";

const STATUS_LABEL = {
  pending: "Waiting for your school to verify you",
  active: "Member",
  rejected: "Request declined",
  suspended: "Suspended by your school",
} as const;

function classNote(item: Membership): string | null {
  if (item.role !== "student" || item.status === "rejected" || item.status === "suspended") {
    return null;
  }

  if (item.requested_class_level) {
    return item.class_level
      ? `${CLASS_LABEL[item.class_level]}, asked to move to ${CLASS_LABEL[item.requested_class_level]}`
      : `${CLASS_LABEL[item.requested_class_level]}, waiting for your teacher`;
  }

  return item.class_level ? CLASS_LABEL[item.class_level] : null;
}

/** Join a school with an invite code, or ask to join and wait for approval. */
export function SchoolPage() {
  const { api, me, refreshMe, setInstitutionId } = useLearner();
  const [schools, setSchools] = useState<Institution[]>([]);
  const [search, setSearch] = useState("");
  const [code, setCode] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Start from the learner's independent class; they can change it here.
  const independentClass =
    me.memberships.find((item) => item.institution_id === INDEPENDENT)
      ?.class_level ?? "";
  const [classLevel, setClassLevel] = useState<ClassLevel | "">(independentClass);

  useEffect(() => {
    api
      .schools()
      .then(setSchools)
      .catch((exc: Error) => setError(exc.message));
  }, [api]);

  const names = useMemo(
    () => Object.fromEntries(schools.map((s) => [s.institution_id, s.name])),
    [schools],
  );
  const schoolMemberships = me.memberships.filter(
    (item) => item.institution_id !== INDEPENDENT,
  );
  const joined = new Set(
    schoolMemberships
      .filter((item) => item.status !== "rejected")
      .map((item) => item.institution_id),
  );
  const matches = schools.filter(
    (school) =>
      !joined.has(school.institution_id) &&
      school.name.toLowerCase().includes(search.trim().toLowerCase()),
  );

  async function run(action: () => Promise<string>) {
    setBusy(true);
    setError(null);
    setMessage(null);

    try {
      setMessage(await action());
      await refreshMe();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  function redeem(event: FormEvent) {
    event.preventDefault();
    void run(async () => {
      const membership = await api.redeemInviteCode(code);
      setCode("");
      // Load the new membership before switching, so the switch is valid.
      await refreshMe();
      setInstitutionId(membership.institution_id);
      return `You've joined ${names[membership.institution_id] ?? "your school"}.`;
    });
  }

  function requestToJoin(school: Institution) {
    void run(async () => {
      await api.requestToJoin(school.institution_id, classLevel);
      return `Request sent to ${school.name}. A teacher or school admin will verify you. Meanwhile you can keep learning independently.`;
    });
  }

  return (
    <main className="page page-narrow page-open">
      <div className="page-head">
        <h1>My school</h1>
        <p className="muted">
          Join your school to learn from its curriculum. Your independent
          progress stays separate.
        </p>
      </div>

      {message && (
        <div className="notice" role="status">
          {message}
        </div>
      )}
      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {schoolMemberships.length > 0 && (
        <section className="card" aria-labelledby="memberships-heading">
          <h2 id="memberships-heading">Your schools</h2>
          <ul className="plain-list">
            {schoolMemberships.map((item) => (
              <li key={item.membership_id} className="row-between">
                <span>
                  {names[item.institution_id] ?? item.institution_id}
                  {classNote(item) && (
                    <span className="muted"> · Class {classNote(item)}</span>
                  )}
                </span>
                <span className={`status status-${item.status}`}>
                  {STATUS_LABEL[item.status]}
                </span>
              </li>
            ))}
          </ul>
          {schoolMemberships.some((item) => item.status === "suspended") && (
            <p className="muted">
              While your school has you suspended you can keep learning on your
              own in Tinsel Independent. Your school progress is kept. Speak to
              your school to be reinstated.
            </p>
          )}
        </section>
      )}

      <section className="card" aria-labelledby="code-heading">
        <h2 id="code-heading">Have an invite code?</h2>
        <p className="muted">A code from your teacher lets you join straight away.</p>
        <form className="inline-form" onSubmit={redeem}>
          <label className="field">
            <span>Invite code</span>
            <input
              value={code}
              onChange={(event) => setCode(event.target.value)}
              placeholder="ABCD-EFGH"
              autoComplete="off"
              maxLength={32}
            />
          </label>
          <button className="button" type="submit" disabled={busy || !code.trim()}>
            Join
          </button>
        </form>
      </section>

      <section className="card" aria-labelledby="find-heading">
        <h2 id="find-heading">Find your school</h2>
        <p className="muted">
          No code? Ask to join and a teacher will approve you.
        </p>
        <label className="field">
          <span>Your class at this school</span>
          <select
            value={classLevel}
            onChange={(event) => setClassLevel(event.target.value as ClassLevel | "")}
          >
            <option value="">Not sure yet</option>
            {CLASS_LEVELS.map((level) => (
              <option key={level} value={level}>
                {CLASS_LABEL[level]}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>School name</span>
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Start typing"
          />
        </label>
        {matches.length > 0 ? (
          <ul className="plain-list">
            {matches.map((school) => (
              <li key={school.institution_id} className="row-between">
                <span>{school.name}</span>
                <button
                  className="button button-secondary"
                  disabled={busy}
                  onClick={() => requestToJoin(school)}
                >
                  Ask to join
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">
            School not listed? It isn't on Tinsel yet.
          </p>
        )}
      </section>
    </main>
  );
}
