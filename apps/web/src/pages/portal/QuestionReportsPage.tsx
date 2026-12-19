import { useCallback, useState } from "react";
import { Link } from "react-router";

import type { QuestionReport } from "../../api/types";
import { classLabel } from "../../lib/classes";
import { REPORT_REASON_LABEL } from "../../lib/questionReports";
import { dateLabel } from "../../lib/time";
import { isSchoolStaff, useLearner } from "../../session/learner";
import { NotStaff } from "./TeachPage";
import { useLoad } from "./useLoad";

type Scope = "school" | "independent";
type Shown = "open" | "closed";

/**
 * Questions learners reported as wrong or unclear. "school": teachers (their
 * classes) and school admins (every class). "independent": Tinsel admins,
 * for Tinsel Independent learners only. Shows the class, never who reported.
 */
export function QuestionReportsPage({ scope }: { scope: Scope }) {
  const { api, role, institutionId, me } = useLearner();
  const allowed =
    scope === "school" ? isSchoolStaff(role, institutionId) : me.account.is_platform_admin;
  const [shown, setShown] = useState<Shown>("open");
  const load = useCallback(
    () =>
      scope === "school"
        ? api.questionReports(shown)
        : api.independentQuestionReports(shown),
    [api, scope, shown],
  );
  const { data: reports, error, reload } = useLoad(load, allowed);
  const [busy, setBusy] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function close(report: QuestionReport, outcome: "fixed" | "dismissed") {
    setBusy(report.report_id);
    setActionError(null);

    try {
      if (scope === "school") {
        await api.closeQuestionReport(report.report_id, outcome);
      } else {
        await api.closeIndependentQuestionReport(report.report_id, outcome);
      }
      await reload();
    } catch (exc) {
      setActionError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  }

  if (!allowed) {
    return scope === "school" ? (
      <NotStaff />
    ) : (
      <main className="page page-narrow">
        <div className="page-head">
          <h1>Reported questions</h1>
          <p className="muted">This page is for Tinsel staff.</p>
        </div>
      </main>
    );
  }

  const intro =
    scope === "independent"
      ? "Questions Tinsel Independent learners flagged. Schools' reports stay with each school."
      : role === "school_admin"
        ? "Questions your students flagged as wrong or unclear, from every class."
        : "Questions students in your classes flagged as wrong or unclear.";

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">
          {scope === "school" ? (
            <Link to="/teach">Your classes</Link>
          ) : (
            <Link to="/platform">Tinsel admin</Link>
          )}
        </p>
        <h1>
          {scope === "school"
            ? "Reported questions"
            : "Reported questions: Independent learners"}
        </h1>
        <p className="muted">
          {intro} You see the class, not who sent it. Mark a report fixed once the
          question is corrected, or "No change needed" if the question is right.
        </p>
        <div className="tabs" role="tablist" aria-label="Which reports">
          {(["open", "closed"] as const).map((item) => (
            <button
              key={item}
              role="tab"
              aria-selected={shown === item}
              className="tab"
              onClick={() => setShown(item)}
            >
              {item === "open" ? "Open" : "Closed"}
            </button>
          ))}
        </div>
      </div>

      {(error || actionError) && (
        <div className="notice notice-error" role="alert">
          {actionError ?? error}
        </div>
      )}

      {reports === null && !error && <p className="muted">Loading…</p>}

      {reports !== null && reports.length === 0 && (
        <p className="muted">
          {shown === "open" ? "No open reports. Nothing to check." : "No closed reports yet."}
        </p>
      )}

      {reports !== null && reports.length > 0 && (
        <ul className="report-list">
          {reports.map((report) => (
            <li key={report.report_id} className="card report-item">
              <p className="eyebrow">
                {report.concept_name} · {classLabel(report.class_level)} · Reported{" "}
                {dateLabel(report.created_at)}
              </p>
              <h3>{report.prompt}</h3>
              <dl>
                {report.options.length > 0 && (
                  <>
                    <dt>Options</dt>
                    <dd>{report.options.join(" · ")}</dd>
                  </>
                )}
                <dt>Tinsel's answer</dt>
                <dd>{report.correct_answer || "(none)"}</dd>
                <dt>Student's answer</dt>
                <dd>{report.submitted_answer || "Not answered yet"}</dd>
                <dt>Problem</dt>
                <dd>{REPORT_REASON_LABEL[report.reason]}</dd>
                {report.note && (
                  <>
                    <dt>Student's note</dt>
                    <dd>{report.note}</dd>
                  </>
                )}
                {report.from_template && (
                  <>
                    <dt>Note</dt>
                    <dd>
                      Made from a template, so other students get different numbers.
                    </dd>
                  </>
                )}
                {report.status !== "open" && (
                  <>
                    <dt>Closed</dt>
                    <dd>
                      {report.status === "fixed" ? "Fixed" : "No change needed"},{" "}
                      {dateLabel(report.closed_at)}
                    </dd>
                  </>
                )}
              </dl>
              {report.status === "open" && (
                <div className="report-actions">
                  <button
                    className="button button-small"
                    disabled={busy !== null}
                    onClick={() => void close(report, "fixed")}
                  >
                    Mark fixed
                  </button>
                  <button
                    className="button button-small button-secondary"
                    disabled={busy !== null}
                    onClick={() => void close(report, "dismissed")}
                  >
                    No change needed
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
