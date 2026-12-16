import { describe, expect, it } from "vitest";

import { resolveAuth } from "./config";

const KEY = "pk_test_YWN0dWFsLWJlZS03NzQ0LmNsZXJrLmFjY291bnRzLmRldiQ";

describe("resolveAuth", () => {
  it("uses Clerk whenever a publishable key is set", () => {
    expect(resolveAuth({ VITE_CLERK_PUBLISHABLE_KEY: KEY })).toEqual({
      ok: true,
      mode: "clerk",
      publishableKey: KEY,
    });
    expect(resolveAuth({ VITE_AUTH_MODE: " Clerk ", VITE_CLERK_PUBLISHABLE_KEY: ` ${KEY} ` }))
      .toMatchObject({ ok: true, mode: "clerk", publishableKey: KEY });
  });

  it("never falls back to developer sign-in when the key is missing", () => {
    const result = resolveAuth({});
    expect(result.ok).toBe(false);
    expect(!result.ok && result.problem).toMatch(/not set/);
  });

  it("rejects a value that isn't a publishable key", () => {
    expect(resolveAuth({ VITE_CLERK_PUBLISHABLE_KEY: "sk_test_secret" }).ok).toBe(false);
  });

  it("uses developer sign-in only when asked for explicitly", () => {
    expect(resolveAuth({ VITE_AUTH_MODE: "development", VITE_CLERK_PUBLISHABLE_KEY: KEY }))
      .toMatchObject({ ok: true, mode: "development" });
  });

  it("refuses developer sign-in in production builds", () => {
    const result = resolveAuth({
      VITE_AUTH_MODE: "development",
      VITE_CLERK_PUBLISHABLE_KEY: KEY,
      PROD: true,
    });
    expect(result.ok).toBe(false);
    expect(!result.ok && result.problem).toMatch(/production/);
  });

  it("reports an unknown mode", () => {
    expect(resolveAuth({ VITE_AUTH_MODE: "dev", VITE_CLERK_PUBLISHABLE_KEY: KEY }).ok).toBe(false);
  });
});
