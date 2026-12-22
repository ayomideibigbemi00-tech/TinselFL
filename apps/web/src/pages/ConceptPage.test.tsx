import { cleanup, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { NextActivity } from "../api/types";
import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { ConceptPage } from "./ConceptPage";

const base = {
  learner_id: "ada",
  concept_id: "long_division",
  concept_name: "Long division",
  source: "learner_choice" as const,
  prerequisite_warning: [],
};

const lesson: NextActivity = {
  ...base,
  path: "lessons_first",
  activity_type: "lesson",
  content: {
    content_id: "long_division_lesson",
    concept_id: "long_division",
    kind: "lesson",
    title: "Long division step by step",
    body: "First paragraph.\n\nSecond paragraph.",
    position: 0,
  },
  question: null,
};

const question: NextActivity = {
  ...base,
  path: "evaluation_first",
  activity_type: "question",
  content: null,
  question: {
    question_id: "ld_q1",
    concept_id: "long_division",
    prompt: "What is 672 / 12?",
    difficulty: 0.5,
    question_type: "short_answer",
    options: [],
  },
};

function open(routes: Record<string, unknown>) {
  const calls = fakeFetch({
    "GET /api/v1/me": ME,
    "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
    ...routes,
  });
  renderAs(<ConceptPage />, {
    route: "/concepts/long_division",
    path: "/concepts/:conceptId",
  });
  return calls;
}

describe("ConceptPage", () => {
  it("warns about an unmastered prerequisite but lets the learner continue", async () => {
    open({});

    expect(
      await screen.findByText(/builds on Short division, which you haven't mastered yet/),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Study Short division first" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start with the lesson" })).toBeEnabled();
  });

  it("runs lessons first: lesson, mark done, then the next activity", async () => {
    let completed = false;
    const calls = open({
      "GET /api/v1/learners/ada/next-activity": () => (completed ? question : lesson),
      "POST /api/v1/learners/ada/content/long_division_lesson/complete": () => {
        completed = true;
        return {};
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByRole("heading", { name: "Long division step by step" })).toBeInTheDocument();
    expect(screen.getByText("Second paragraph.")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /Done/ }));

    expect(await screen.findByRole("heading", { name: "What is 672 / 12?" })).toBeInTheDocument();
    expect(
      calls.find((call) => call.path.startsWith("/api/v1/learners/ada/next-activity"))?.path,
    ).toBe("/api/v1/learners/ada/next-activity?path=lessons_first&concept_id=long_division");
  });

  const parts = [
    { ...lesson.content!, content_id: "ld_lesson_1", title: "What dividing means", body: "Part one.", position: 1 },
    { ...lesson.content!, content_id: "ld_lesson_2", title: "The long division method", body: "Part two.", position: 2 },
  ];
  const example: NextActivity = {
    ...lesson,
    activity_type: "worked_example",
    content: {
      ...lesson.content!,
      content_id: "ld_example_1",
      kind: "worked_example",
      title: "Example 1: 672 / 12",
      body: "Working.",
      position: 3,
    },
  };

  it("opens Lessons first at the lesson even after it was read, with Back and Next", async () => {
    const calls = open({
      // The lesson was read before, so the path itself is at the worked examples.
      "GET /api/v1/learners/ada/next-activity": example,
      "GET /api/v1/concepts/long_division/content": [example.content, parts[1], parts[0]],
      "POST /api/v1/learners/ada/content/ld_lesson_1/complete": {},
      "POST /api/v1/learners/ada/content/ld_lesson_2/complete": {},
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByRole("heading", { name: "What dividing means" })).toBeInTheDocument();
    expect(screen.getByText("Lesson · part 1 of 2")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Next part" }));
    expect(await screen.findByRole("heading", { name: "The long division method" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "‹ Back" }));
    expect(await screen.findByRole("heading", { name: "What dividing means" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Next part" }));
    await userEvent.click(await screen.findByRole("button", { name: "Done, next" }));

    expect(await screen.findByRole("heading", { name: "Example 1: 672 / 12" })).toBeInTheDocument();
    expect(
      calls.filter((call) => call.path.endsWith("/complete")).map((call) => call.path),
    ).toEqual([
      "/api/v1/learners/ada/content/ld_lesson_1/complete",
      "/api/v1/learners/ada/content/ld_lesson_1/complete",
      "/api/v1/learners/ada/content/ld_lesson_2/complete",
    ]);

    // From a worked example the learner can go back to the lesson and return.
    await userEvent.click(screen.getByRole("button", { name: "‹ Back to the lesson" }));
    expect(await screen.findByRole("heading", { name: "The long division method" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Done, back to where I was" }));
    expect(await screen.findByRole("heading", { name: "Example 1: 672 / 12" })).toBeInTheDocument();
  });

  it("goes back to the path choice from the lesson's first part", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": example,
      "GET /api/v1/concepts/long_division/content": parts,
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));
    await userEvent.click(await screen.findByRole("button", { name: "‹ Back" }));

    expect(await screen.findByRole("heading", { name: "How do you want to start?" })).toBeInTheDocument();
  });

  it("switches between Simplified and Regular explanations and remembers the choice", async () => {
    localStorage.removeItem("tinsel.explanations");
    open({
      "GET /api/v1/learners/ada/next-activity": {
        ...lesson,
        content: { ...lesson.content!, regular_body: "Short version." },
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByText("Second paragraph.")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Simplified" })).toHaveAttribute(
      "aria-checked",
      "true",
    );

    await userEvent.click(screen.getByRole("radio", { name: "Regular" }));

    expect(screen.getByText("Short version.")).toBeInTheDocument();
    expect(screen.queryByText("Second paragraph.")).not.toBeInTheDocument();
    expect(localStorage.getItem("tinsel.explanations")).toBe("regular");
    localStorage.removeItem("tinsel.explanations");
  });

  it("shows the Simplified text in Regular mode when no Regular text exists", async () => {
    localStorage.setItem("tinsel.explanations", "regular");
    open({ "GET /api/v1/learners/ada/next-activity": lesson });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByText("Second paragraph.")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Regular" })).toHaveAttribute("aria-checked", "true");
    localStorage.removeItem("tinsel.explanations");
  });

  it("evaluation first starts with a question and grades the answer", async () => {
    const calls = open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/answers": {
        response_id: "r1",
        question_id: "ld_q1",
        submitted_answer: "55",
        is_correct: false,
        correct_answer: "56",
      },
    });

    await userEvent.click(await screen.findByRole("radio", { name: /Evaluation first/ }));
    await userEvent.click(screen.getByRole("button", { name: "Start the evaluation" }));
    await userEvent.type(await screen.findByLabelText("Your answer"), "55");
    await userEvent.click(screen.getByRole("button", { name: "Check answer" }));

    expect(await screen.findByText(/Not quite/)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(
      "Not quite. You answered 55. The correct answer is 56.",
    );
    expect(screen.getByText(/answer this question again after you finish them/)).toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({
      question_id: "ld_q1",
      submitted_answer: "55",
    });
    // No evaluation in progress (the API sent none), so this is practice.
    expect(calls.find((call) => call.method === "POST")?.path).toBe(
      "/api/v1/learners/ada/answers?context=practice",
    );
    expect(
      calls.some((call) => call.path.includes("path=evaluation_first")),
    ).toBe(true);
  });

  it("offers True and False for a true/false question", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": {
        ...question,
        question: { ...question.question!, question_type: "true_false", options: [] },
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByRole("radio", { name: "True" })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "False" })).toBeInTheDocument();
  });

  it("says when everything available is done", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": {
        ...lesson,
        activity_type: "none",
        content: null,
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));

    expect(await screen.findByText(/up to date on Long division/)).toBeInTheDocument();
  });

  it("counts through the evaluation and shows the results at the end", async () => {
    const items = [
      { question_id: "q1", prompt: "Easy one?", difficulty: 0.2, is_correct: true },
      { question_id: "q2", prompt: "Medium one?", difficulty: 0.5, is_correct: true },
      { question_id: "q3", prompt: "Hard one?", difficulty: 0.8, is_correct: false },
    ];
    const inEvaluation = {
      ...question,
      evaluation: { total: 3, answered: 2, correct: 2, items: items.slice(0, 2) },
    };
    const afterIt = {
      ...lesson,
      path: "evaluation_first" as const,
      evaluation: { total: 3, answered: 3, correct: 2, items },
    };
    let served = 0;
    const calls = open({
      "GET /api/v1/learners/ada/next-activity": () =>
        served++ === 0 ? inEvaluation : afterIt,
      "POST /api/v1/learners/ada/answers": {
        response_id: "r1",
        question_id: "ld_q1",
        submitted_answer: "55",
        is_correct: false,
      },
    });

    await userEvent.click(await screen.findByRole("radio", { name: /Evaluation first/ }));
    await userEvent.click(screen.getByRole("button", { name: "Start the evaluation" }));

    expect(await screen.findByText("Evaluation · question 3 of 3")).toBeInTheDocument();
    // Difficulty 0.5 shows as Medium.
    expect(screen.getByText("Medium")).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("Your answer"), "55");
    await userEvent.click(screen.getByRole("button", { name: "Check answer" }));

    expect(await screen.findByText(/Carry on with the evaluation/)).toBeInTheDocument();
    // Marked as an evaluation answer, so practice never fills the evaluation.
    expect(calls.find((call) => call.method === "POST")?.path).toBe(
      "/api/v1/learners/ada/answers?context=evaluation",
    );

    await userEvent.click(screen.getByRole("button", { name: "Next" }));

    expect(
      await screen.findByRole("heading", { name: "Thank you for completing the evaluation!" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/questions right/)).toHaveTextContent("You got 2 of 3 questions right.");
    expect(screen.getByText(/Strong at easy questions/)).toHaveTextContent("(1 of 1 right)");
    expect(screen.getByText(/More practice on hard questions/)).toHaveTextContent("(0 of 1 right)");
    expect(screen.getByText("See the 2 questions you got right")).toBeInTheDocument();
    expect(screen.getByText("Hard one?")).toBeInTheDocument();
    // Long division builds on short division, which needs work.
    expect(screen.getByText(/Building blocks to check/)).toBeInTheDocument();
    expect(screen.getByText(/Next comes the lesson and worked examples/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(screen.getByRole("heading", { name: "Long division step by step" })).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "See your evaluation results" }));

    expect(
      screen.getByRole("heading", { name: "Thank you for completing the evaluation!" }),
    ).toBeInTheDocument();
  });

  it("remembers the chosen path and resumes the session after a reload", async () => {
    open({ "GET /api/v1/learners/ada/next-activity": question });

    await userEvent.click(await screen.findByRole("radio", { name: /Evaluation first/ }));
    await userEvent.click(screen.getByRole("button", { name: "Start the evaluation" }));
    await screen.findByLabelText("Your answer");

    expect(localStorage.getItem("tinsel.path")).toBe("evaluation_first");

    // A phone browser reloading the tab remounts the page.
    cleanup();
    const calls = open({ "GET /api/v1/learners/ada/next-activity": question });

    expect(await screen.findByLabelText("Your answer")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Start the evaluation" })).toBeNull();
    expect(
      calls.some((call) => call.path.includes("path=evaluation_first")),
    ).toBe(true);

    await userEvent.click(screen.getByRole("button", { name: "Change" }));

    expect(await screen.findByRole("radio", { name: /Evaluation first/ })).toBeChecked();
  });

  it("confirms a correct answer", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/answers": {
        response_id: "r1",
        question_id: "ld_q1",
        submitted_answer: "56",
        is_correct: true,
        correct_answer: null,
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));
    await userEvent.type(await screen.findByLabelText("Your answer"), "56");
    await userEvent.click(screen.getByRole("button", { name: "Check answer" }));

    expect(await screen.findByRole("status")).toHaveTextContent(
      "Correct. Your answer, 56, is right. Well done.",
    );
    expect(screen.queryByText(/correct answer is/)).toBeNull();
  });

  it("shows how to work it out after an answer, open after a wrong one", async () => {
    localStorage.setItem("tinsel.explanations", "regular");
    open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/answers": {
        response_id: "r1",
        question_id: "ld_q1",
        submitted_answer: "55",
        is_correct: false,
        correct_answer: "56",
        working: "1. Divide 672 by 12, every step written out.\n\nAnswer: 56",
        working_regular: "1. 672 ÷ 12 = 56.\n\nAnswer: 56",
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));
    await userEvent.type(await screen.findByLabelText("Your answer"), "55");
    await userEvent.click(screen.getByRole("button", { name: "Check answer" }));

    const working = (await screen.findByText("How to work it out")).closest("details");
    expect(working).toHaveAttribute("open");
    // The learner reads Regular explanations, so the Regular working shows.
    expect(screen.getByText(/672 ÷ 12 = 56/)).toBeInTheDocument();
    expect(screen.getByText(/See how to work it out below/)).toBeInTheDocument();
  });

  it("keeps the working closed after a right answer", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/answers": {
        response_id: "r1",
        question_id: "ld_q1",
        submitted_answer: "56",
        is_correct: true,
        correct_answer: null,
        working: "1. Divide 672 by 12.\n\nAnswer: 56",
        working_regular: "",
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Start with the lesson" }));
    await userEvent.type(await screen.findByLabelText("Your answer"), "56");
    await userEvent.click(screen.getByRole("button", { name: "Check answer" }));

    const working = (await screen.findByText("How to work it out")).closest("details");
    expect(working).not.toHaveAttribute("open");
  });

  it("reports a problem with the question without touching the answer", async () => {
    const calls = open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/question-reports": {
        report_id: "report_1",
        status: "open",
        already_reported: false,
      },
    });

    await userEvent.click(await screen.findByRole("radio", { name: /Evaluation first/ }));
    await userEvent.click(screen.getByRole("button", { name: "Start the evaluation" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Report a problem with this question" }),
    );

    const send = screen.getByRole("button", { name: "Send report" });
    expect(send).toBeDisabled();

    await userEvent.click(screen.getByRole("radio", { name: "The question is confusing" }));
    await userEvent.type(screen.getByLabelText("Tell us more (optional)"), "What is / ?");
    await userEvent.click(send);

    expect(
      await screen.findByText(/Thanks for telling us. The Tinsel team will check it./),
    ).toBeInTheDocument();
    const posts = calls.filter((call) => call.method === "POST");
    expect(posts).toHaveLength(1);
    expect(posts[0].body).toEqual({
      question_id: "ld_q1",
      reason: "unclear",
      note: "What is / ?",
    });
    // The question is still there to answer.
    expect(screen.getByRole("button", { name: "Check answer" })).toBeInTheDocument();
  });

  it("says when the learner already reported the question", async () => {
    open({
      "GET /api/v1/learners/ada/next-activity": question,
      "POST /api/v1/learners/ada/question-reports": {
        report_id: "report_1",
        status: "open",
        already_reported: true,
      },
    });

    await userEvent.click(await screen.findByRole("radio", { name: /Evaluation first/ }));
    await userEvent.click(screen.getByRole("button", { name: "Start the evaluation" }));
    await userEvent.click(
      await screen.findByRole("button", { name: "Report a problem with this question" }),
    );
    await userEvent.click(
      screen.getByRole("radio", { name: "The answer or marking looks wrong" }),
    );
    await userEvent.click(screen.getByRole("button", { name: "Send report" }));

    expect(
      await screen.findByText(/already reported this question/),
    ).toBeInTheDocument();
  });
});
