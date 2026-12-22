import { useCallback, useState } from "react";
import { Link } from "react-router";

import type { ContentStatus, InstitutionSummary } from "../../api/types";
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
          Member counts only. Each school's learning records stay in its own database,
          and Tinsel staff don't see them.
        </p>
        <p>
          <Link to="/platform/reports">Reported questions from Independent learners</Link>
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
            Suspending a school stops its members acting in it until you reinstate it.
            Nothing is deleted.
          </p>
        </section>
      )}

      <ContentWorkerCard />
      <ErrorsCard />
    </main>
  );
}

const CONTENT_COLUMNS: [ContentStatus, string][] = [
  ["reused", "Reused"],
  ["queued", "Waiting"],
  ["running", "Being written"],
  ["done", "Written"],
  ["failed", "Failed"],
  ["unsupported", "Waiting to be switched on"],
];

/** Topics from schools' confirmed schemes of work, and the worker that
 * writes them. Counts only. */
function ContentWorkerCard() {
  const { api } = useLearner();
  const load = useCallback(() => api.contentJobs(), [api]);
  const { data, error, reload } = useLoad(load, true);
  const [message, setMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function act(action: () => Promise<string>) {
    setBusy(true);
    setMessage(null);
    setActionError(null);

    try {
      setMessage(await action());
      await reload();
    } catch (exc) {
      setActionError(exc instanceof Error ? exc.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  const failed = (data?.schools ?? []).reduce(
    (sum, item) => sum + item.counts.failed,
    0,
  );

  return (
    <section className="card" aria-labelledby="content-heading">
      <h2 id="content-heading">Lessons from schools' schemes of work</h2>
      <p className="muted">
        Topics Tinsel already teaches are copied in at once. The rest are written by the
        content worker, which runs every 30 minutes and stops for the day when the free
        AI allowance runs out.
      </p>
      {(error || actionError) && (
        <div className="notice notice-error" role="alert">
          {actionError ?? error}
        </div>
      )}
      {message && (
        <div className="notice" role="status">
          {message}
        </div>
      )}
      {data === null && !error && <p className="muted">Loading…</p>}
      {data !== null && data.schools.length === 0 && (
        <p className="muted">No scheme of work has been confirmed yet.</p>
      )}
      {data !== null && data.schools.length > 0 && (
        <div className="grid-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Institution</th>
                {CONTENT_COLUMNS.map(([key, label]) => (
                  <th scope="col" key={key}>
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.schools.map((item) => (
                <tr key={item.institution_id}>
                  <th scope="row">{item.name}</th>
                  {CONTENT_COLUMNS.map(([key]) => (
                    <td key={key}>{item.counts[key]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data !== null && (
        <p className="inline-form">
          <button
            className="button button-small"
            disabled={busy || !data.run_now_available}
            onClick={() => void act(async () => (await api.runContentWorker()).message)}
          >
            Run now
          </button>
          {failed > 0 && (
            <button
              className="button button-secondary button-small"
              disabled={busy}
              onClick={() =>
                void act(async () => {
                  const { requeued } = await api.requeueFailedContent();
                  return `${requeued} topics are waiting again.`;
                })
              }
            >
              Try failed topics again
            </button>
          )}
        </p>
      )}
      {data !== null && !data.run_now_available && (
        <p className="muted small">
          Run now needs a GitHub key on the server (TINSEL_GITHUB_TOKEN). Until then the
          worker still runs every 30 minutes.
        </p>
      )}
    </section>
  );
}

/** A time such as "19 Dec, 10:42" from a Unix time in seconds. */
function whenLabel(timestamp: number): string {
  return new Date(timestamp * 1000).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** Unexpected API errors, newest first. A tester who saw "Reference: X"
 * can be matched to a row here and to the full error in the server log. */
function ErrorsCard() {
  const { api } = useLearner();
  const load = useCallback(() => api.apiErrors(), [api]);
  const { data, error, reload } = useLoad(load, true);

  return (
    <section className="card" aria-labelledby="errors-heading">
      <h2 id="errors-heading">Recent errors</h2>
      <p className="muted">
        Things that went wrong on Tinsel's side. The full details are in the server log
        under the same reference.
      </p>
      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}
      {data === null && !error && <p className="muted">Loading…</p>}
      {data !== null && data.length === 0 && <p className="muted">No errors. All good.</p>}
      {data !== null && data.length > 0 && (
        <div className="grid-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">When</th>
                <th scope="col">Reference</th>
                <th scope="col">Request</th>
                <th scope="col">Error</th>
                <th scope="col">Where</th>
              </tr>
            </thead>
            <tbody>
              {data.map((item) => (
                <tr key={item.error_id}>
                  <td>{whenLabel(item.occurred_at)}</td>
                  <th scope="row">{item.error_id}</th>
                  <td>
                    <code>
                      {item.method} {item.route}
                    </code>
                  </td>
                  <td>{item.error_type}</td>
                  <td>
                    <code>{item.location}</code>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data !== null && (
        <p className="inline-form">
          <button
            className="button button-secondary button-small"
            onClick={() => void reload()}
          >
            Refresh
          </button>
        </p>
      )}
    </section>
  );
}
