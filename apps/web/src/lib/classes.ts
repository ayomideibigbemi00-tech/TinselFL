import type { ClassLevel } from "../api/types";

/** School classes, in order (tinsel_edu.class_levels.CLASS_LEVELS). */
export const CLASS_LEVELS: ClassLevel[] = ["jss1", "jss2", "jss3", "ss1", "ss2", "ss3"];

export const CLASS_LABEL: Record<ClassLevel, string> = {
  jss1: "JSS1",
  jss2: "JSS2",
  jss3: "JSS3",
  ss1: "SS1",
  ss2: "SS2",
  ss3: "SS3",
};

export function classLabel(level: ClassLevel | ""): string {
  return level ? CLASS_LABEL[level] : "No class yet";
}
