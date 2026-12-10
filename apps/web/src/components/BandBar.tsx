import type { Band, BandCounts } from "../api/types";
import { BAND_LABEL } from "../lib/bands";

const ORDER: Band[] = ["mastered", "developing", "needs_work", "not_started"];

/** Counts of concepts (or student-concepts) in each band, as one bar. */
export function BandBar({
  counts,
  showLegend = true,
}: {
  counts: BandCounts;
  showLegend?: boolean;
}) {
  const total = ORDER.reduce((sum, band) => sum + counts[band], 0);
  const summary = ORDER.filter((band) => counts[band] > 0)
    .map((band) => `${counts[band]} ${BAND_LABEL[band].toLowerCase()}`)
    .join(", ");

  return (
    <div className="band-bar-wrap">
      <div className="band-bar" role="img" aria-label={summary || "Nothing yet"}>
        {total > 0 &&
          ORDER.filter((band) => counts[band] > 0).map((band) => (
            <span
              key={band}
              className={`band-bar-part band-fill-${band}`}
              style={{ flexGrow: counts[band] }}
            />
          ))}
      </div>
      {showLegend && (
        <ul className="band-legend" aria-hidden="true">
          {ORDER.filter((band) => counts[band] > 0).map((band) => (
            <li key={band}>
              <i className={`band-fill-${band}`} />
              {counts[band]} {BAND_LABEL[band].toLowerCase()}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
