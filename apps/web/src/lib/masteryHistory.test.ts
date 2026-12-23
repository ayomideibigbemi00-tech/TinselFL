import { describe, expect, it } from "vitest";

import type { MasteryPoint } from "../api/types";
import { lastWeekChanges, weekCounts } from "./masteryHistory";

const POINTS: MasteryPoint[] = [
  { at: 1, bands: { other: "mastered" } },
  { at: 2, bands: { other: "mastered", a: "needs_work", b: "mastered", c: "developing" } },
  {
    at: 3,
    bands: {
      other: "developing",
      a: "developing",
      b: "developing",
      c: "developing",
      d: "mastered",
    },
  },
];
const IDS = new Set(["a", "b", "c", "d"]);

describe("mastery history", () => {
  it("counts only the chosen subject's concepts, from when one was started", () => {
    expect(weekCounts(POINTS, IDS)).toEqual([
      { at: 2, counts: { mastered: 1, developing: 1, needs_work: 1 }, total: 3 },
      { at: 3, counts: { mastered: 1, developing: 3, needs_work: 0 }, total: 4 },
    ]);
  });

  it("lists steps up, then new concepts, then steps down; unchanged ones are left out", () => {
    expect(lastWeekChanges(POINTS, IDS)).toEqual([
      { conceptId: "a", from: "needs_work", to: "developing" },
      { conceptId: "d", from: "not_started", to: "mastered" },
      { conceptId: "b", from: "mastered", to: "developing" },
    ]);
  });

  it("treats everything as new when there is only one point, and copes with none", () => {
    expect(lastWeekChanges([POINTS[0]], new Set(["other"]))).toEqual([
      { conceptId: "other", from: "not_started", to: "mastered" },
    ]);
    expect(lastWeekChanges([], IDS)).toEqual([]);
  });
});
