import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router";

import type {
  Band,
  ConceptMastery,
  MasteryPoint,
  PerformanceTrend,
  Subject,
} from "../api/types";
import { BandPill } from "../components/BandPill";
import { MasteryHistory } from "../components/MasteryHistory";
import { SubjectPicker } from "../components/SubjectPicker";
import { BAND_LABEL } from "../lib/bands";
import { CLASS_LABEL } from "../lib/classes";
import { useLearner } from "../session/learner";

type Filter = "started" | Band | "all";

const BAND_ORDER: Record<Band, number> = {
  needs_work: 0,
  developing: 1,
  mastered: 2,
  not_started: 3,
};

const TREND_COPY: Record<
  PerformanceTrend["trend"],
  { label: string; tone: "ok" | "neutral" | "warn"; note: string }
> = {
  improving: {
    label: "Improving",
    tone: "ok",
    note: "Your recent answers are stronger than your earlier ones. Keep going.",
  },
  stable: {
    label: "Steady",
    tone: "neutral",
    note: "Your recent answers are consistent with your earlier ones.",
  },
  declining: {
    label: "Needs a closer look",
    tone: "warn",
    note: "Recent questions have been tougher. Revisit a lesson or worked example before trying more.",
  },
  insufficient_data: {
    label: "Building up",
    tone: "neutral",
    note: "Answer a few more questions to see your recent trend.",
  },
};

/**
 * The learner's progress: mastery now, and how it has changed. Bands and
 * qualitative trends only, never raw mastery numbers or streaks.
 */
