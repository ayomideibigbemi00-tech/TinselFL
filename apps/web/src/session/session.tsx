import { createContext, useContext, useMemo, useState, type ReactNode } from "react";

import type { AuthHeaders } from "../api/client";
import type { AuthMode } from "../config";

/** Who is signed in, independent of how they signed in. */
export interface Session {
  mode: AuthMode;
  status: "loading" | "signed-out" | "signed-in";
  authHeaders: AuthHeaders;
  signOut: () => void;
  /** The name the login provider knows, if any (Clerk's full name). */
  providerName?: string | null;
  /** Development mode only: sign in by name. */
  signInAs?: (name: string) => void;
}

export const SessionContext = createContext<Session | null>(null);

export function useSession(): Session {
  const session = useContext(SessionContext);

  if (!session) {
    throw new Error("useSession must be used inside a session provider");
  }

  return session;
}

const DEV_USER_KEY = "tinsel.devUser";

/**
 * Development sign-in: the learner types a name, sent as X-Tinsel-Dev-User.
 * Works only against an API started with TINSEL_AUTH_MODE=development.
 */
export function DevelopmentSessionProvider({ children }: { children: ReactNode }) {
  const [name, setName] = useState<string | null>(() =>
    localStorage.getItem(DEV_USER_KEY),
  );

  const session = useMemo<Session>(
    () => ({
      mode: "development",
      status: name ? "signed-in" : "signed-out",
      authHeaders: async (): Promise<Record<string, string>> =>
        name ? { "X-Tinsel-Dev-User": name } : {},
      signOut: () => {
        localStorage.removeItem(DEV_USER_KEY);
        setName(null);
      },
      signInAs: (value: string) => {
        const trimmed = value.trim();
        localStorage.setItem(DEV_USER_KEY, trimmed);
        setName(trimmed);
      },
    }),
    [name],
  );

  return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>;
}
