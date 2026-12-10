import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { authConfig } from "./config";
import { ThemeProvider } from "./lib/theme";
import { ClerkSessionProvider } from "./session/clerk";
import { DevelopmentSessionProvider } from "./session/session";
import "./styles.css";

const app = <App />;

function Root() {
  if (!authConfig.ok) {
    return (
      <div className="page-message" role="alert">
        <h1>Sign-in isn't set up</h1>
        <p>{authConfig.problem}</p>
        <p className="muted">
          On your computer, restart <code>npm run dev</code>. On a hosted site, set it
          in the build settings and deploy again. See apps/web/README.md.
        </p>
      </div>
    );
  }

  if (authConfig.mode === "clerk") {
    return (
      <ClerkSessionProvider publishableKey={authConfig.publishableKey}>{app}</ClerkSessionProvider>
    );
  }

  return (
    <>
      <div className="dev-banner" role="status">
        Developer sign-in (local testing only). Learners see email, password and
        Google sign-in instead.
      </div>
      <DevelopmentSessionProvider>{app}</DevelopmentSessionProvider>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ThemeProvider>
      <Root />
    </ThemeProvider>
  </StrictMode>,
);
