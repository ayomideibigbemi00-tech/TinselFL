import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ApiError } from "../api/client";
import { CONCEPTS, ME, fakeFetch, type Call } from "../test/fakeApi";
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

  it("lists only started concepts, gaps first", async () => {
    fakeFetch(routes);
    renderAs(<DashboardPage />);

    const concepts = await screen.findByRole("region", { name: "Your concepts" });
    expect(await within(concepts).findByText("Needs work")).toBeInTheDocument();
    const names = within(concepts)
      .getAllByRole("link")
      .map((link) => link.textContent ?? "");

    expect(within(concepts).queryByText("Not started")).not.toBeInTheDocument();
    expect(names.findIndex((text) => text.includes("Needs work"))).toBeLessThan(
      names.findIndex((text) => text.includes("Mastered")),
    );
  });

  it("points a new learner to Learn instead of listing every concept", async () => {
    fakeFetch({
      ...routes,
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS.map((item) => ({
        ...item,
        band: "not_started",
        attempts: 0,
      })),
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByText(/haven't started any concepts yet/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "choose any concept" })).toHaveAttribute(
      "href",
      "/learn",
    );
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

  it("never shows the account ID and asks once for a name", async () => {
    let name = "";
    const calls = fakeFetch({
      ...routes,
      "GET /api/v1/me": () => ({ ...ME, account: { ...ME.account, account_id: "user_2abcXYZ", display_name: name } }),
      "GET /api/v1/learners/user_2abcXYZ/mastery-map": CONCEPTS,
      "GET /api/v1/learners/user_2abcXYZ/recommendations": routes["GET /api/v1/learners/ada/recommendations"],
      "POST /api/v1/me/profile": (call: Call) => {
        name = (call.body as { display_name: string }).display_name;
        return { ...ME.account, display_name: name };
      },
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByRole("heading", { name: "What should we call you?" })).toBeInTheDocument();
    expect(document.body.textContent).not.toContain("user_2abcXYZ");

    await userEvent.type(screen.getByLabelText("Your name"), "Ada Obi");
    await userEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(await screen.findByRole("heading", { name: /, Ada$/ })).toBeInTheDocument();
    expect(screen.queryByText("What should we call you?")).not.toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({ display_name: "Ada Obi" });
  });
});

describe("DashboardPage with a provider name", () => {
  it("saves the name from sign-up instead of asking", async () => {
    let name = "";
    const calls = fakeFetch({
      ...routes,
      "GET /api/v1/me": () => ({ ...ME, account: { ...ME.account, display_name: name } }),
      "POST /api/v1/me/profile": (call: Call) => {
        name = (call.body as { display_name: string }).display_name;
        return { ...ME.account, display_name: name };
      },
    });
    renderAs(<DashboardPage />, { providerName: "Ada Obi" });

    expect(await screen.findByRole("heading", { name: /, Ada$/ })).toBeInTheDocument();
    expect(calls.filter((call) => call.method === "POST")).toHaveLength(1);
  });
});
