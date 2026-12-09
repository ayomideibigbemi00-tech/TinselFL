import { describe, expect, it } from "vitest";

import { signInHint } from "./learner";

describe("signInHint", () => {
  it("tells a developer-mode web app that the server wants Clerk", () => {
    expect(signInHint("development", "Sign in required")).toMatch(/expects Clerk/);
  });

  it("tells a Clerk web app that the server is in developer mode", () => {
    expect(signInHint("clerk", "Sign in required (X-Tinsel-Dev-User)")).toMatch(
      /server is in developer mode/,
    );
  });

  it("otherwise passes the server's reason on", () => {
    expect(signInHint("clerk", "Invalid or expired session")).toBe(
      "Invalid or expired session. Sign out and sign in again.",
    );
  });
});
