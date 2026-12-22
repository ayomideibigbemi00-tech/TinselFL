import { describe, expect, it } from "vitest";

import type { Membership } from "../api/types";
import { INDEPENDENT, defaultInstitution, signInHint } from "./learner";

describe("signInHint", () => {
  it("tells a developer-mode web app that the server wants Clerk", () => {
    expect(signInHint("development", "Sign in required")).toMatch(/expects Clerk/);
  });

  it("tells a Clerk web app that the server is in developer mode", () => {
    expect(signInHint("clerk", "Sign in required (X-Tinsel-Dev-User)")).toMatch(
      /server is in developer mode/,
    );
  });

  it("tells the learner the server is missing its Clerk settings", () => {
    expect(signInHint("clerk", "Sign-in is not configured on this server")).toMatch(
      /TINSEL_CLERK_ISSUER/,
    );
  });

  it("otherwise passes the server's reason on", () => {
    expect(signInHint("clerk", "Invalid or expired session")).toBe(
      "Invalid or expired session. Sign out and sign in again.",
    );
  });
});

describe("defaultInstitution", () => {
  const membership = (institution_id: string): Membership => ({
    membership_id: `m-${institution_id}`,
    account_id: "ada",
    institution_id,
    role: "student",
    status: "active",
    class_level: "",
    requested_class_level: "",
  });
  const independent = membership(INDEPENDENT);
  const school = membership("demo_school");

  it("keeps the space chosen on this device while it is still active", () => {
    expect(defaultInstitution(INDEPENDENT, [independent, school])).toBe(INDEPENDENT);
    expect(defaultInstitution("demo_school", [independent, school])).toBe("demo_school");
  });

  it("opens the learner's school on a new device", () => {
    expect(defaultInstitution(null, [independent, school])).toBe("demo_school");
  });

  it("leaves a school the learner no longer belongs to", () => {
    expect(defaultInstitution("old_school", [independent, school])).toBe("demo_school");
    expect(defaultInstitution("old_school", [independent])).toBe(INDEPENDENT);
  });

  it("uses Tinsel Independent without a school", () => {
    expect(defaultInstitution(null, [independent])).toBe(INDEPENDENT);
    expect(defaultInstitution(null, [])).toBe(INDEPENDENT);
  });
});
