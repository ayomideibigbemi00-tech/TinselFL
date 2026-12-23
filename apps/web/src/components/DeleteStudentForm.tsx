import { useId, useState, type FormEvent } from "react";

/**
 * Asks a school admin to type the student's name before deleting their data,
 * because it cannot be undone and the rows of a class look alike.
 */
export function DeleteStudentForm({
  name,
  busy,
  onDelete,
  onCancel,
}: {
  name: string;
  busy: boolean;
  onDelete: () => void;
  onCancel: () => void;
}) {
  const [typed, setTyped] = useState("");
  const headingId = useId();
  const matches = tidy(typed) === tidy(name);

  function submit(event: FormEvent) {
    event.preventDefault();

    if (matches && !busy) {
      onDelete();
    }
  }

  return (
    <form className="delete-form" aria-labelledby={headingId} onSubmit={submit}>
      <p id={headingId}>
        <b>Delete {name}'s data from this school?</b>
      </p>
      <p className="muted">
        Their answers, progress, question reports and class here are removed for
        good, and they leave the school. This can't be undone. Their own Tinsel
        account and independent learning stay. To pause a student instead,
        suspend them.
      </p>
      <label className="field">
        <span>Type {name} to confirm</span>
        <input
          value={typed}
          autoComplete="off"
          autoFocus
          onChange={(event) => setTyped(event.target.value)}
        />
      </label>
      <span className="actions">
        <button className="button button-danger" disabled={busy || !matches}>
          Delete data
        </button>
        <button
          type="button"
          className="button button-secondary"
          disabled={busy}
          onClick={onCancel}
        >
          Cancel
        </button>
      </span>
    </form>
  );
}

function tidy(text: string): string {
  return text.trim().replace(/\s+/g, " ").toLowerCase();
}
