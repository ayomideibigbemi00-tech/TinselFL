import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type {
  ClassReport,
  ClassSummary,
  InstitutionSummary,
  Me,
  SchoolOverview,
  StaffMember,
  StudentDetail,
} from "../../api/types";
import { ME, fakeFetch, type Call } from "../../test/fakeApi";
import { renderAs } from "../../test/render";
import { ClassReportPage } from "./ClassReportPage";
import { PlatformPage } from "./PlatformPage";
import { SchoolAdminPage } from "./SchoolAdminPage";
import { StudentDetailPage } from "./StudentDetailPage";
import { TeachPage } from "./TeachPage";

const staffMe = (role: "teacher" | "school_admin", platform = false): Me => ({
  account: {
    ...ME.account,
    display_name: "Mrs Bello",
    is_platform_admin: platform,
  },
  memberships: [
    ME.memberships[0],
    {
      membership_id: "t1",
      account_id: "ada",
      institution_id: "demo_school",
      role,
      status: "active",
      class_level: "",
      requested_class_level: "",
    },
  ],
});

const counts = (mastered: number, developing: number, needs: number, none: number) => ({
  mastered,
  developing,
  needs_work: needs,
  not_started: none,
});

const CLASSES: ClassSummary[] = [
  {
    class_level: "jss1",
    students: 2,
    awaiting_confirmation: 0,
    needs_attention: 1,
    active_this_week: 2,
    band_totals: counts(3, 1, 1, 1),
  },
];

const REPORT: ClassReport = {
  class_level: "jss1",
  concepts: [
    {
      concept_id: "c1",
      name: "Place value",
      topic_id: "t1",
      topic_name: "Whole numbers",
      class_level: "jss1",
      prerequisites: [],
    },
    {
      concept_id: "c2",
      name: "Base two",
      topic_id: "t1",
      topic_name: "Whole numbers",
      class_level: "jss1",
      prerequisites: ["c1"],
    },
    {
      concept_id: "c3",
      name: "Fractions",
      topic_id: "t2",
      topic_name: "Fractions",
      class_level: "jss1",
      prerequisites: [],
    },
  ],
  students: [
    {
      membership_id: "s1",
      display_name: "Adaeze Okonkwo",
      class_level: "jss1",
      awaiting_confirmation: false,
      needs_attention: false,
      struggling_with: [],
      band_counts: counts(2, 0, 0, 1),
      bands: { c1: "mastered", c2: "mastered", c3: "not_started" },
      last_answer_at: Math.floor(Date.now() / 1000),
      answers: 12,
    },
    {
      membership_id: "s2",
      display_name: "Folake Adeyemi",
      class_level: "jss1",
      awaiting_confirmation: false,
      needs_attention: true,
      struggling_with: ["Base two"],
      band_counts: counts(0, 1, 1, 1),
      bands: { c1: "developing", c2: "needs_work", c3: "not_started" },
      last_answer_at: null,
      answers: 6,
    },
  ],
  band_totals: counts(2, 1, 1, 2),
  weak_concepts: [{ concept_id: "c2", name: "Base two", students: ["Folake Adeyemi"] }],
  missing_prerequisites: [
    { concept_id: "c1", name: "Place value", students: ["Folake Adeyemi"] },
  ],
  active_this_week: 1,
};

