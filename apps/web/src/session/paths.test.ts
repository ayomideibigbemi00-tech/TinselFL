import { describe, expect, it } from "vitest";

import { signedOutPage, signedOutView } from "./paths";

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

describe("signedOutView", () => {
  it("shows the landing page only at the site root", () => {
    expect(signedOutView("/")).toBe("landing");
    expect(signedOutView("/privacy")).toBe("privacy");
    expect(signedOutView("/sign-up")).toBe("sign-up");

    for (const path of ["/sign-in", "/learn", "/concepts/x", "/privacy/more"]) {
      expect(signedOutView(path)).toBe("sign-in");
    }
  });
});
