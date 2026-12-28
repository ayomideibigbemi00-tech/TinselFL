import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { App, SignInLoading } from "./App";
import { DevelopmentSessionProvider } from "./session/session";
import { CONCEPTS, ME, fakeFetch } from "./test/fakeApi";

describe("App", () => {
  it("shows a signed-out visitor the landing page, then sign-in, then their dashboard", async () => {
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

    expect(
      screen.getByRole("heading", { level: 1, name: "Know exactly what to learn next." }),
    ).toBeInTheDocument();

    // The demo video waits for a press of play, so it costs no data until then.
    const video = document.querySelector("video")!;
    expect(video).toHaveAttribute("preload", "none");
    expect(video).toHaveAttribute("poster", "/media/landing/lesson-light.webp");
    expect(video.querySelector("source")).toHaveAttribute("src", "/media/tinsel-demo.mp4");

    await userEvent.click(screen.getAllByRole("link", { name: "Sign in" })[0]);

    expect(window.location.pathname).toBe("/sign-in");
    expect(screen.getByRole("heading", { level: 1, name: "Sign in" })).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("Your name"), "ada");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: /^Good (morning|afternoon|evening)$/ })).toBeInTheDocument();
    expect(screen.queryByText(/\bada\b/)).not.toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Start Short division" })).toBeInTheDocument();
    expect(calls.every((call) => call.headers["X-Tinsel-Dev-User"] === "ada")).toBe(true);
  });

  it("explains a sign-in mode mismatch and lets the learner sign out", async () => {
    localStorage.setItem("tinsel.devUser", "ada");
    fakeFetch({
      "GET /api/v1/me": () =>
        new Response(JSON.stringify({ detail: "Sign in required" }), { status: 401 }),
    });

    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    expect(
      await screen.findByRole("heading", { name: "Tinsel didn't accept your sign-in" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/server expects Clerk sign-in/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(
      screen.getByRole("heading", { level: 1, name: "Know exactly what to learn next." }),
    ).toBeInTheDocument();
    expect(localStorage.getItem("tinsel.devUser")).toBeNull();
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

  it("moves between the landing page, sign-up and back without reloading", async () => {
    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    await userEvent.click(screen.getAllByRole("link", { name: "Get started" })[0]);

    expect(window.location.pathname).toBe("/sign-up");
    expect(screen.getByLabelText("Your name")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("link", { name: "Tinsel Edu home" }));

    expect(window.location.pathname).toBe("/");
    expect(
      screen.getByRole("heading", { level: 1, name: "Know exactly what to learn next." }),
    ).toBeInTheDocument();

    window.history.pushState({}, "", "/sign-in");
    window.dispatchEvent(new PopStateEvent("popstate"));

    expect(await screen.findByLabelText("Your name")).toBeInTheDocument();
    window.history.pushState({}, "", "/");
  });

  it("presents the landing page as a finished product, naming each subject", () => {
    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    const mathematics = screen.getByRole("table", { name: "What Tinsel covers in Mathematics" });
    expect(
      within(mathematics)
        .getAllByRole("rowheader")
        .map((cell) => cell.textContent),
    ).toEqual(["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]);
    expect(document.body.textContent).not.toMatch(/coming soon|being prepared|is next|in testing/i);
  });

  it("asks for sign-in, not the landing page, on any other signed-out page", () => {
    window.history.pushState({}, "", "/learn");
    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    expect(screen.getByLabelText("Your name")).toBeInTheDocument();
    expect(screen.queryByText("Know exactly what to learn next.")).not.toBeInTheDocument();
    window.history.pushState({}, "", "/");
  });

  it("asks for sign-in, not the landing page, after signing out away from home", async () => {
    localStorage.setItem("tinsel.devUser", "ada");
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/schools": [],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/subjects": [],
    });

    render(
      <DevelopmentSessionProvider>
        <App />
      </DevelopmentSessionProvider>,
    );

    await userEvent.click(await screen.findByRole("link", { name: "Learn" }));
    expect(window.location.pathname).toBe("/learn");

    await userEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(screen.getByLabelText("Your name")).toBeInTheDocument();
    expect(screen.queryByText("Know exactly what to learn next.")).not.toBeInTheDocument();
    window.history.pushState({}, "", "/");
  });

  it("says so when sign-in takes too long to load", async () => {
    render(<SignInLoading slowAfterMs={10} />);

    expect(screen.getByText("Loading…")).toBeInTheDocument();
    expect(await screen.findByText(/taking a long time/)).toBeInTheDocument();
  });
});