describe("teacher portal", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "demo_school"));
  afterEach(() => localStorage.clear());

  it("lists the teacher's classes with who needs attention", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher"),
      "GET /api/v1/teaching/classes": CLASSES,
    });
    renderAs(<TeachPage />);

    const card = await screen.findByRole("link", { name: /JSS1/ });
    expect(within(card).getByText("1 need attention")).toBeInTheDocument();
    expect(within(card).getByRole("img")).toHaveAccessibleName(
      "3 mastered, 1 developing, 1 needs work, 1 not started",
    );
  });

  it("says when a teacher has no classes yet", async () => {
    fakeFetch({ "GET /api/v1/me": staffMe("teacher"), "GET /api/v1/teaching/classes": [] });
    renderAs(<TeachPage />);

    expect(await screen.findByText(/hasn't linked you to a class/)).toBeInTheDocument();
  });

  it("is not shown to students", async () => {
    localStorage.clear();
    fakeFetch({ "GET /api/v1/me": ME });
    renderAs(<TeachPage />);

    expect(await screen.findByText("For teachers and school admins")).toBeInTheDocument();
  });

  it("shows a class's gaps, students and band grid, never numbers", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher"),
      "GET /api/v1/teaching/classes/jss1": REPORT,
    });
    renderAs(<ClassReportPage />, { route: "/teach/jss1", path: "/teach/:classLevel" });

    const hardest = await screen.findByRole("region", {
      name: "Concepts the class finds hardest",
    });
    expect(within(hardest).getByText("Base two")).toBeInTheDocument();
    const foundations = screen.getByRole("region", { name: "Foundations to revisit" });
    expect(within(foundations).getByText("Place value")).toBeInTheDocument();

    const students = screen.getByRole("region", { name: /^Students/ });
    expect(within(students).getByText(/Stuck on Base two/)).toBeInTheDocument();

    const grid = screen.getByRole("table");
    expect(within(grid).getByText("Folake Adeyemi: Needs work")).toBeInTheDocument();
    // Nobody has started Fractions, so it is hidden until asked for.
    expect(within(grid).queryByText("Fractions")).not.toBeInTheDocument();
    await userEvent.click(screen.getByLabelText("Only concepts someone has started"));
    expect(within(screen.getByRole("table")).getAllByText("Fractions")).toHaveLength(2);

    expect(document.body.textContent).not.toMatch(/0\.\d/);
  });

  it("shows one student's next step, gaps and answers", async () => {
    const detail: StudentDetail = {
      membership_id: "s2",
      display_name: "Folake Adeyemi",
      class_level: "jss1",
      awaiting_confirmation: false,
      band_counts: counts(0, 1, 1, 1),
      concepts: [
        { concept_id: "c1", name: "Place value", topic_name: "Whole numbers", class_level: "jss1", band: "developing" },
        { concept_id: "c2", name: "Base two", topic_name: "Whole numbers", class_level: "jss1", band: "needs_work" },
      ],
      earlier_concepts: [],
      struggling_with: ["Base two"],
      next_step: { concept_id: "c1", concept_name: "Place value", reason: "Check this foundation first." },
      recent_answers: [{ concept_id: "c2", concept_name: "Base two", correct: false, timestamp: 1_765_000_000 }],
      last_answer_at: 1_765_000_000,
    };
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher"),
      "GET /api/v1/teaching/students/s2": detail,
    });
    renderAs(<StudentDetailPage />, {
      route: "/teach/students/s2",
      path: "/teach/students/:membershipId",
    });

    const next = await screen.findByRole("region", { name: "Tinsel's next step for them" });
    expect(within(next).getByText("Place value")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Recent answers" })).toHaveTextContent("Wrong");

    await userEvent.click(screen.getByRole("tab", { name: "Needs work" }));
    const concepts = screen.getByRole("region", { name: "JSS1 concepts" });
    expect(within(concepts).queryByText("Place value")).not.toBeInTheDocument();
    expect(within(concepts).getByText("Base two")).toBeInTheDocument();
  });
});

describe("school admin portal", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "demo_school"));
  afterEach(() => localStorage.clear());

  const OVERVIEW: SchoolOverview = {
    institution_id: "demo_school",
    name: "Tinsel Demo Secondary School",
    students: 29,
    teachers: 2,
    school_admins: 1,
    pending_requests: 2,
    class_changes: 1,
    students_by_class: { jss1: 6, jss2: 5, jss3: 5, ss1: 5, ss2: 4, ss3: 4 },
    unassigned_students: 0,
    suspended_students: 0,
  };
  const STAFF: StaffMember[] = [
    { membership_id: "a1", display_name: "Mrs Adeyemi", email: "", role: "school_admin", classes: [] },
    { membership_id: "t2", display_name: "Mr Okafor", email: "", role: "teacher", classes: ["jss1"] },
  ];

  it("shows the school, links teachers to classes and manages codes", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe("school_admin"),
      "GET /api/v1/school/overview": OVERVIEW,
      "GET /api/v1/school/staff": STAFF,
      "GET /api/v1/school/invite-codes": [
        { code: "ABCD-EFGH", institution_id: "demo_school", role: "teacher", expires_at: 1_900_000_000, max_uses: null, uses: 0 },
      ],
      "POST /api/v1/school/staff/t2/classes": (call: Call) => call.body,
      "POST /api/v1/invite-codes": (call: Call) => call.body,
      "POST /api/v1/school/invite-codes/ABCD-EFGH/revoke": {},
    });
    renderAs(<SchoolAdminPage />);

    expect(await screen.findByRole("heading", { name: "Tinsel Demo Secondary School" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /2\s*Asking to join/ })).toHaveAttribute("href", "/classes");

    const okafor = await screen.findByRole("group", { name: "Classes for Mr Okafor" });
    expect(within(okafor).getByRole("button", { name: "JSS1" })).toHaveAttribute("aria-pressed", "true");
    await userEvent.click(within(okafor).getByRole("button", { name: "SS2" }));

    await userEvent.selectOptions(screen.getByLabelText("Code for"), "teacher");
    await userEvent.click(screen.getByRole("button", { name: "Create code" }));
    await userEvent.click(await screen.findByRole("button", { name: "Revoke code ABCD-EFGH" }));

    const posts = calls.filter((call) => call.method === "POST");
    expect(posts.map((call) => [call.path, call.body])).toEqual([
      ["/api/v1/school/staff/t2/classes", { class_levels: ["jss1", "ss2"] }],
      ["/api/v1/invite-codes", { role: "teacher", valid_days: 30 }],
      ["/api/v1/school/invite-codes/ABCD-EFGH/revoke", undefined],
    ]);
  });

  it("is only for school admins", async () => {
    fakeFetch({ "GET /api/v1/me": staffMe("teacher") });
    renderAs(<SchoolAdminPage />);

    expect(await screen.findByText(/where you are a school admin/)).toBeInTheDocument();
  });
});

