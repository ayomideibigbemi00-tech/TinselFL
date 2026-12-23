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

const NOT_SUSPENDED = {
  suspended_at: 0,
  suspended_by_name: "",
  suspended_by_role: "",
} as const;

const STUDENTS: Student[] = [
  {
    membership_id: "s1",
    display_name: "Bola Ade",
    status: "active",
    class_level: "jss1",
    requested_class_level: "",
    ...NOT_SUSPENDED,
  },
  {
    membership_id: "s2",
    display_name: "Chidi Eze",
    status: "active",
    class_level: "jss1",
    requested_class_level: "jss2",
    ...NOT_SUSPENDED,
  },
  {
    membership_id: "s3",
    display_name: "",
    status: "pending",
    class_level: "",
    requested_class_level: "ss1",
    ...NOT_SUSPENDED,
  },
];

const ADMIN: Me = {
  ...TEACHER,
  memberships: [
    ME.memberships[0],
    { ...TEACHER.memberships[1], membership_id: "a1", role: "school_admin" },
  ],
};

// Dami is in SS2, which the teacher does not teach. Efe and Femi are
// suspended: Efe by a school admin, Femi by a teacher.
const MORE: Student[] = [
  ...STUDENTS,
  {
    membership_id: "s4",
    display_name: "Dami Ojo",
    status: "active",
    class_level: "ss2",
    requested_class_level: "",
    ...NOT_SUSPENDED,
  },
  {
    membership_id: "s5",
    display_name: "Efe Musa",
    status: "suspended",
    class_level: "jss1",
    requested_class_level: "",
    suspended_at: 1_796_947_200,
    suspended_by_name: "Mrs Adeyemi",
    suspended_by_role: "school_admin",
  },
  {
    membership_id: "s6",
    display_name: "Femi Lawal",
    status: "suspended",
    class_level: "jss1",
    requested_class_level: "",
    suspended_at: 1_796_947_200,
    suspended_by_name: "Mrs Bello",
    suspended_by_role: "teacher",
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

  it("lets a teacher suspend students in their classes, after confirming", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": TEACHER,
      "GET /api/v1/schools/greenfield/students": MORE,
      "GET /api/v1/teaching/scope": { role: "teacher", classes: ["jss1"] },
      "POST /api/v1/school/students/s1/suspend": { ...STUDENTS[0], status: "suspended" },
    });
    renderAs(<ClassesPage />);

    const suspend = await screen.findByRole("button", { name: "Suspend Bola Ade" });
    expect(screen.queryByRole("button", { name: "Suspend Dami Ojo" })).toBeNull();

    await userEvent.click(suspend);
    expect(screen.getByText(/Nothing is deleted/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(calls.filter((call) => call.method === "POST")).toEqual([]);

    await userEvent.click(screen.getByRole("button", { name: "Suspend Bola Ade" }));
    await userEvent.click(screen.getByRole("button", { name: "Suspend" }));

    expect(
      calls.filter((call) => call.method === "POST").map((call) => call.path),
    ).toEqual(["/api/v1/school/students/s1/suspend"]);
  });

  it("lists suspended students; only admins lift an admin's suspension", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": TEACHER,
      "GET /api/v1/schools/greenfield/students": MORE,
      "GET /api/v1/teaching/scope": { role: "teacher", classes: ["jss1"] },
      "POST /api/v1/school/students/s6/reinstate": { ...MORE[5], status: "active" },
    });
    renderAs(<ClassesPage />);

    const list = await screen.findByRole("region", { name: /Suspended/ });
    expect(within(list).getByText(/by Mrs Adeyemi/)).toBeInTheDocument();
    expect(within(list).getByText(/Only a school admin can reinstate/)).toBeInTheDocument();
    expect(within(list).queryByRole("button", { name: "Reinstate Efe Musa" })).toBeNull();
    // Suspended students are not listed in their class.
    const jss1 = screen.getByRole("region", { name: /JSS1/ });
    expect(within(jss1).queryByText("Efe Musa")).toBeNull();

    await userEvent.click(within(list).getByRole("button", { name: "Reinstate Femi Lawal" }));

    expect(
      calls.filter((call) => call.method === "POST").map((call) => call.path),
    ).toEqual(["/api/v1/school/students/s6/reinstate"]);
  });

  it("lets a school admin suspend anyone and reinstate anyone", async () => {
    localStorage.setItem("tinsel.institution", "greenfield");
    fakeFetch({
      "GET /api/v1/me": ADMIN,
      "GET /api/v1/schools/greenfield/students": MORE,
    });
    renderAs(<ClassesPage />);

    expect(await screen.findByRole("button", { name: "Suspend Dami Ojo" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reinstate Efe Musa" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reinstate Femi Lawal" })).toBeInTheDocument();
  });

  it("is only for teachers and school admins", async () => {
    localStorage.clear();
    fakeFetch({ "GET /api/v1/me": ME });
    renderAs(<ClassesPage />);

    expect(await screen.findByText(/Switch to a school where you are a teacher/)).toBeInTheDocument();
  });

  it("lets a school admin delete a student's data after typing their name", async () => {
    let students = MORE;
    const calls = fakeFetch({
      "GET /api/v1/me": ADMIN,
      "GET /api/v1/schools/greenfield/students": () => students,
      "POST /api/v1/school/students/s1/delete-data": () => {
        students = MORE.filter((item) => item.membership_id !== "s1");
        return { membership_id: "s1", copies_cleaned: true };
      },
    });
    renderAs(<ClassesPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Delete Bola Ade's data" }),
    );
    const form = screen.getByRole("form", { name: /Delete Bola Ade's data/ });
    const confirm = within(form).getByRole("button", { name: "Delete data" });
    const input = within(form).getByLabelText("Type Bola Ade to confirm");
    expect(confirm).toBeDisabled();

    // Another student's name, or Enter too early, deletes nothing.
    await userEvent.type(input, "Chidi Eze{Enter}");
    expect(confirm).toBeDisabled();
    expect(calls.filter((call) => call.method === "POST")).toEqual([]);

    await userEvent.clear(input);
    await userEvent.type(input, "bola ade");
    await userEvent.click(confirm);

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Bola Ade's data in this school was deleted.",
    );
    expect(screen.queryByText("Bola Ade")).not.toBeInTheDocument();
    expect(calls.filter((call) => call.method === "POST").map((call) => call.path)).toEqual([
      "/api/v1/school/students/s1/delete-data",
    ]);
  });

  it("offers deletion for suspended students, and never to teachers", async () => {
    const routes = {
      "GET /api/v1/schools/greenfield/students": MORE,
      "GET /api/v1/teaching/scope": { role: "teacher", classes: ["jss1"] },
    };
    fakeFetch({ "GET /api/v1/me": ADMIN, ...routes });
    const admin = renderAs(<ClassesPage />);
    expect(
      await screen.findByRole("button", { name: "Delete Efe Musa's data" }),
    ).toBeInTheDocument();
    admin.unmount();

    fakeFetch({ "GET /api/v1/me": TEACHER, ...routes });
    renderAs(<ClassesPage />);
    expect(
      await screen.findByRole("button", { name: "Suspend Bola Ade" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /data$/ })).not.toBeInTheDocument();
  });
});
