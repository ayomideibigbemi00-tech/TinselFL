export type AuthMode = "clerk" | "development";

export type AuthConfig =
  | { ok: true; mode: AuthMode; publishableKey: string }
  | { ok: false; problem: string };

interface AuthEnv {
  VITE_AUTH_MODE?: string;
  VITE_CLERK_PUBLISHABLE_KEY?: string;
  PROD?: boolean;
}

/**
 * Decide how learners sign in. Clerk is the default and needs a publishable
 * key. Developer sign-in happens only when VITE_AUTH_MODE=development is set
 * on purpose in a non-production build: a missing or unreadable key is
 * reported, never silently turned into developer sign-in (which once hid the
 * real sign-in screen).
 */
export function resolveAuth(env: AuthEnv): AuthConfig {
  const mode = (env.VITE_AUTH_MODE ?? "").trim().toLowerCase();
  const publishableKey = (env.VITE_CLERK_PUBLISHABLE_KEY ?? "").trim();

  if (mode === "development") {
    if (env.PROD) {
      return {
        ok: false,
        problem: "Developer sign-in cannot be enabled in a production build.",
      };
    }

    return { ok: true, mode: "development", publishableKey: "" };
  }

  if (mode !== "" && mode !== "clerk") {
    return {
      ok: false,
      problem: `VITE_AUTH_MODE is "${env.VITE_AUTH_MODE}". Use "clerk", "development" or leave it unset.`,
    };
  }

  if (!/^pk_(test|live)_\S+$/.test(publishableKey)) {
    return {
      ok: false,
      problem: publishableKey
        ? "VITE_CLERK_PUBLISHABLE_KEY doesn't look like a Clerk publishable key (pk_test_… or pk_live_…)."
        : "VITE_CLERK_PUBLISHABLE_KEY is not set, so the sign-in screen can't load.",
    };
  }

  return { ok: true, mode: "clerk", publishableKey };
}

export const authConfig: AuthConfig = resolveAuth(import.meta.env);