describe("Tinsel admin portal", () => {
  afterEach(() => localStorage.clear());

  const SCHOOLS: InstitutionSummary[] = [
    { institution_id: "new", name: "New School", kind: "school", status: "pending", students: 0, teachers: 0, school_admins: 0, pending_requests: 0 },
    { institution_id: "demo_school", name: "Tinsel Demo Secondary School", kind: "school", status: "active", students: 29, teachers: 2, school_admins: 1, pending_requests: 2 },
    { institution_id: "tinsel_independent", name: "Tinsel Independent", kind: "independent", status: "active", students: 5, teachers: 0, school_admins: 0, pending_requests: 0 },
  ];

  it("approves and suspends schools", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe("teacher", true),
      "GET /api/v1/platform/institutions": SCHOOLS,
      "GET /api/v1/platform/content-jobs": { schools: [], run_now_available: false },
      "POST /api/v1/platform/institutions/new/status": (call: Call) => call.body,
      "POST /api/v1/platform/institutions/demo_school/status": (call: Call) => call.body,
    });
    renderAs(<PlatformPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Approve New School" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Suspend Tinsel Demo Secondary School" }),
    );
    expect(screen.queryByRole("button", { name: /Tinsel Independent/ })).not.toBeInTheDocument();

    const posts = calls.filter((call) => call.method === "POST");
    expect(posts.map((call) => call.body)).toEqual([
      { status: "active" },
      { status: "suspended" },
    ]);
  });

  it("shows content counts and runs the worker now", async () => {
    const counts = { reused: 3, queued: 1, running: 0, done: 2, failed: 1, unsupported: 4 };
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe("teacher", true),
      "GET /api/v1/platform/institutions": SCHOOLS,
      "GET /api/v1/platform/content-jobs": {
        schools: [{ institution_id: "demo_school", name: "Tinsel Demo Secondary School", counts }],
        run_now_available: true,
      },
      "POST /api/v1/platform/content-jobs/run": { started: true, message: "The worker is starting." },
      "POST /api/v1/platform/content-jobs/requeue-failed": { requeued: 1 },
    });
    renderAs(<PlatformPage />);

    const card = await screen.findByRole("region", { name: "Lessons from schools' schemes of work" });
    const row = await within(card).findByRole("row", { name: /Tinsel Demo Secondary School/ });
    expect(within(row).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
      "3",
      "1",
      "0",
      "2",
      "1",
      "4",
    ]);

    await userEvent.click(within(card).getByRole("button", { name: "Run now" }));
    expect(await within(card).findByText("The worker is starting.")).toBeInTheDocument();
    await userEvent.click(within(card).getByRole("button", { name: "Try failed topics again" }));
    expect(await within(card).findByText("1 topics are waiting again.")).toBeInTheDocument();

    const posts = calls.filter((call) => call.method === "POST").map((call) => call.path);
    expect(posts).toEqual([
      "/api/v1/platform/content-jobs/run",
      "/api/v1/platform/content-jobs/requeue-failed",
    ]);
  });

  it("lists recent errors with their references", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher", true),
      "GET /api/v1/platform/institutions": SCHOOLS,
      "GET /api/v1/platform/content-jobs": { schools: [], run_now_available: false },
      "GET /api/v1/platform/errors": [
        {
          error_id: "A1B2C3D4",
          occurred_at: 1_797_000_000,
          method: "POST",
          route: "/api/v1/learners/{learner_id}/answers",
          error_type: "OperationalError",
          location: "repositories.py:412",
        },
      ],
    });
    renderAs(<PlatformPage />);

    const card = await screen.findByRole("region", { name: "Recent errors" });
    const row = await within(card).findByRole("row", { name: /A1B2C3D4/ });
    expect(row).toHaveTextContent("POST /api/v1/learners/{learner_id}/answers");
    expect(row).toHaveTextContent("OperationalError");
    expect(row).toHaveTextContent("repositories.py:412");
  });

  it("says so when there are no errors", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher", true),
      "GET /api/v1/platform/institutions": SCHOOLS,
      "GET /api/v1/platform/content-jobs": { schools: [], run_now_available: false },
      "GET /api/v1/platform/errors": [],
    });
    renderAs(<PlatformPage />);

    expect(await screen.findByText("No errors. All good.")).toBeInTheDocument();
  });

  it("explains why Run now is off", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe("teacher", true),
      "GET /api/v1/platform/institutions": SCHOOLS,
      "GET /api/v1/platform/content-jobs": { schools: [], run_now_available: false },
    });
    renderAs(<PlatformPage />);

    expect(await screen.findByRole("button", { name: "Run now" })).toBeDisabled();
    expect(screen.getByText(/needs a GitHub key on the server/)).toBeInTheDocument();
    expect(screen.getByText("No scheme of work has been confirmed yet.")).toBeInTheDocument();
  });

  it("is only for Tinsel staff", async () => {
    fakeFetch({ "GET /api/v1/me": ME });
    renderAs(<PlatformPage />);

    expect(await screen.findByText("This page is for Tinsel staff.")).toBeInTheDocument();
  });
});
