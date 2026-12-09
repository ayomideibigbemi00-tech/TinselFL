// Separate pages for signing in and signing up, each linking to the other
// ("Don't have an account? Sign up" / "Already have an account? Sign in").
export const SIGN_IN_PATH = "/sign-in";
export const SIGN_UP_PATH = "/sign-up";

/** Which signed-out page a path shows. Anything else shows sign-in. */
export function signedOutPage(pathname: string): "sign-in" | "sign-up" {
  return pathname === SIGN_UP_PATH || pathname.startsWith(`${SIGN_UP_PATH}/`)
    ? "sign-up"
    : "sign-in";
}

export const HOME_PATH = "/";
export const PRIVACY_PATH = "/privacy";

/**
 * What a signed-out visitor sees at a path: the public landing page at the
 * site root, the privacy notice, or sign-in / sign-up. Any other path (a deep
 * link such as /learn) shows sign-in, so the visitor lands there once signed in.
 */
export function signedOutView(
  pathname: string,
): "landing" | "privacy" | "sign-in" | "sign-up" {
  if (pathname === HOME_PATH) {
    return "landing";
  }

  if (pathname === PRIVACY_PATH) {
    return "privacy";
  }

  return signedOutPage(pathname);
}

const NAVIGATE_EVENT = "tinsel:navigate";

/**
 * Moves between signed-out pages without reloading (the router only runs once
 * someone is signed in). App listens for this and for the browser's back button.
 */
export function navigateTo(path: string) {
  if (window.location.pathname + window.location.hash !== path) {
    window.history.pushState(null, "", path);
  }

  window.dispatchEvent(new Event(NAVIGATE_EVENT));
}

/** Calls back whenever the signed-out path changes. Returns an unsubscribe. */
export function onNavigate(callback: () => void): () => void {
  window.addEventListener(NAVIGATE_EVENT, callback);
  window.addEventListener("popstate", callback);

  return () => {
    window.removeEventListener(NAVIGATE_EVENT, callback);
    window.removeEventListener("popstate", callback);
  };
}
