import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { CurriculumTopic, LessonNote, Me } from "../../api/types";
import { ME, fakeFetch } from "../../test/fakeApi";
import { renderAs } from "../../test/render";
import { LessonNotePage, LessonNotesPage } from "./LessonNotesPage";

const staffMe = (role: "teacher" | "school_admin" | "student" = "teacher"): Me => ({
  account: { ...ME.account, display_name: "Mr Okafor" },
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

const topic = (
  job_id: string,
  title: string,
  content_status: CurriculumTopic["content_status"],
  subject = "Mathematics",
): CurriculumTopic => ({
  job_id,
  class_level: "jss1",
  class_label: "JSS1",
  subject,
  term: 1,
  title,
  content_status,
  score: null,
});

const FRACTIONS = topic("job_f", "Fractions", "reused");
const LIVING = topic("job_l", "Living things", "unsupported", "Basic Science");

const NOTE: LessonNote = {
  note_id: "note_1",
  title: "Fractions",
  filename: "Pasted text",
  status: "draft",
  class_level: "jss1",
  subject: "Mathematics",
  week: 2,
  uploaded_at: 1_765_000_000,
  updated_at: 1_765_000_000,
  topic: null,
  paragraphs: ["CONTENT\nA fraction is a part of a whole."],
  training_allowed: false,
  suggestions: [{ ...FRACTIONS, score: 1.1 }],
  concepts: [],
};

const IN_USE: LessonNote = {
  ...NOTE,
  status: "in_use",
  topic: FRACTIONS,
  suggestions: [],
  concepts: [
    { concept_id: "jss1_fraction_types", name: "Fraction types", note_lessons: 1 },
    { concept_id: "jss1_comparing", name: "Comparing fractions", note_lessons: 0 },
  ],
};

describe("lesson notes", () => {
  beforeEach(() => localStorage.setItem("tinsel.institution", "demo_school"));
  afterEach(() => localStorage.clear());

  it("uploads a pasted note with the training choice", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe(),
      "GET /api/v1/school/lesson-notes": [],
      "POST /api/v1/school/lesson-notes": NOTE,
    });
    renderAs(<LessonNotesPage />);

    expect(await screen.findByText("No lesson notes yet.")).toBeInTheDocument();
    expect(screen.getByText(/copy text/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Paste text" }));
    await userEvent.type(screen.getByLabelText("Lesson note text"), "Topic: Fractions");
    await userEvent.click(screen.getByLabelText(/improve its own teaching model/));
    await userEvent.click(screen.getByRole("button", { name: "Upload note" }));

    const post = calls.find((call) => call.method === "POST");
    expect(post?.body).toEqual({ text: "Topic: Fractions", training_allowed: true });
  });

  it("lists notes with where they are used", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe(),
      "GET /api/v1/school/lesson-notes": [IN_USE],
    });
    renderAs(<LessonNotesPage />);

    expect(await screen.findByRole("link", { name: "Fractions" })).toBeInTheDocument();
    expect(screen.getByText("Learners see it")).toBeInTheDocument();
    expect(screen.getByText(/JSS1 Mathematics, term 1: Fractions/)).toBeInTheDocument();
  });

  it("suggests a topic, offers the others and uses the chosen one", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe(),
      "GET /api/v1/school/lesson-notes/note_1": NOTE,
      "GET /api/v1/school/lesson-notes/topics": [FRACTIONS, LIVING],
      "POST /api/v1/school/lesson-notes/note_1/use": {
        ...NOTE,
        status: "waiting",
        topic: LIVING,
        suggestions: [],
      },
    });
    renderAs(<LessonNotePage />, {
      route: "/teach/notes/note_1",
      path: "/teach/notes/:noteId",
    });

    const best = await screen.findByRole("radio", { name: /Fractions/ });
    expect(best).toBeChecked();
    expect(screen.getByText(/Your note becomes this topic's lesson now/)).toBeInTheDocument();
    expect(screen.getByText(/the note says JSS1, Mathematics, week 2/)).toBeInTheDocument();

    await userEvent.selectOptions(
      await screen.findByLabelText("Or choose another topic"),
      "job_l",
    );
    expect(screen.getByText(/Tinsel writes worked examples and questions/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Use this note" }));

    expect(await screen.findByRole("heading", { name: "Waiting for Tinsel" })).toBeInTheDocument();
    const post = calls.find((call) => call.method === "POST");
    expect(post?.body).toEqual({ job_id: "job_l" });
  });

  it("shows which concepts use the note and withdraws it", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": staffMe(),
      "GET /api/v1/school/lesson-notes/note_1": IN_USE,
      "GET /api/v1/school/lesson-notes/topics": [FRACTIONS],
      "POST /api/v1/school/lesson-notes/note_1/withdraw": {
        ...NOTE,
        status: "withdrawn",
        suggestions: [{ ...FRACTIONS, score: 1.1 }],
      },
    });
    renderAs(<LessonNotePage />, {
      route: "/teach/notes/note_1",
      path: "/teach/notes/:noteId",
    });

    expect(
      await screen.findByRole("heading", { name: "Learners see this note as the lesson" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Your note (1 card)")).toBeInTheDocument();
    expect(screen.getByText("Tinsel's lesson")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Withdraw this note" }));
    expect(
      await screen.findByRole("heading", { name: "Which topic is this note for?" }),
    ).toBeInTheDocument();
    expect(calls.filter((call) => call.method === "POST").map((call) => call.path)).toEqual([
      "/api/v1/school/lesson-notes/note_1/withdraw",
    ]);
  });

  it("explains when there is no curriculum to attach to", async () => {
    fakeFetch({
      "GET /api/v1/me": staffMe(),
      "GET /api/v1/school/lesson-notes/note_1": { ...NOTE, suggestions: [] },
      "GET /api/v1/school/lesson-notes/topics": [],
    });
    renderAs(<LessonNotePage />, {
      route: "/teach/notes/note_1",
      path: "/teach/notes/:noteId",
    });

    expect(await screen.findByText("No curriculum topics yet")).toBeInTheDocument();
  });

  it("is not for students", async () => {
    fakeFetch({ "GET /api/v1/me": staffMe("student") });
    renderAs(<LessonNotesPage />);

    expect(await screen.findByText(/teacher or school admin/)).toBeInTheDocument();
  });
});
