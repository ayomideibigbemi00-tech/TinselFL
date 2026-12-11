import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";

import { DashboardPage } from "../pages/DashboardPage";
import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";

const FIELDS = [
  { field_id: "mathematics", name: "Mathematics", description: "" },
  { field_id: "english", name: "English", description: "" },
];

const recommendation = {
  learner_id: "ada",
  recommended_concept: "short_division",
  reason: "Start here.",
  concept_name: "Short division",
};

describe("SubjectPicker", () => {
  afterEach(() => localStorage.clear());

  it("asks for recommendations in the chosen subject and remembers it", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": { ...ME, memberships: [{ ...ME.memberships[0], class_level: "ss1" }] },
      "GET /api/v1/fields": FIELDS,
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/learners/ada/recommendations": recommendation,
    });
    renderAs(<DashboardPage />);

    await userEvent.selectOptions(await screen.findByLabelText("Subject"), "english");

    expect(
      await screen.findByRole("heading", { name: "Short division" }),
    ).toBeInTheDocument();
    expect(calls.some((call) => call.path.endsWith("recommendations?field_id=english"))).toBe(
      true,
    );
    expect(localStorage.getItem("tinsel.subject")).toBe("english");
  });

  it("forgets a stored subject that is not taught here", async () => {
    localStorage.setItem("tinsel.subject", "history");
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/fields": FIELDS,
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/learners/ada/recommendations": recommendation,
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByLabelText("Subject")).toHaveValue("");
    // A select shows its first option for an unknown value before the effect
    // that forgets the choice has run, so wait for the stored value itself.
    await waitFor(() => expect(localStorage.getItem("tinsel.subject")).toBe(""));
  });
});
