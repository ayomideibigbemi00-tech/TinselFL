import { describe, expect, it } from "vitest";

import { CONCEPTS } from "../test/fakeApi";
import { unmetPrerequisites } from "./bands";

describe("unmetPrerequisites", () => {
  it("lists prerequisites that are not mastered", () => {
    const longDivision = CONCEPTS[2];

    expect(unmetPrerequisites(longDivision, CONCEPTS).map((c) => c.concept_id)).toEqual([
      "short_division",
    ]);
  });

  it("leaves out earlier-class concepts presumed known from the learner's class", () => {
    const concepts = CONCEPTS.map((item) =>
      item.concept_id === "short_division"
        ? { ...item, band: "not_started" as const, attempts: 0, presumed: true }
        : item,
    );

    expect(unmetPrerequisites(concepts[2], concepts)).toEqual([]);
  });
});
