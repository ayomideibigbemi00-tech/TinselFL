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
