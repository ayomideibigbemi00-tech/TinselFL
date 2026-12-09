import { SignIn } from "@clerk/react";
import { useState, type FormEvent } from "react";

import lockup from "../assets/tinsel-edu-lockup-reversed.svg";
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
          <SignIn routing="hash" withSignUp />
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
      <h2>Sign in (development)</h2>
      <p className="muted">Type any name. Clerk replaces this when configured.</p>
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
