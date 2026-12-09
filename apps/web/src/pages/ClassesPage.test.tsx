import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { Me, Student } from "../api/types";
import { ME, fakeFetch, type Call } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { ClassesPage } from "./ClassesPage";

const TEACHER: Me = {
  account: { ...ME.account, account_id: "ada", display_name: "Mrs Bello" },
  memberships: [
    ME.memberships[0],
    {
      membership_id: "t1",
      account_id: "ada",
      institution_id: "greenfield",
      role: "teacher",
      status: "active",
      class_level: "",
      requested_class_level: "",
    },
  ],
};

const STUDENTS: Student[] = [
  {
    membership_id: "s1",
    display_name: "Bola Ade",
    status: "active",
    class_level: "jss1",
    requested_class_level: "",
  },
  {
    membership_id: "s2",
    display_name: "Chidi Eze",
    status: "active",
    class_level: "jss1",
    requested_class_level: "jss2",
  },
  {
    membership_id: "s3",
    display_name: "",
    status: "pending",
    class_level: "",
    requested_class_level: "ss1",
  },
];

describe("ClassesPage", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "greenfield"));
  afterEach(() => localStorage.clear());

  it("groups students by class and lists what needs a decision", async () => {
    fakeFetch({
      "GET /api/v1/me": TEACHER,
      "GET /api/v1/schools/greenfield/students": STUDENTS,
    });
    renderAs(<ClassesPage />);

    const jss1 = await screen.findByRole("region", { name: /JSS1/ });
    expect(within(jss1).getByText("Bola Ade")).toBeInTheDocument();
    expect(within(jss1).getByText("Chidi Eze")).toBeInTheDocument();

    const joins = screen.getByRole("region", { name: "Asking to join" });
    expect(within(joins).getByText("Unnamed student")).toBeInTheDocument();
    expect(within(joins).getByText(/says SS1/)).toBeInTheDocument();

    const changes = screen.getByRole("region", { name: "Class changes to confirm" });
    expect(within(changes).getByText(/JSS1 to JSS2/)).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/s[123]\b/);
  });

  it("confirms a class change, approves a join and assigns a class", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": TEACHER,
      "GET /api/v1/schools/greenfield/students": STUDENTS,
      "POST /api/v1/schools/greenfield/students/s2/class-request": (call: Call) => call.body,
      "POST /api/v1/schools/greenfield/join-requests/s3": (call: Call) => call.body,
      "POST /api/v1/schools/greenfield/students/s1/class": (call: Call) => call.body,
    });
    renderAs(<ClassesPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Confirm class for Chidi Eze" }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Approve Unnamed student" }),
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Class for Bola Ade"),
      "jss2",
    );

    const posts = calls.filter((call) => call.method === "POST");
    expect(posts.map((call) => [call.path, call.body])).toEqual([
      ["/api/v1/schools/greenfield/students/s2/class-request", { approve: true }],
      ["/api/v1/schools/greenfield/join-requests/s3", { approve: true }],
      ["/api/v1/schools/greenfield/students/s1/class", { class_level: "jss2" }],
    ]);
  });

  it("is only for teachers and school admins", async () => {
    localStorage.clear();
    fakeFetch({ "GET /api/v1/me": ME });
    renderAs(<ClassesPage />);

    expect(await screen.findByText(/Switch to a school where you are a teacher/)).toBeInTheDocument();
  });
});
