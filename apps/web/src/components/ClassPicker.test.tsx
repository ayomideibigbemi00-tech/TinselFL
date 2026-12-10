import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { Me, Membership } from "../api/types";
import { DashboardPage } from "../pages/DashboardPage";
import { CONCEPTS, ME, fakeFetch, type Call } from "../test/fakeApi";
import { renderAs } from "../test/render";

const named: Me = { ...ME, account: { ...ME.account, display_name: "Ada Obi" } };

function withClass(classes: Partial<Membership>, institution = "tinsel_independent"): Me {
  return {
    ...named,
    memberships: [{ ...named.memberships[0], institution_id: institution, ...classes }],
  };
}

function routes(me: () => Me, onChoose?: (call: Call) => Membership) {
  return {
    "GET /api/v1/me": () => me(),
    "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
    "GET /api/v1/learners/ada/recommendations": {
      learner_id: "ada",
      recommended_concept: "short_division",
      reason: "Start here.",
      concept_name: "Short division",
    },
    "POST /api/v1/me/memberships/m1/class": (call: Call) => onChoose?.(call),
  };
}

describe("ClassPicker", () => {
  it("asks a new learner for their class and saves it", async () => {
    let me = named;
    const calls = fakeFetch(
      routes(
        () => me,
        (call) => {
          const level = (call.body as { class_level: "ss2" }).class_level;
          me = withClass({ class_level: level });
          return me.memberships[0];
        },
      ),
    );
    renderAs(<DashboardPage />);

    expect(
      await screen.findByRole("heading", { name: "Which class are you in?" }),
    ).toBeInTheDocument();

    // Picking a class saves it; there is no separate Save step to miss.
    expect(screen.queryByRole("button", { name: /save/i })).not.toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Class"), "ss2");

    expect(await screen.findByText("SS2")).toBeInTheDocument();
    expect(screen.queryByText("Which class are you in?")).not.toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({
      class_level: "ss2",
    });
    // Recommendations are fetched again for the new class.
    expect(
      calls.filter((call) => call.path.endsWith("/recommendations")).length,
    ).toBeGreaterThan(1);
  });

  it("shows the class and lets the learner change it", async () => {
    fakeFetch(routes(() => withClass({ class_level: "jss3" })));
    renderAs(<DashboardPage />);

    expect(await screen.findByText("JSS3")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Change class" }));

    expect(screen.getByRole("heading", { name: "Change your class" })).toBeInTheDocument();
    expect(screen.getByLabelText("Class")).toHaveValue("jss3");
  });

  it("tells a school learner their class is waiting for the teacher", async () => {
    localStorage.setItem("tinsel.institution", "greenfield");
    fakeFetch({
      ...routes(() => withClass({ requested_class_level: "jss2" }, "greenfield")),
      "GET /api/v1/schools": [],
    });
    renderAs(<DashboardPage />);

    expect(await screen.findByText(/waiting for your teacher to confirm/)).toBeInTheDocument();
    expect(screen.getByText("JSS2")).toBeInTheDocument();
    localStorage.clear();
  });

  it("says so when the class cannot be saved", async () => {
    fakeFetch({
      ...routes(() => named),
      "POST /api/v1/me/memberships/m1/class": () =>
        new Response(JSON.stringify({ detail: "Not found" }), { status: 404 }),
    });
    renderAs(<DashboardPage />);

    await userEvent.selectOptions(await screen.findByLabelText("Class"), "ss1");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "We couldn't save your class",
    );
  });
});
