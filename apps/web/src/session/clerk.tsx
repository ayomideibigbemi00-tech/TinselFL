import { ClerkProvider, useAuth, useUser } from "@clerk/react";
import { useMemo, type ReactNode } from "react";

import { SessionContext, type Session } from "./session";

function ClerkSessionBridge({ children }: { children: ReactNode }) {
  const { isLoaded, isSignedIn, getToken, signOut } = useAuth();
  const { user } = useUser();
  const providerName = user?.fullName ?? null;

  const session = useMemo<Session>(
    () => ({
      mode: "clerk",
      status: !isLoaded ? "loading" : isSignedIn ? "signed-in" : "signed-out",
      authHeaders: async () => {
        const token = await getToken();
        const headers: Record<string, string> = {};

        if (token) {
          headers.Authorization = `Bearer ${token}`;
        }

        return headers;
      },
      signOut: () => void signOut(),
      providerName,
    }),
    [isLoaded, isSignedIn, getToken, signOut, providerName],
  );

  return <SessionContext.Provider value={session}>{children}</SessionContext.Provider>;
}

/** Clerk hosts sign-up, sign-in and Google sign-in; the API checks its tokens. */
export function ClerkSessionProvider({
  publishableKey,
  children,
}: {
  publishableKey: string;
  children: ReactNode;
}) {
  return (
    <ClerkProvider publishableKey={publishableKey} afterSignOutUrl="/">
      <ClerkSessionBridge>{children}</ClerkSessionBridge>
    </ClerkProvider>
  );
}