export function ProgressPage() {
  const {
    api,
    learnerId,
    institutionId,
    classLevel,
    subjectId: chosenFieldId,
  } = useLearner();
  const [concepts, setConcepts] = useState<ConceptMastery[] | null>(null);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [trend, setTrend] = useState<PerformanceTrend | null>(null);
  // null: not loaded, or the API couldn't give it (the rest still shows).
  const [history, setHistory] = useState<MasteryPoint[] | null>(null);
  const [filter, setFilter] = useState<Filter>("started");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setError(null);
    setConcepts(null);
    setTrend(null);
    setHistory(null);

    Promise.all([
      api.masteryMap(learnerId),
      api.performanceTrend(learnerId).catch(() => null),
      api.subjects(),
      api.masteryHistory(learnerId).catch(() => null),
    ])
      .then(([conceptList, trendReport, subjectList, historyReport]) => {
        if (!cancelled) {
          setConcepts(conceptList);
          setTrend(trendReport);
          setHistory(historyReport?.points ?? null);
          setSubjects(subjectList);
          setError(null);
        }
      })
      .catch((exc: Error) => {
        if (!cancelled) {
          setError(exc.message);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, learnerId, institutionId, classLevel]);

  const scoped = useMemo(() => {
    if (!concepts) {
      return [];
    }

    if (!chosenFieldId || subjects.length === 0) {
      return concepts;
    }

    const fieldSubjectIds = new Set(
      subjects
        .filter((subject) => subject.field_id === chosenFieldId)
        .map((subject) => subject.subject_id),
    );
    const matching = concepts.filter((item) =>
      fieldSubjectIds.has(item.subject_id),
    );
    return matching.length > 0 ? matching : concepts;
  }, [concepts, subjects, chosenFieldId]);

  const counts = useMemo(() => {
    const totals: Record<Band, number> = {
      mastered: 0,
      developing: 0,
      needs_work: 0,
      not_started: 0,
    };

    for (const item of scoped) {
      totals[item.band] += 1;
    }

    return totals;
  }, [scoped]);

  const startedCount =
    counts.mastered + counts.developing + counts.needs_work;

  const visible = useMemo(() => {
    const list =
      filter === "all"
        ? scoped
        : filter === "started"
          ? scoped.filter((item) => item.band !== "not_started")
          : scoped.filter((item) => item.band === filter);

    return [...list].sort(
      (a, b) => BAND_ORDER[a.band] - BAND_ORDER[b.band],
    );
  }, [scoped, filter]);

  const total = scoped.length;
  const pct = (n: number) => (total > 0 ? `${(n / total) * 100}%` : "0%");
  const trendInfo = trend ? TREND_COPY[trend.trend] : null;

  return (
    <main className="page page-open">
      <div className="page-head">
        <h1>Your progress</h1>
        {concepts && total > 0 && (
          <p className="muted">
            {counts.mastered} of {total} concepts mastered
            {counts.needs_work > 0 &&
              ` · ${counts.needs_work === 1 ? "1 gap needs" : `${counts.needs_work} gaps need`} work`}
          </p>
        )}
        <SubjectPicker />
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          {error}
        </div>
      )}

      {!concepts && !error && <p className="muted">Loading…</p>}

      {concepts && total === 0 && (
        <section className="card">
          <p className="muted">
            No curriculum yet. Your progress will appear here once subjects are
            loaded.
          </p>
        </section>
      )}

      {concepts && total > 0 && (
        <>
          <section className="card progress-overview" aria-labelledby="overview-heading">
            <h2 id="overview-heading">Overview</h2>
            <div
              className="progress-bar"
              role="img"
              aria-label={`${counts.mastered} mastered, ${counts.developing} developing, ${counts.needs_work} needs work, ${counts.not_started} not started`}
            >
              {counts.mastered > 0 && (
                <span
                  className="progress-seg progress-seg-mastered"
                  style={{ width: pct(counts.mastered) }}
                />
              )}
              {counts.developing > 0 && (
                <span
                  className="progress-seg progress-seg-developing"
                  style={{ width: pct(counts.developing) }}
                />
              )}
              {counts.needs_work > 0 && (
                <span
                  className="progress-seg progress-seg-needs_work"
                  style={{ width: pct(counts.needs_work) }}
                />
              )}
            </div>
            <dl className="progress-legend">
              {(["mastered", "developing", "needs_work", "not_started"] as const).map(
                (band) => (
                  <div key={band} className="progress-legend-item">
                    <dt>
                      <span
                        className={`progress-dot progress-dot-${band}`}
                        aria-hidden="true"
                      />
                      {BAND_LABEL[band]}
                    </dt>
                    <dd>{counts[band]}</dd>
                  </div>
                ),
              )}
            </dl>
          </section>

          <section className="card progress-overview" aria-labelledby="history-heading">
            <h2 id="history-heading">How it has changed</h2>
            {history ? (
              <MasteryHistory points={history} concepts={scoped} />
            ) : (
              <p className="muted">
                Your week-by-week history isn't available right now.
              </p>
            )}
            {trendInfo && (
              <div className="progress-trend">
                <div className="progress-trend-head">
                  <span className="progress-trend-label">Recent trend</span>
                  <span className={`progress-trend-pill progress-trend-${trendInfo.tone}`}>
                    {trendInfo.label}
                  </span>
                </div>
                <p className="muted">{trendInfo.note}</p>
              </div>
            )}
          </section>

          <section className="card" aria-labelledby="concepts-heading">
            <div className="card-head">
              <h2 id="concepts-heading">Concepts</h2>
              <Link to="/learn">Browse all topics</Link>
            </div>

            <div className="progress-filters" role="group" aria-label="Filter concepts">
              {(
                [
                  ["started", `Started (${startedCount})`],
                  ["needs_work", `${BAND_LABEL.needs_work} (${counts.needs_work})`],
                  ["developing", `${BAND_LABEL.developing} (${counts.developing})`],
                  ["mastered", `${BAND_LABEL.mastered} (${counts.mastered})`],
                  ["all", `All (${total})`],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  className={`progress-filter${filter === key ? " progress-filter-active" : ""}`}
                  aria-pressed={filter === key}
                  onClick={() => setFilter(key)}
                >
                  {label}
                </button>
              ))}
            </div>

            {visible.length === 0 ? (
              <div className="progress-empty">
                <p className="muted">
                  {filter === "started"
                    ? "You haven't started any concepts yet. Pick a concept to begin."
                    : "No concepts in this band yet."}
                </p>
                {filter === "started" && (
                  <Link className="button" to="/learn">
                    Start learning
                  </Link>
                )}
              </div>
            ) : (
              <ul className="concept-list">
                {visible.map((concept) => (
                  <li key={concept.concept_id}>
                    <Link
                      className="concept-row"
                      to={`/concepts/${encodeURIComponent(concept.concept_id)}`}
                    >
                      <span className="concept-row-main">
                        <span className="concept-row-name">{concept.name}</span>
                        <span className="muted">
                          {[
                            concept.class_level ? CLASS_LABEL[concept.class_level] : "",
                            concept.attempts === 0
                              ? "Not tried yet"
                              : concept.attempts === 1
                                ? "1 answer"
                                : `${concept.attempts} answers`,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </span>
                      </span>
                      <BandPill band={concept.band} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
}
