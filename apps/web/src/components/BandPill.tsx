import type { Band } from "../api/types";
import { BAND_LABEL } from "../lib/bands";

export function BandPill({ band }: { band: Band }) {
  return <span className={`band band-${band}`}>{BAND_LABEL[band]}</span>;
}

