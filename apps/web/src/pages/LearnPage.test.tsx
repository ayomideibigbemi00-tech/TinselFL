import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { CONCEPTS, ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { LearnPage } from "./LearnPage";

const subject = (subject_id: string, name: string, class_level: "jss1" | "ss2") => ({
  subject_id,
  name,
  field_id: "mathematics",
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
});
