/** How hard a question is, in words a learner reads at a glance. */
export type DifficultyLevel = "easy" | "medium" | "hard";

export const DIFFICULTY_LABEL: Record<DifficultyLevel, string> = {
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
};

/** Question difficulty runs from 0 to 1; these bands split it in three. */
export function difficultyLevel(difficulty: number): DifficultyLevel {
  if (difficulty < 0.4) {
    return "easy";
  }

  return difficulty < 0.7 ? "medium" : "hard";
}
