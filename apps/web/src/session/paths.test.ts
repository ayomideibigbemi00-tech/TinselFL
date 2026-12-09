import { describe, expect, it } from "vitest";

import { signedOutPage } from "./paths";

describe("signedOutPage", () => {
  it("shows sign-up only on the sign-up page", () => {
    expect(signedOutPage("/sign-up")).toBe("sign-up");
    expect(signedOutPage("/sign-up/verify")).toBe("sign-up");
  });

  it("shows sign-in everywhere else", () => {
    for (const path of ["/", "/sign-in", "/learn", "/sign-upgrade"]) {
      expect(signedOutPage(path)).toBe("sign-in");
    }
  });
});
