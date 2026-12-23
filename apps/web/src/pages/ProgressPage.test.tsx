import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { ProgressPage } from "./ProgressPage";

describe("ProgressPage", () => {
  it("shows mastery bands, qualitative trend, and filters concepts without raw numbers", async () => {
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/subjects": [
        {
          subject_id: "arithmetic",
          name: "Arithmetic",
          field_id: "mathematics",
          description: "",
          class_level: "jss1",
        },
      ],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/learners/ada/performance-trend": {
        learner_id: "ada",
        trend: "improving",
        previous_accuracy: 0.4,
        recent_accuracy: 0.8,
        change: 0.4,
        previous_attempts: 5,
        recent_attempts: 5,
      },
    });

    renderAs(<ProgressPage />);

    expect(await screen.findByText("Improving")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Your progress" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/80%|0\.8/)).not.toBeInTheDocument();

    // Started concepts (Multiplication facts + Short division) are shown; not_started (Long division) is hidden until filtered.
    expect(screen.getByRole("link", { name: /Short division/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Multiplication facts/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Long division/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Mastered (1)" }));
    expect(screen.getByRole("link", { name: /Multiplication facts/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Short division/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "All (3)" }));
    expect(screen.getByRole("link", { name: /Long division/ })).toBeInTheDocument();
  });

  it("shows a friendly prompt to start learning when no concepts have been tried", async () => {
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/subjects": [],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS.map((item) => ({
        ...item,
        band: "not_started" as const,
        attempts: 0,
      })),
      "GET /api/v1/learners/ada/performance-trend": {
        learner_id: "ada",
        trend: "insufficient_data",
        previous_accuracy: null,
        recent_accuracy: null,
        change: null,
        previous_attempts: 0,
        recent_attempts: 0,
      },
    });

    renderAs(<ProgressPage />);

    expect(await screen.findByText("Building up")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Start learning" })).toHaveAttribute(
      "href",
      "/learn",
    );
  });

  const history = (points: unknown[]) => ({
    "GET /api/v1/me": ME,
    "GET /api/v1/subjects": [],
    "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
    "GET /api/v1/learners/ada/mastery-history": { learner_id: "ada", points },
  });

  it("charts the weeks and lists what moved in the last 7 days", async () => {
    const now = Date.UTC(2026, 11, 23, 12) / 1000;
    const week = 7 * 86_400;
    fakeFetch(
      history([
        { at: now - week, bands: { multiplication_facts: "developing" } },
        {
          at: now,
          bands: { multiplication_facts: "mastered", short_division: "needs_work" },
        },
      ]),
    );

    renderAs(<ProgressPage />);

    const earlier = await screen.findByRole("button", {
      name: "16 Dec: 0 mastered, 1 developing, 0 needs work",
    });
    expect(
      screen.getByRole("button", {
        name: "Today: 1 mastered, 0 developing, 1 needs work",
      }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("Was developing")).toBeInTheDocument();
    expect(screen.getByText("New this week")).toBeInTheDocument();

    await userEvent.click(earlier);
    expect(earlier).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("16 Dec", { selector: "strong" })).toBeInTheDocument();
  });

  it("explains the missing chart in a learner's first week", async () => {
    fakeFetch(history([{ at: 1_800_000_000, bands: { short_division: "needs_work" } }]));

    renderAs(<ProgressPage />);

    expect(await screen.findByText(/after your first week/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Today/ })).not.toBeInTheDocument();
  });

  it("still shows the rest of the page when the history can't be loaded", async () => {
    const { "GET /api/v1/learners/ada/mastery-history": _, ...routes } = history([]);
    fakeFetch(routes);

    renderAs(<ProgressPage />);

    expect(await screen.findByText(/history isn't available/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Short division/ })).toBeInTheDocument();
  });
});
