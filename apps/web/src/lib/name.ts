import type { Me } from "../api/types";

/** The learner's name, or null. Never an account ID. */
export function learnerName(me: Me): string | null {
  const name = me.account.display_name.trim();
  return name ? name : null;
}

export function firstName(name: string): string {
  return name.split(/\s+/)[0];
}

export function initials(name: string): string {
  return name
    .split(/\s+/)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("")
    .slice(0, 2);
}
