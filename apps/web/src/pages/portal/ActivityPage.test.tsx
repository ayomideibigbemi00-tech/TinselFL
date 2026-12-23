import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { ActivityEntry, Me } from "../../api/types";
import { ME, fakeFetch } from "../../test/fakeApi";
import { renderAs } from "../../test/render";
import { ActivityPage } from "./ActivityPage";

const staff = (role: "teacher" | "school_admin"): Me => ({
  ...ME,
  memberships: [
    ME.memberships[0],
    { ...ME.memberships[0], membership_id: "a1", institution_id: "greenfield", role },
  ],
});

const entry = (entry_id: number, change: Partial<ActivityEntry> = {}): ActivityEntry => ({
  entry_id,
  occurred_at: 1_797_000_000,
  actor_name: "Mrs Bello",
  actor_role: "teacher",
  action: "viewed_student",
  student_membership_id: "s1",
  student_name: "Bola Ade",
  class_level: "jss1",
  ...change,
});

const URL = "GET /api/v1/school/activity";

describe("ActivityPage", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "greenfield"));
  afterEach(() => localStorage.clear());

  it("says who did what, also after a student is deleted", async () => {
    fakeFetch({
      "GET /api/v1/me": staff("school_admin"),
      [URL]: [
        entry(4, {
          action: "deleted_student",
          actor_name: "",
          actor_role: "command_line",
          student_name: "",
          class_level: "",
        }),
        entry(3, { student_name: "" }),
        entry(2, { action: "viewed_class", student_name: "" }),
        entry(1),
      ],
    });
    renderAs(<ActivityPage />);

    const rows = await screen.findAllByRole("listitem");
    expect(rows[0]).toHaveTextContent("Tinsel deleted a student's data");
    expect(rows[1]).toHaveTextContent("Mrs Bello opened a deleted student's record");
    expect(rows[2]).toHaveTextContent("Mrs Bello opened the JSS1 class report");
    expect(rows[3]).toHaveTextContent("Mrs Bello opened Bola Ade's record");
    expect(rows[3]).toHaveTextContent("Teacher · ");
    expect(screen.queryByRole("button", { name: "Show older" })).not.toBeInTheDocument();
  });

  it("filters, keeps to one student, and pages", async () => {
    const full = Array.from({ length: 50 }, (_, index) => entry(100 - index));
    const calls = fakeFetch({
      "GET /api/v1/me": staff("school_admin"),
      [URL]: (call: { path: string }) =>
        call.path.includes("before=") ? [entry(7, { action: "set_class" })] : full,
    });
    renderAs(<ActivityPage />, { route: "/?student=s1" });

    expect(
      await screen.findByRole("heading", { name: "Activity log: Bola Ade" }),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Show older" }));
    expect(await screen.findByText(/put Bola Ade in JSS1/)).toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(51);
    expect(screen.queryByRole("button", { name: "Show older" })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("tab", { name: "Changes" }));
    await waitFor(() => expect(screen.getAllByRole("listitem")).toHaveLength(50));

    const paths = calls.map((call) => call.path).filter((path) => path.includes("activity"));
    expect(paths).toEqual([
      "/api/v1/school/activity?kind=all&limit=50&student=s1",
      "/api/v1/school/activity?kind=all&limit=50&student=s1&before=51",
      "/api/v1/school/activity?kind=changes&limit=50&student=s1",
    ]);
  });

  it("is not for teachers", async () => {
    const calls = fakeFetch({ "GET /api/v1/me": staff("teacher") });
    renderAs(<ActivityPage />);

    expect(
      await screen.findByText(/Switch to a school where you are a school admin/),
    ).toBeInTheDocument();
    expect(calls.some((call) => call.path.includes("activity"))).toBe(false);
  });
});
