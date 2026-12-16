import { useState, type FormEvent } from "react";

import { useLearner } from "../session/learner";

/** Asked once, when the login provider gave Tinsel no name. */
export function NamePrompt() {
  const { api, refreshMe } = useLearner();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(event: FormEvent) {
    event.preventDefault();

    if (!name.trim()) {
      return;
    }

    setBusy(true);
    setError(null);

    try {
      await api.updateProfile(name);
      await refreshMe();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not save your name");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card name-prompt" aria-labelledby="name-heading">
      <h2 id="name-heading">What should we call you?</h2>
      <form className="inline-form" onSubmit={save}>
        <label className="field">
          <span>Your name</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            autoComplete="name"
            maxLength={80}
          />
        </label>
        <button className="button" type="submit" disabled={busy || !name.trim()}>
          Save
        </button>
      </form>
      {error && (
        <p className="notice notice-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
