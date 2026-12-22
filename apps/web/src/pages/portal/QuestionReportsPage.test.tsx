import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { Me, QuestionReport } from "../../api/types";
import { ME, fakeFetch } from "../../test/fakeApi";
import { renderAs } from "../../test/render";
import { QuestionReportsPage } from "./QuestionReportsPage";

const teacherMe: Me = {
  account: { ...ME.account, display_name: "Mrs Bello" },
  memberships: [
    ME.memberships[0],
    {
      membership_id: "t1",
      account_id: "ada",
      institution_id: "demo_school",
      role: "teacher",
      status: "active",
      class_level: "",
      requested_class_level: "",
    },
  ],
};

const REPORT: QuestionReport = {
  report_id: "report_1",
  question_id: "q1",
  from_template: false,
  concept_id: "fractions",
  concept_name: "Adding fractions",
  prompt: "What is 1/2 + 1/4?",
  options: ["3/4", "2/6"],
  correct_answer: "3/4",
  submitted_answer: "2/6",
  class_level: "jss1",
  reason: "answer",
  note: "I think it is 2/6",
  status: "open",
  created_at: Math.floor(Date.now() / 1000),
  closed_at: 0,
};

describe("QuestionReportsPage", () => {
  it("shows a teacher the reports and closes one", async () => {
    localStorage.setItem("tinsel.institution", "demo_school");
    let open = [REPORT];
    const calls = fakeFetch({
      "GET /api/v1/me": teacherMe,
      "GET /api/v1/school/question-reports": () => open,
      "POST /api/v1/school/question-reports/report_1/close": () => {
        open = [];
        return { ...REPORT, status: "dismissed" };
      },
    });
    renderAs(<QuestionReportsPage scope="school" />);

    expect(await screen.findByText("What is 1/2 + 1/4?")).toBeInTheDocument();
    expect(screen.getByText("The answer or marking looks wrong")).toBeInTheDocument();
    expect(screen.getByText("I think it is 2/6")).toBeInTheDocument();
    expect(screen.getByText(/Adding fractions · JSS1/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "No change needed" }));

    expect(await screen.findByText("No open reports. Nothing to check.")).toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({
      outcome: "dismissed",
    });

    await userEvent.click(screen.getByRole("tab", { name: "Closed" }));
    expect(
      calls.some((call) => call.path === "/api/v1/school/question-reports?status=closed"),
    ).toBe(true);
  });

  it("is only for staff in a school", async () => {
    localStorage.setItem("tinsel.institution", "tinsel_independent");
    fakeFetch({ "GET /api/v1/me": ME });
    renderAs(<QuestionReportsPage scope="school" />);

    expect(
      await screen.findByRole("heading", { name: "For teachers and school admins" }),
    ).toBeInTheDocument();
  });

  it("shows Tinsel admins the Independent reports", async () => {
    fakeFetch({
      "GET /api/v1/me": { ...ME, account: { ...ME.account, is_platform_admin: true } },
      "GET /api/v1/platform/question-reports": [{ ...REPORT, class_level: "" }],
    });
    renderAs(<QuestionReportsPage scope="independent" />);

    expect(await screen.findByText("What is 1/2 + 1/4?")).toBeInTheDocument();
    expect(screen.getByText(/No class yet/)).toBeInTheDocument();
  });
});
