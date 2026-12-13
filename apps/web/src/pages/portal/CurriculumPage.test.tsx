import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { Me, SchemeUpload } from "../../api/types";
import { ME, fakeFetch, type Call } from "../../test/fakeApi";
import { renderAs } from "../../test/render";
import { CurriculumPage, CurriculumUploadPage } from "./CurriculumPage";

const adminMe = (role: "teacher" | "school_admin" = "school_admin"): Me => ({
  account: { ...ME.account, display_name: "Mrs Bello" },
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

const UPLOAD: SchemeUpload = {
  upload_id: "up1",
  filename: "scheme.docx",
  file_kind: "docx",
  status: "draft",
  uploaded_at: 1_765_000_000,
  classes: ["jss1"],
  sections: 2,
  topics: 3,
  must_fix: 1,
  training_allowed: false,
  can_confirm: false,
  confirmed_at: 0,
  section_list: [
    {
      index: 0,
      label: "JSS1 Mathematics, term 1",
      class_level: "jss1",
      class_label: "JSS1",
      class_source: "label",
      class_note: "",
      subject: "Mathematics",
      subject_known: true,
      term: 1,
      line: 1,
      topics: [
        {
          title: "Counting in Base 2",
          details: ["The binary number system"],
          weeks: [4],
          line: 3,
          reuse_topic_id: "jss1_number_bases",
          reuse_topic_name: "Number bases",
          content_status: "",
        },
        {
          title: "Our school garden",
          details: [],
          weeks: [5, 6, 7],
          line: 4,
          reuse_topic_id: "",
          reuse_topic_name: "",
          content_status: "",
        },
      ],
      breaks: [{ text: "Midterm Break", weeks: [8] }],
    },
    {
      index: 1,
      label: "Basic Science, term 1 (class not known)",
      class_level: "",
      class_label: "",
      class_source: "missing",
      class_note: "The scheme doesn't say which class this is.",
      subject: "Basic Science",
      subject_known: true,
      term: 1,
      line: 8,
      topics: [
        {
          title: "Living things",
          details: [],
          weeks: [],
          line: 10,
          reuse_topic_id: "",
          reuse_topic_name: "",
          content_status: "",
        },
      ],
      breaks: [],
    },
  ],
  issues: [
    {
      level: "must_fix",
      code: "no_class",
      message: "Basic Science from line 8: Choose the class.",
      section: 1,
      line: 8,
    },
  ],
  skipped: [{ line: 1, text: "Scheme of work 2026" }],
};

const FIXED: SchemeUpload = {
  ...UPLOAD,
  must_fix: 0,
  can_confirm: true,
  issues: [],
  section_list: [
    UPLOAD.section_list[0],
    {
      ...UPLOAD.section_list[1],
      label: "JSS2 Basic Science, term 1",
      class_level: "jss2",
      class_label: "JSS2",
      class_source: "chosen",
    },
  ],
};

describe("curriculum upload", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "demo_school"));
  afterEach(() => localStorage.clear());

  it("uploads pasted text with the training choice", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": adminMe(),
      "GET /api/v1/school/curriculum/uploads": [],
      "POST /api/v1/school/curriculum/uploads": UPLOAD,
    });
    renderAs(<CurriculumPage />);

    expect(await screen.findByText("Nothing uploaded yet.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Paste text" }));
    await userEvent.type(screen.getByLabelText("Scheme of work text"), "JSS 1 MATHS");
    await userEvent.click(screen.getByLabelText(/improve its own teaching model/));
    await userEvent.click(screen.getByRole("button", { name: "Upload and split" }));

    const post = calls.find((call) => call.method === "POST");
    expect(post?.body).toEqual({ text: "JSS 1 MATHS", training_allowed: true });
  });

  it("asks for a file before uploading", async () => {
    fakeFetch({
      "GET /api/v1/me": adminMe(),
      "GET /api/v1/school/curriculum/uploads": [],
    });
    renderAs(<CurriculumPage />);

    await userEvent.click(await screen.findByRole("button", { name: "Upload and split" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Choose a file first.");
  });

  it("shows the split, fixes a class and confirms", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": adminMe(),
      "GET /api/v1/school/curriculum/uploads/up1": UPLOAD,
      "POST /api/v1/school/curriculum/uploads/up1/edits": FIXED,
      "POST /api/v1/school/curriculum/uploads/up1/confirm": {
        ...FIXED,
        status: "confirmed",
        can_confirm: false,
        confirmed_at: 1_765_000_100,
      },
    });
    renderAs(<CurriculumUploadPage />, {
      route: "/school-admin/curriculum/up1",
      path: "/school-admin/curriculum/:uploadId",
    });

    const maths = await screen.findByRole("region", { name: "JSS1 Mathematics, term 1" });
    expect(within(maths).getByText(/Tinsel already teaches this: Number bases/)).toBeInTheDocument();
    expect(within(maths).getByText(/week 8 Midterm Break/)).toBeInTheDocument();
    expect(within(maths).getByText("Week 5–7:")).toBeInTheDocument();
    expect(screen.getByText("Basic Science from line 8: Choose the class.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Confirm this split" })).toBeDisabled();

    const science = screen.getByRole("region", { name: /Basic Science/ });
    await userEvent.selectOptions(within(science).getByLabelText(/^Class \(/), "jss2");

    const confirm = screen.getByRole("button", { name: "Confirm this split" });
    expect(confirm).toBeEnabled();
    await userEvent.click(confirm);
    expect(await screen.findByText(/Confirmed on/)).toBeInTheDocument();

    const posts = calls.filter((call: Call) => call.method === "POST");
    expect(posts.map((call) => [call.path, call.body])).toEqual([
      ["/api/v1/school/curriculum/uploads/up1/edits", { edits: [{ section: 1, class_level: "jss2" }] }],
      ["/api/v1/school/curriculum/uploads/up1/confirm", undefined],
    ]);
  });

  it("removes a topic", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": adminMe(),
      "GET /api/v1/school/curriculum/uploads/up1": UPLOAD,
      "POST /api/v1/school/curriculum/uploads/up1/edits": UPLOAD,
    });
    renderAs(<CurriculumUploadPage />, {
      route: "/school-admin/curriculum/up1",
      path: "/school-admin/curriculum/:uploadId",
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Remove topic Our school garden" }),
    );

    expect(calls.find((call) => call.method === "POST")?.body).toEqual({
      edits: [{ section: 0, drop_topics: [1] }],
    });
  });

  it("lets teachers read confirmed uploads but not change them", async () => {
    fakeFetch({
      "GET /api/v1/me": adminMe("teacher"),
      "GET /api/v1/school/curriculum/uploads/up1": {
        ...UPLOAD,
        status: "confirmed",
        can_confirm: false,
        confirmed_at: 1_765_500_000,
      },
    });
    renderAs(<CurriculumUploadPage />, {
      route: "/school-admin/curriculum/up1",
      path: "/school-admin/curriculum/:uploadId",
    });

    expect(await screen.findByText(/Confirmed by a school admin/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Confirm this split" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Remove/ })).toBeNull();
    expect(screen.queryByLabelText(/^Class \(/)).toBeNull();
  });

  it("hides the upload form from teachers", async () => {
    fakeFetch({
      "GET /api/v1/me": adminMe("teacher"),
      "GET /api/v1/school/curriculum/uploads": [],
    });
    renderAs(<CurriculumPage />);

    expect(await screen.findByText(/Nothing confirmed yet/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Upload and split" })).toBeNull();
  });

  it("is not for students", async () => {
    const me = adminMe();
    me.memberships = me.memberships.map((item) => ({ ...item, role: "student" }));
    fakeFetch({ "GET /api/v1/me": me });
    renderAs(<CurriculumPage />);

    expect(await screen.findByText(/teacher or school admin/)).toBeInTheDocument();
  });
});
