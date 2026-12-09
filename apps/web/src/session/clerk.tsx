import { ClerkProvider, useAuth, useUser } from "@clerk/react";
import { useMemo, type ReactNode } from "react";

import { SIGN_IN_PATH, SIGN_UP_PATH } from "./paths";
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
    <ClerkProvider
      publishableKey={publishableKey}
      afterSignOutUrl="/sign-in"
      signInUrl={SIGN_IN_PATH}
      signUpUrl={SIGN_UP_PATH}
      signInFallbackRedirectUrl="/"
      signUpFallbackRedirectUrl="/"
      appearance={{
        variables: {
          colorPrimary: "#1E4FD6",
          colorForeground: "#0B1F4D",
          borderRadius: "10px",
          fontFamily: "Inter, system-ui, sans-serif",
        },
      }}
    >
      <ClerkSessionBridge>{children}</ClerkSessionBridge>
    </ClerkProvider>
  );
}
