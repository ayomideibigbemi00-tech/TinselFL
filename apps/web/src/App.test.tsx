import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { App } from "./App";
import { DevelopmentSessionProvider } from "./session/session";
import { CONCEPTS, ME, fakeFetch } from "./test/fakeApi";

describe("App", () => {
  it("asks a signed-out visitor to sign in, then shows their dashboard", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/schools": [],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/learners/ada/recommendations": {
        learner_id: "ada",
        recommended_concept: "short_division",
        reason: "This concept has low estimated mastery.",
        concept_name: "Short division",
      },
    });

    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    expect(screen.getByRole("heading", { name: /infinite knowledge/i })).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("Your name"), "ada");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: /^Good (morning|afternoon|evening)$/ })).toBeInTheDocument();
    expect(screen.queryByText(/\bada\b/)).not.toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Start Short division" })).toBeInTheDocument();
    expect(calls.every((call) => call.headers["X-Tinsel-Dev-User"] === "ada")).toBe(true);
  });

  it("shows the privacy notice without signing in, linked from sign-in", async () => {
    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    expect(screen.getByRole("link", { name: "Privacy and cookies" })).toHaveAttribute("href", "/privacy");

    window.history.pushState({}, "", "/privacy");
    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    expect(screen.getByRole("heading", { name: "Privacy and cookies" })).toBeInTheDocument();
    expect(screen.getByText(/only use cookies that are needed to keep you signed in/)).toBeInTheDocument();
    window.history.pushState({}, "", "/");
  });
});
