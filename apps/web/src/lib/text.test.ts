import { describe, expect, it } from "vitest";

import { contentParagraphs, unwrapParagraph } from "./text";

describe("unwrapParagraph", () => {
  it("joins lines that were only wrapped to fit the source file", () => {
    expect(
      unwrapParagraph(
        "So 1,000,000 is one million (six zeros), 1,000,000,000 is one billion (nine\nzeros) and so on.",
      ),
    ).toBe(
      "So 1,000,000 is one million (six zeros), 1,000,000,000 is one billion (nine zeros) and so on.",
    );
  });

  it("keeps each bullet and numbered step on its own line", () => {
    const text = "Each group has a name:\n- units,\n- then thousands,\n1. Fill the groups\n2. Join them";
    expect(unwrapParagraph(text)).toBe(text);
  });

  it("keeps indented formulas and the line after them", () => {
    const text =
      "The rule is\n    mean = Σfx / Σf\n(multiply each class mark by its frequency, add, and divide by the total\nfrequency).";
    expect(unwrapParagraph(text)).toBe(
      "The rule is\n    mean = Σfx / Σf\n(multiply each class mark by its frequency, add, and divide by the total frequency).",
    );
  });

  it("joins a wrapped list item but keeps an indented line it introduces", () => {
    expect(
      unwrapParagraph(
        "- Choose classes that do not overlap. Equal widths are\n  easiest.\n- The class mark is halfway between its ends:\n  for 10–19 it is 14.5.",
      ),
    ).toBe(
      "- Choose classes that do not overlap. Equal widths are easiest.\n- The class mark is halfway between its ends:\n  for 10–19 it is 14.5.",
    );
  });

  it("keeps a short line that ends a sentence", () => {
    const text = "Multiplying. Factorise, cancel, then multiply.\nDividing. Multiply by the reciprocal.";
    expect(unwrapParagraph(text)).toBe(text);
  });
});

describe("contentParagraphs", () => {
  it("splits on blank lines, handles Windows line endings and drops empty paragraphs", () => {
    expect(contentParagraphs("First line\r\nwraps here.\r\n\r\n\r\nSecond.\n\n")).toEqual([
      "First line wraps here.",
      "Second.",
    ]);
  });
});
