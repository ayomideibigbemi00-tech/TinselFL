import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { LearnPage } from "./LearnPage";

const subject = (
  subject_id: string,
  name: string,
  class_level: "jss1" | "ss2",
  field_id = "mathematics",
) => ({
  subject_id,
  name,
  field_id,
  description: "",
  class_level,
});

describe("LearnPage", () => {
  it("opens on the learner's own class", async () => {
    fakeFetch({
      "GET /api/v1/me": {
        ...ME,
        memberships: [{ ...ME.memberships[0], class_level: "ss2" }],
      },
      "GET /api/v1/subjects": [
        subject("jss1_mathematics", "JSS1 Mathematics", "jss1"),
        subject("sss2_mathematics", "SS2 General Mathematics", "ss2"),
      ],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/subjects/sss2_mathematics/topics": [],
      "GET /api/v1/subjects/jss1_mathematics/topics": [],
    });
    renderAs(<LearnPage />);

    expect(
      await screen.findByRole("tab", { name: "SS2 General Mathematics", selected: true }),
    ).toBeInTheDocument();
  });

  it("shows only the chosen subject's classes", async () => {
    localStorage.setItem("tinsel.subject", "english");
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/fields": [
        { field_id: "mathematics", name: "Mathematics", description: "" },
        { field_id: "english", name: "English", description: "" },
      ],
      "GET /api/v1/subjects": [
        subject("jss1_mathematics", "JSS1 Mathematics", "jss1"),
        subject("jss1_english", "JSS1 English", "jss1", "english"),
        subject("sss2_english", "SS2 English", "ss2", "english"),
      ],
      "GET /api/v1/learners/ada/mastery-map": CONCEPTS,
      "GET /api/v1/subjects/jss1_english/topics": [],
      "GET /api/v1/subjects/sss2_english/topics": [],
    });
    renderAs(<LearnPage />);

    expect(await screen.findByRole("tab", { name: "JSS1 English" })).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "JSS1 Mathematics" })).not.toBeInTheDocument();
    localStorage.clear();
  });
});
