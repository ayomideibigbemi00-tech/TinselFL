import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ApiError } from "../api/client";
import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { DashboardPage } from "./DashboardPage";

const routes = {
  "GET /api/v1/me": ME,
  "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
  "GET /api/v1/learners/ada/recommendations": {
    learner_id: "ada",
    recommended_concept: "short_division",
    reason: "This concept has low estimated mastery.",
    concept_name: "Short division",
  },
};

describe("DashboardPage", () => {
  it("shows the recommendation with its reason, and bands without numbers", async () => {
    fakeFetch(routes);
    renderAs(<DashboardPage />);

    expect(await screen.findByRole("heading", { name: "Short division" })).toBeInTheDocument();
    expect(screen.getByText(/low estimated mastery/)).toBeInTheDocument();
    expect(screen.getByText("You have mastered 1 of 3 concepts. One gap needs work.")).toBeInTheDocument();

    const concepts = screen.getByRole("region", { name: "Your concepts" });
    expect(within(concepts).getByText("Mastered")).toBeInTheDocument();
    expect(within(concepts).getByText("Needs work")).toBeInTheDocument();
    expect(concepts.textContent).not.toMatch(/0\.\d/);
  });

  it("offers to join a school when the learner only learns independently", async () => {
    fakeFetch(routes);
    renderAs(<DashboardPage />);

    expect(await screen.findByRole("link", { name: "Join your school" })).toHaveAttribute(
      "href",
      "/school",
    );
  });

  it("tells a learner with a pending school request they can keep learning", async () => {
    fakeFetch({
      ...routes,
      "GET /api/v1/me": {
        ...ME,
        memberships: [
          ...ME.memberships,
          {
            membership_id: "m2",
            account_id: "ada",
            institution_id: "greenfield",
            role: "student",
            status: "pending",
          },
        ],
      },
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByText(/verifying your request/)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Join your school" })).not.toBeInTheDocument();
  });

  it("explains when there is nothing to recommend", async () => {
    fakeFetch({
      ...routes,
      "GET /api/v1/learners/ada/recommendations": () =>
        new Response(JSON.stringify({ detail: "No concepts have available questions" }), {
          status: 409,
        }),
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByText(/nothing new to recommend/)).toBeInTheDocument();
    expect(new ApiError(409, "x").status).toBe(409);
  });
});
