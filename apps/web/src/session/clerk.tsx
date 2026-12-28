import { ClerkProvider, useAuth, useUser } from "@clerk/react";
import { useMemo, type ReactNode } from "react";

import { useTheme, type Theme } from "../lib/theme";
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
  const { theme } = useTheme();
  const clerkAppearance = useMemo(() => appearance(theme), [theme]);

  return (
    <ClerkProvider
      publishableKey={publishableKey}
      afterSignOutUrl="/sign-in"
      signInUrl={SIGN_IN_PATH}
      signUpUrl={SIGN_UP_PATH}
      signInFallbackRedirectUrl="/"
      signUpFallbackRedirectUrl="/"
      appearance={clerkAppearance}
    >
      <ClerkSessionBridge>{children}</ClerkSessionBridge>
    </ClerkProvider>
  );
}

/** Clerk's sign-in and sign-up cards in Tinsel's colours, light or dark. */
function appearance(theme: Theme) {
  const shared = {
    colorPrimary: "#1E4FD6",
    colorPrimaryForeground: "#FFFFFF",
    borderRadius: "4px",
    fontFamily: "'Libre Franklin', system-ui, sans-serif",
  };

  const sharedElements = {
    rootBox: { width: "100%" },
    cardBox: {
      width: "100%",
      borderRadius: "4px",
      boxShadow: "none",
      border: theme === "light" ? "1px solid #dce3ef" : "1px solid #27375f",
    },
    card: {
      borderRadius: "4px",
      boxShadow: "none",
    },
    headerTitle: {
      fontWeight: "650",
      letterSpacing: "-0.012em",
    },
    formButtonPrimary: {
      minHeight: "44px",
      fontWeight: "600",
      boxShadow: "none",
    },
    socialButtonsBlockButton: {
      minHeight: "44px",
      fontWeight: "500",
    },
    formFieldInput: {
      minHeight: "44px",
    },
  };

  if (theme === "light") {
    return {
      variables: {
        ...shared,
        colorBackground: "#FFFFFF",
        colorForeground: "#0B1F4D",
        colorMutedForeground: "#4A5878",
        colorBorder: "#DCE3EF",
      },
      elements: sharedElements,
      captcha: { theme: "light" as const },
    };
  }

  // Matches the dark tokens in styles.css.
  const darkLink = { color: "#93B2FF" };

  return {
    variables: {
      ...shared,
      colorBackground: "#111B38",
      colorForeground: "#E8EEFC",
      colorMutedForeground: "#A9B6D6",
      colorInput: "#0A1228",
      colorInputForeground: "#E8EEFC",
      colorBorder: "#3B4E7E",
      colorNeutral: "#FFFFFF",
      colorShadow: "#000000",
      colorDanger: "#FF8A8A",
      colorSuccess: "#93DFB0",
      colorWarning: "#FFCB94",
    },
    // Clerk colours its links with colorPrimary, which is too dark to read
    // on a dark card; use the same light blue as Tinsel's own links.
    elements: {
      ...sharedElements,
      footerActionLink: darkLink,
      formFieldAction: darkLink,
      formResendCodeLink: darkLink,
      identityPreviewEditButton: darkLink,
      backLink: darkLink,
    },
    captcha: { theme: "dark" as const },
  };
}
