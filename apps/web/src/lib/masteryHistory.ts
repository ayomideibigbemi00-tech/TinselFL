import type { Band, MasteryPoint } from "../api/types";

export type StartedBand = Exclude<Band, "not_started">;

export interface WeekCounts {
  at: number;
  counts: Record<StartedBand, number>;
  total: number;
}

export interface BandChange {
  conceptId: string;
  from: Band;
  to: StartedBand;
}

const RANK: Record<Band, number> = {
  not_started: 0,
  needs_work: 1,
  developing: 2,
  mastered: 3,
};

/** How many of `conceptIds` were in each band at each point. Points before
 * the first of them was started are left out. */
export function weekCounts(
  points: MasteryPoint[],
  conceptIds: Set<string>,
): WeekCounts[] {
  return points
    .map(({ at, bands }) => {
      const counts = { mastered: 0, developing: 0, needs_work: 0 };
      let total = 0;

      for (const [conceptId, band] of Object.entries(bands)) {
        if (conceptIds.has(conceptId)) {
          counts[band] += 1;
          total += 1;
        }
      }

      return { at, counts, total };
    })
    .filter((week) => week.total > 0);
}

/**
 * Concepts whose band differs between the last two points (seven days apart).
 * Steps up come first, then newly started concepts, then steps down.
 */
export function lastWeekChanges(
  points: MasteryPoint[],
  conceptIds: Set<string>,
): BandChange[] {
  const latest = points.at(-1);

  if (!latest) {
    return [];
  }

  const before = points.at(-2)?.bands ?? {};
  const group = ({ from, to }: BandChange) =>
    from === "not_started" ? 1 : RANK[to] > RANK[from] ? 0 : 2;

  return Object.entries(latest.bands)
    .filter(([conceptId]) => conceptIds.has(conceptId))
    .map(([conceptId, to]) => ({
      conceptId,
      from: before[conceptId] ?? ("not_started" as const),
      to,
    }))
    .filter(({ from, to }) => from !== to)
    .sort((a, b) => group(a) - group(b) || RANK[b.to] - RANK[a.to]);
}
