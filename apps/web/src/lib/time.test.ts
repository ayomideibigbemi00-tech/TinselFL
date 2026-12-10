import { describe, expect, it } from "vitest";

import { sinceLabel } from "./time";

describe("sinceLabel", () => {
  const now = 1_000_000_000;

  it("says when a student last answered", () => {
    expect(sinceLabel(null, now)).toBe("No answers yet");
    expect(sinceLabel(now - 60, now)).toBe("Active today");
    expect(sinceLabel(now - 86_400, now)).toBe("Active yesterday");
    expect(sinceLabel(now - 3 * 86_400, now)).toBe("Active 3 days ago");
    expect(sinceLabel(now - 21 * 86_400, now)).toBe("Active 3 weeks ago");
  });
});
