import { useLocation } from "react-router";

import { feedbackHref } from "../lib/feedback";

/**
 * Under every signed-in page: send feedback (testers), and the privacy notice.
 * The feedback link is VITE_FEEDBACK_URL (for example a form) when set,
 * otherwise an email to Tinsel with the page filled in.
 */
export function AppFooter() {
  const { pathname } = useLocation();

  return (
    <footer className="app-footer">
      <a href={feedbackHref(import.meta.env.VITE_FEEDBACK_URL, pathname)}>
        Send feedback
      </a>
      <a href="/privacy">Privacy</a>
    </footer>
  );
}
