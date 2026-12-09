import type { Band } from "../api/types";
import { BAND_LABEL } from "../lib/bands";

export function BandPill({ band }: { band: Band }) {
  return <span className={`band band-${band}`}>{BAND_LABEL[band]}</span>;
}

/** A bar that fills by band, so progress reads without numbers. */
export function BandBar({ band }: { band: Band }) {
  return (
    <div className={`band-bar band-bar-${band}`} aria-hidden="true">
      <div />
    </div>
  );
}
