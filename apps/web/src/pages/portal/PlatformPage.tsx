import { useCallback, useState } from "react";

import type { InstitutionSummary } from "../../api/types";
import { useLearner } from "../../session/learner";
import { useLoad } from "./useLoad";

const STATUS_LABEL = {
  pending: "Waiting for approval",
  active: "Active",
  suspended: "Suspended",
} as const;

/** Tinsel admins: every school with member counts. Never learning records. */
export function PlatformPage() {
  const { api, me } = useLearner();
  const isAdmin = me.account.is_platform_admin;
  const load = useCallback(() => api.institutions(), [api]);
  const { data: institutions, error, reload } = useLoad(load, isAdmin);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function setStatus(item: InstitutionSummary, status: "active" | "suspended") {
    setBusy(true);
    setActionError(null);

    try {
      await api.setInstitutionStatus(item.institution_id, status);
      await reload();
    } catch (exc) {
      setActionError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  if (!isAdmin) {
    return (
      <main className="page page-narrow">
        <div className="page-head">
          <h1>Tinsel admin</h1>
          <p className="muted">This page is for Tinsel staff.</p>
        </div>
      </main>
    );
  }

  const pending = (institutions ?? []).filter((item) => item.status === "pending");
  const others = (institutions ?? []).filter((item) => item.status !== "pending");

  return (
    <main className="page">
      <div className="page-head">
        <p className="eyebrow">Tinsel admin</p>
        <h1>Schools on Tinsel</h1>
        <p className="muted">
          Member counts only. Each school's learning records stay in its own
          database, and Tinsel staff don't see them.
        </p>
      </div>

      {(error || actionError) && (
        <div className="notice notice-error" role="alert">
          {actionError ?? error}
        </div>
      )}

      {institutions === null && !error && <p className="muted">Loading…</p>}

      {pending.length > 0 && (
        <section className="card" aria-labelledby="pending-heading">
          <h2 id="pending-heading">Waiting for approval</h2>
          <ul className="concept-list">
            {pending.map((item) => (
              <li key={item.institution_id} className="gap-row">
                <span className="concept-row-name">{item.name}</span>
                <button
                  className="button button-small"
                  disabled={busy}
                  aria-label={`Approve ${item.name}`}
                  onClick={() => void setStatus(item, "active")}
                >
                  Approve
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {institutions !== null && (
        <section className="card" aria-labelledby="schools-heading">
          <h2 id="schools-heading">All institutions</h2>
          <div className="grid-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Name</th>
                  <th scope="col">Status</th>
                  <th scope="col">Students</th>
                  <th scope="col">Teachers</th>
                  <th scope="col">Admins</th>
                  <th scope="col">Asking to join</th>
                  <th scope="col">
                    <span className="visually-hidden">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {others.map((item) => (
                  <tr key={item.institution_id}>
                    <th scope="row">
                      {item.name}
                      {item.kind === "independent" && (
                        <span className="muted"> · learners without a school</span>
                      )}
                    </th>
                    <td>
                      <span className={`status status-${item.status}`}>
                        {STATUS_LABEL[item.status]}
                      </span>
                    </td>
                    <td>{item.students}</td>
                    <td>{item.teachers}</td>
                    <td>{item.school_admins}</td>
                    <td>{item.pending_requests}</td>
                    <td>
                      {item.kind === "school" && (
                        <button
                          className="button button-secondary button-small"
                          disabled={busy}
                          aria-label={`${item.status === "active" ? "Suspend" : "Reinstate"} ${item.name}`}
                          onClick={() =>
                            void setStatus(
                              item,
                              item.status === "active" ? "suspended" : "active",
                            )
                          }
                        >
                          {item.status === "active" ? "Suspend" : "Reinstate"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted small">
            Suspending a school stops its members acting in it until you
            reinstate it. Nothing is deleted.
          </p>
        </section>
      )}
    </main>
  );
}
