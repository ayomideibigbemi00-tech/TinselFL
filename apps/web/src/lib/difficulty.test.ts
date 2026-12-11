import { describe, expect, it } from "vitest";

import { difficultyLevel } from "./difficulty";

describe("difficultyLevel", () => {
  it("splits 0 to 1 into easy, medium and hard", () => {
    expect(difficultyLevel(0)).toBe("easy");
    expect(difficultyLevel(0.39)).toBe("easy");
    expect(difficultyLevel(0.4)).toBe("medium");
    expect(difficultyLevel(0.69)).toBe("medium");
    expect(difficultyLevel(0.7)).toBe("hard");
    expect(difficultyLevel(1)).toBe("hard");
  });
});
