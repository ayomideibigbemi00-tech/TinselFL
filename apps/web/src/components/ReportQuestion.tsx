import { useState, type FormEvent } from "react";

import type { QuestionReportReason } from "../api/types";
import { MAX_REPORT_NOTE, REPORT_REASONS } from "../lib/questionReports";
import { INDEPENDENT, useLearner } from "../session/learner";

/**
 * "Report a problem with this question": a small link that opens a short
 * form. It is its own form (not inside the answer form), so pressing Enter in
 * the note never submits an answer.
 */
export function ReportQuestion({ questionId }: { questionId: string }) {
  const { api, learnerId, institutionId } = useLearner();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<QuestionReportReason | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<"new" | "again" | null>(null);
  const who = institutionId === INDEPENDENT ? "The Tinsel team" : "Your teacher";

  async function send(event: FormEvent) {
    event.preventDefault();

    if (!reason) {
      return;
    }

    setBusy(true);

    try {
      const receipt = await api.reportQuestion(learnerId, questionId, reason, note.trim());
      setSent(receipt.already_reported ? "again" : "new");
      setError(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  if (sent) {
    return (
      <p className="report-question-done muted" role="status">
        {sent === "again"
          ? "You've already reported this question. "
          : "Thanks for telling us. "}
        {who} will check it.
      </p>
    );
  }

  if (!open) {
    return (
      <p className="report-question-open">
        <button type="button" className="link-button" onClick={() => setOpen(true)}>
          Report a problem with this question
        </button>
      </p>
    );
  }

  return (
    <form className="report-question" onSubmit={send}>
      <fieldset className="choices">
        <legend>What's wrong with this question?</legend>
        {REPORT_REASONS.map((item) => (
          <label
            key={item.value}
            className={`choice${reason === item.value ? " choice-selected" : ""}`}
          >
            <input
              type="radio"
              name="report-reason"
              value={item.value}
              checked={reason === item.value}
              onChange={() => setReason(item.value)}
            />
            {item.label}
          </label>
        ))}
      </fieldset>
      <label className="field">
        <span>Tell us more (optional)</span>
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          maxLength={MAX_REPORT_NOTE}
          rows={3}
        />
      </label>
      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}
      <div className="actions">
        <button className="button" type="submit" disabled={busy || !reason}>
          Send report
        </button>
        <button type="button" className="link-button" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}
