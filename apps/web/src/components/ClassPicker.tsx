import { useState } from "react";

import type { ClassLevel } from "../api/types";
import { CLASS_LABEL, CLASS_LEVELS } from "../lib/classes";
import { INDEPENDENT, useLearner } from "../session/learner";

/**
 * Choose or change the learner's class. Shown as a prompt until a class is
 * chosen, then as a one-line summary with a Change button. Picking a class
 * saves it straight away: learners expected the choice itself to take effect.
 *
 * In Tinsel Independent the choice applies at once. In a school it waits for a
 * teacher to confirm, and the learner is taught at the requested class meanwhile.
 */
export function ClassPicker() {
  const { api, studentMembership, refreshMe, institutionId, role } = useLearner();
  const [editing, setEditing] = useState(false);
  const [choice, setChoice] = useState<ClassLevel | "">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Staff are taught at no class, even if they also hold a student membership.
  if (!studentMembership || role !== "student") {
    return null;
  }

  const confirmed = studentMembership.class_level;
  const requested = studentMembership.requested_class_level;
  const inSchool = institutionId !== INDEPENDENT;
  const hasClass = Boolean(confirmed || requested);

  async function save(level: ClassLevel | "") {
    setChoice(level);

    if (!level || !studentMembership) {
      return;
    }

    setBusy(true);
    setError(null);

    try {
      await api.chooseClass(studentMembership.membership_id, level);
      await refreshMe();
      setEditing(false);
    } catch (exc) {
      const detail = exc instanceof Error ? exc.message : "";
      setError(
        `We couldn't save your class${detail ? ` (${detail})` : ""}. Please try again.`,
      );
    } finally {
      setBusy(false);
    }
  }

  if (hasClass && !editing) {
    return (
      <div className="class-summary" role="status">
        <span>
          Class: <strong>{CLASS_LABEL[(confirmed || requested) as ClassLevel]}</strong>
          {requested && (
            <span className="muted">
              {" "}
              ·{" "}
              {confirmed
                ? `${CLASS_LABEL[requested]} is waiting for your teacher to confirm`
                : "waiting for your teacher to confirm"}
            </span>
          )}
        </span>
        <button
          className="link-button"
          onClick={() => {
            setChoice(requested || confirmed);
            setEditing(true);
          }}
        >
          Change class
        </button>
      </div>
    );
  }

  return (
    <section className="card class-picker" aria-labelledby="class-heading">
      <h2 id="class-heading">
        {hasClass ? "Change your class" : "Which class are you in?"}
      </h2>
      <p className="muted">
        {inSchool
          ? "Your teacher will confirm it. Until then we'll teach at the class you choose."
          : "We'll start your recommendations at this class. You can change it any time."}
      </p>
      <div className="inline-form">
        <label className="field">
          <span>Class</span>
          <select
            value={choice}
            disabled={busy}
            onChange={(event) => void save(event.target.value as ClassLevel | "")}
          >
            <option value="" disabled>
              Choose your class
            </option>
            {CLASS_LEVELS.map((level) => (
              <option key={level} value={level}>
                {CLASS_LABEL[level]}
              </option>
            ))}
          </select>
        </label>
        {busy && (
          <span className="muted" role="status">
            Saving…
          </span>
        )}
        {hasClass && !busy && (
          <button
            className="button button-secondary"
            type="button"
            onClick={() => setEditing(false)}
          >
            Cancel
          </button>
        )}
      </div>
      {error && (
        <p className="notice notice-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
