import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { authMode, clerkPublishableKey } from "./config";
import { ClerkSessionProvider } from "./session/clerk";
import { DevelopmentSessionProvider } from "./session/session";
import "./styles.css";

const app = <App />;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {authMode === "clerk" ? (
      <ClerkSessionProvider publishableKey={clerkPublishableKey}>{app}</ClerkSessionProvider>
    ) : (
      <DevelopmentSessionProvider>{app}</DevelopmentSessionProvider>
    )}
  </StrictMode>,
);
