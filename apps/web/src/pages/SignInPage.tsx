import { SignIn, SignUp } from "@clerk/react";
import { useState, type FormEvent } from "react";

import lockupDark from "../assets/tinsel-edu-lockup-reversed.svg";
import lockupLight from "../assets/tinsel-edu-lockup.svg";
import { PlainLink } from "../components/PlainLink";
import { ThemeToggle } from "../components/ThemeToggle";
import { useTheme } from "../lib/theme";
import { PRIVACY_PATH, SIGN_IN_PATH, SIGN_UP_PATH, signedOutPage } from "../session/paths";
import { useSession } from "../session/session";

export function SignInPage() {
  const session = useSession();
  const { theme } = useTheme();
  const isSignUp = signedOutPage(window.location.pathname) === "sign-up";

  return (
    <main className="signin">
      <div className="signin-shell">
        <div className="signin-brand">
          <PlainLink href="/" className="signin-logo" aria-label="Tinsel Edu home">
            <img
              src={theme === "dark" ? lockupDark : lockupLight}
              alt="Tinsel Edu"
              height={32}
            />
          </PlainLink>
        </div>

        <div className="signin-card-slot">
          {session.mode === "clerk" ? (
            // Separate pages, not Clerk's combined "continue" flow. Sign-up asks
            // for first and last name, email and password, or Google; sign-in
            // asks for email and password (with "Forgot password?"), or Google.
            // Each page's footer links to the other.
            isSignUp ? (
              <SignUp routing="hash" signInUrl={SIGN_IN_PATH} />
            ) : (
              <SignIn routing="hash" signUpUrl={SIGN_UP_PATH} />
            )
          ) : (
            <DevelopmentSignIn />
          )}
        </div>

        <footer className="signin-footer">
          <PlainLink className="signin-footer-link" href="/">
            Back to home
          </PlainLink>
          <div className="signin-footer-actions">
            <PlainLink className="signin-footer-link" href={PRIVACY_PATH}>
              Privacy and cookies
            </PlainLink>
            <ThemeToggle />
          </div>
        </footer>
      </div>
    </main>
  );
}

function DevelopmentSignIn() {
  const session = useSession();
  const [name, setName] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();

    if (name.trim()) {
      session.signInAs?.(name);
    }
  }

  return (
    <form className="card signin-dev" onSubmit={submit}>
      <div className="signin-dev-head">
        <h1>Sign in</h1>
        <p className="muted">
          Developer sign-in for local testing. Type any name to continue.
        </p>
      </div>
      <label className="field">
        <span>Your name</span>
        <input
          value={name}
          onChange={(event) => setName(event.target.value)}
          autoComplete="username"
          maxLength={64}
          required
        />
      </label>
      <button className="button signin-dev-submit" type="submit">
        Sign in
      </button>
      <p className="signin-dev-note muted">
        Learners never see this screen. With a Clerk key set, this card shows
        email, password and Google sign-in.
      </p>
    </form>
  );
}
