import { useCallback, useState } from "react";

import type { LearningContent } from "../api/types";

/** How lessons and worked examples are explained. */
export type ExplanationLevel = "simplified" | "regular";

export const EXPLANATION_LEVELS: { id: ExplanationLevel; label: string; hint: string }[] = [
  {
    id: "simplified",
    label: "Simplified",
    hint: "Every word explained, every step shown",
  },
  {
    id: "regular",
    label: "Regular",
    hint: "Every step shown, in fewer words",
  },
];

const KEY = "tinsel.explanations";

/** The saved choice on this device; Simplified until the learner changes it. */
export function readExplanationLevel(): ExplanationLevel {
  try {
    return localStorage.getItem(KEY) === "regular" ? "regular" : "simplified";
  } catch {
    return "simplified";
  }
}

export function saveExplanationLevel(level: ExplanationLevel): void {
  try {
    localStorage.setItem(KEY, level);
  } catch {
    // Storage can be blocked (private browsing); the choice then lasts this visit.
  }
}

/** The text to show: the Regular version when chosen and written, else Simplified. */
export function explanationText(
  content: Pick<LearningContent, "body" | "regular_body">,
  level: ExplanationLevel,
): string {
  const regular = content.regular_body?.trim() ?? "";
  return level === "regular" && regular ? regular : content.body;
}

/** The learner's explanation level, saved on this device whenever it changes. */
export function useExplanationLevel(): [ExplanationLevel, (level: ExplanationLevel) => void] {
  const [level, setLevel] = useState<ExplanationLevel>(readExplanationLevel);
  const choose = useCallback((next: ExplanationLevel) => {
    saveExplanationLevel(next);
    setLevel(next);
  }, []);
  return [level, choose];
}
