/** Tinsel's contact address (the same as on the privacy page). */
export const FEEDBACK_EMAIL = "ayomideibigbemi00@gmail.com";

/**
 * Where "Send feedback" goes. A configured https link (VITE_FEEDBACK_URL,
 * for example a form) wins; anything else falls back to an email with the
 * page the tester was on, so feedback says where the problem was.
 */
export function feedbackHref(configured: string | undefined, page: string): string {
  const url = (configured ?? "").trim();

  if (/^https:\/\/\S+$/i.test(url)) {
    return url;
  }

  const subject = encodeURIComponent("Tinsel feedback");
  const body = encodeURIComponent(
    `Page: ${page}\n\nWhat happened, or what would make Tinsel better?\n\n`,
  );

  return `mailto:${FEEDBACK_EMAIL}?subject=${subject}&body=${body}`;
}
