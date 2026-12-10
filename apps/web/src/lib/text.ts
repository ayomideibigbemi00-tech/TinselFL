// Curriculum text is written in files wrapped at about 80 characters. Shown
// as-is (white-space: pre-wrap), those hard line breaks split sentences
// mid-line, which looks broken on a phone. These helpers turn the source into
// paragraphs whose ordinary wrapped lines are joined, while keeping the line
// breaks that carry meaning: list items, indented formulas and short lines.

// A line that must start on its own line: indented (a formula or a list
// item's continuation), a bullet, or a numbered or lettered step.
const STARTS_OWN_LINE = /^(\s|[-*•] |\d+[.)] |[a-z][.)] )/;

// A line shorter than this that ends a sentence or introduces something was
// broken on purpose (e.g. "Answer: 5." followed by "Check: ...").
const SHORT_LINE = 60;

// A list item's wrapped text is indented by up to three spaces; formulas use
// four or more.
const LIST_CONTINUATION = /^ {1,3}\S/;

function keepBreakAfter(line: string, next: string): boolean {
  // "- Equal widths are\n  easiest." is one wrapped list item: join it, unless
  // the line before ends with ":" and so introduces the indented line.
  if (LIST_CONTINUATION.test(next) && !/:\s*$/.test(line)) {
    return false;
  }

  if (STARTS_OWN_LINE.test(next) || /^\s/.test(line)) {
    return true;
  }

  const trimmed = line.trimEnd();
  return trimmed.length < SHORT_LINE && /[.:;?!]$/.test(trimmed);
}

/** Join the hard-wrapped lines of one paragraph. */
export function unwrapParagraph(paragraph: string): string {
  const lines = paragraph.split("\n");
  let result = lines[0];

  for (let index = 1; index < lines.length; index += 1) {
    const line = lines[index];
    result += keepBreakAfter(lines[index - 1], line)
      ? `\n${line}`
      : ` ${line.trimStart()}`;
  }

  return result;
}

/** Split lesson or worked-example text into display paragraphs. */
export function contentParagraphs(body: string): string[] {
  return body
    .replace(/\r\n/g, "\n")
    .split(/\n{2,}/)
    .filter((paragraph) => paragraph.trim() !== "")
    .map(unwrapParagraph);
}

/** A run of lines inside one paragraph: ordinary text, or a figure (lines
 * indented by four or more spaces, such as a sum set out in columns or a
 * worked line of algebra) that must keep its spacing. */
export interface ParagraphSegment {
  kind: "text" | "figure";
  text: string;
}

const FIGURE_LINE = /^ {4,}\S/;

/** Split a display paragraph into text and figure segments. Figures lose the
 * shared four-space indent and are shown in a fixed-width font, so digits in
 * columns stay lined up. */
export function paragraphSegments(paragraph: string): ParagraphSegment[] {
  const segments: ParagraphSegment[] = [];

  for (const line of paragraph.split("\n")) {
    const kind = FIGURE_LINE.test(line) ? "figure" : "text";
    const text = kind === "figure" ? line.slice(4) : line;
    const last = segments[segments.length - 1];

    if (last && last.kind === kind) {
      last.text += `\n${text}`;
    } else {
      segments.push({ kind, text });
    }
  }

  return segments;
}
