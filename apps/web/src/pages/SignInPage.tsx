import { SignIn, SignUp } from "@clerk/react";
import { useState, type FormEvent } from "react";

import lockup from "../assets/tinsel-edu-lockup-reversed.svg";
import { SIGN_IN_PATH, SIGN_UP_PATH, signedOutPage } from "../session/paths";
import { useSession } from "../session/session";

export function SignInPage() {
  const session = useSession();

  return (
    <div className="signin">
      <section className="signin-hero">
        <img src={lockup} alt="Tinsel Edu" height={40} />
        <h1>For the acquisition of infinite knowledge</h1>
        <p>Tinsel finds your gaps and shows you what to learn next.</p>
      </section>
      <section className="signin-panel">
        {session.mode === "clerk" ? (
          // Separate pages, not Clerk's combined "continue" flow. Sign-up asks
          // for first and last name, email and password, or Google; sign-in
          // asks for email and password (with "Forgot password?"), or Google.
          // Each page's footer links to the other.
          signedOutPage(window.location.pathname) === "sign-up" ? (
            <SignUp routing="hash" signInUrl={SIGN_IN_PATH} />
          ) : (
            <SignIn routing="hash" signUpUrl={SIGN_UP_PATH} />
          )
        ) : (
          <DevelopmentSignIn />
        )}
        <a className="signin-privacy" href="/privacy">
          Privacy and cookies
        </a>
      </section>
    </div>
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
      <h2>Developer sign-in</h2>
      <p className="muted">
        For local testing only: type any name. Learners never see this. With a
        Clerk key set, this panel is replaced by sign-up and sign-in with email
        and password (with a show-password button and a forgot-password code by
        email) or Google.
      </p>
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
      <button className="button" type="submit">
        Sign in
      </button>
    </form>
  );
}
