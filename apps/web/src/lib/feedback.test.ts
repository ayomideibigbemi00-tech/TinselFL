import { describe, expect, it } from "vitest";

import { FEEDBACK_EMAIL, feedbackHref } from "./feedback";

describe("feedbackHref", () => {
  it("uses a configured https link", () => {
    expect(feedbackHref(" https://forms.example/tinsel ", "/learn")).toBe(
      "https://forms.example/tinsel",
    );
  });

  it("falls back to an email that names the page", () => {
    const href = feedbackHref(undefined, "/concepts/fractions");

    expect(href.startsWith(`mailto:${FEEDBACK_EMAIL}?`)).toBe(true);
    expect(decodeURIComponent(href)).toContain("Page: /concepts/fractions");
  });

  it("ignores links that are not https", () => {
    expect(feedbackHref("javascript:alert(1)", "/")).toMatch(/^mailto:/);
    expect(feedbackHref("http://forms.example", "/")).toMatch(/^mailto:/);
  });
});
