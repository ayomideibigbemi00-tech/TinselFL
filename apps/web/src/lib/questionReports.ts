import type { QuestionReportReason } from "../api/types";

/** What learners choose from, and what staff read, for each reason. */
export const REPORT_REASONS: { value: QuestionReportReason; label: string }[] = [
  { value: "answer", label: "The answer or marking looks wrong" },
  { value: "unclear", label: "The question is confusing" },
  { value: "display", label: "A typo, or something shows wrongly" },
  { value: "other", label: "Something else" },
];

export const REPORT_REASON_LABEL: Record<QuestionReportReason, string> = Object.fromEntries(
  REPORT_REASONS.map((item) => [item.value, item.label]),
) as Record<QuestionReportReason, string>;

/** Same limit as the API (tinsel_edu.question_reports.MAX_NOTE_CHARACTERS). */
export const MAX_REPORT_NOTE = 500;
