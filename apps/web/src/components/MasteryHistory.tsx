import { useState } from "react";
import { Link } from "react-router";

import type { ConceptMastery, MasteryPoint } from "../api/types";
import { BAND_LABEL } from "../lib/bands";
import {
  lastWeekChanges,
  weekCounts,
  type StartedBand,
  type WeekCounts,
} from "../lib/masteryHistory";
import { BandPill } from "./BandPill";

// Bottom to top in a column; mastered sits on the baseline so its growth reads.
const BANDS: StartedBand[] = ["mastered", "developing", "needs_work"];
const MAX_CHANGES = 5;

function dayLabel(at: number): string {
  return new Date(at * 1000).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
  });
}

/** The learner's bands week by week, and what moved in the last seven days. */
export function MasteryHistory({
  points,
  concepts,
}: {
  points: MasteryPoint[];
  concepts: ConceptMastery[];
}) {
  const byId = new Map(concepts.map((item) => [item.concept_id, item]));
  const ids = new Set(byId.keys());
  const weeks = weekCounts(points, ids);

  if (weeks.length === 0) {
    return null;
  }

  const changes = lastWeekChanges(points, ids);
  const hidden = changes.length - MAX_CHANGES;

  return (
    <>
      {weeks.length > 1 ? (
        // A different subject may have more or fewer weeks: start on today again.
        <WeekChart key={weeks.length} weeks={weeks} />
      ) : (
        <p className="muted">
          Your week-by-week chart appears here after your first week.
        </p>
      )}

      <div className="history-changes">
        <h3>Last 7 days</h3>
        {changes.length === 0 ? (
          <p className="muted">
            Nothing has moved this week. Answer some questions to update your
            progress.
          </p>
        ) : (
          <ul className="concept-list">
            {changes.slice(0, MAX_CHANGES).map(({ conceptId, from, to }) => (
              <li key={conceptId}>
                <Link
                  className="concept-row"
                  to={`/concepts/${encodeURIComponent(conceptId)}`}
                >
                  <span className="concept-row-main">
                    <span className="concept-row-name">
                      {byId.get(conceptId)?.name}
                    </span>
                    <span className="muted">
                      {from === "not_started"
                        ? "New this week"
                        : `Was ${BAND_LABEL[from].toLowerCase()}`}
                    </span>
                  </span>
                  <BandPill band={to} />
                </Link>
              </li>
            ))}
          </ul>
        )}
        {hidden > 0 && (
          <p className="muted">
            And {hidden} more {hidden === 1 ? "concept" : "concepts"}, in the list
            below.
          </p>
        )}
      </div>
    </>
  );
}

/**
 * One column per week. Hovering, focusing or tapping a column puts its counts
 * in the line underneath, which is also the legend; it starts on today.
 */
function WeekChart({ weeks }: { weeks: WeekCounts[] }) {
  const last = weeks.length - 1;
  const [chosen, setChosen] = useState(last);
  const shown = Math.min(chosen, last);
  const tallest = Math.max(...weeks.map((week) => week.total));
  const label = (index: number) =>
    index === last ? "Today" : dayLabel(weeks[index].at);

  return (
    <div className="history-chart">
      <p className="muted">The concepts you've started, week by week.</p>
      <div className="history-columns" role="group" aria-label="Concepts started, by week">
        {weeks.map((week, index) => (
          <button
            key={week.at}
            type="button"
            className="history-column"
            aria-pressed={index === shown}
            aria-label={`${label(index)}: ${BANDS.map(
              (band) => `${week.counts[band]} ${BAND_LABEL[band].toLowerCase()}`,
            ).join(", ")}`}
            onClick={() => setChosen(index)}
            onFocus={() => setChosen(index)}
            onMouseEnter={() => setChosen(index)}
          >
            <span className="history-plot">
              <span
                className="history-stack"
                style={{ height: `${(week.total / tallest) * 100}%` }}
              >
                {BANDS.filter((band) => week.counts[band] > 0).map((band) => (
                  <span
                    key={band}
                    className={`history-part progress-seg-${band}`}
                    style={{ flexGrow: week.counts[band] }}
                  />
                ))}
              </span>
            </span>
            {/* Every other date, counting back from today, so they never collide. */}
            <span className="history-date">
              {(last - index) % 2 === 0 ? label(index) : ""}
            </span>
          </button>
        ))}
      </div>
      <p className="history-readout">
        <strong>{label(shown)}</strong>
        {BANDS.map((band) => (
          <span key={band}>
            <i className={`progress-dot progress-dot-${band}`} aria-hidden="true" />
            {weeks[shown].counts[band]} {BAND_LABEL[band].toLowerCase()}
          </span>
        ))}
      </p>
    </div>
  );
}
