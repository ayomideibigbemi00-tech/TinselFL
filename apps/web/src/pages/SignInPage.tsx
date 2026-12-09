import { SignIn } from "@clerk/react";
import { useState, type FormEvent } from "react";

import lockup from "../assets/tinsel-edu-lockup-reversed.svg";
import { useSession } from "../session/session";

const CHAIN = [
  { name: "Place value", state: "Mastered" },
  { name: "Multiplication facts", state: "Mastered" },
  { name: "Short division", state: "Gap found" },
  { name: "Long division", state: "Not started" },
];

export function SignInPage() {
  const session = useSession();

  return (
    <div className="signin">
      <section className="signin-hero">
        <img src={lockup} alt="Tinsel Edu" height={40} />
        <h1>
          Know what you know.
          <br />
          Learn what comes next.
        </h1>
        <p>
          Tinsel tracks your mastery of every concept, spots the gaps and missing
          building blocks, and suggests what to study next.
        </p>
        <div className="signin-chain" aria-label="Example: how concepts build on each other">
          <span className="signin-chain-title">How concepts build on each other</span>
          {CHAIN.map((item) => (
            <div key={item.name} className="signin-chain-row">
              <span>{item.name}</span>
              <span>{item.state}</span>
            </div>
          ))}
        </div>
        <p className="signin-foot">For schools and for independent learners.</p>
      </section>
      <section className="signin-panel">
        {session.mode === "clerk" ? (
          <SignIn routing="hash" withSignUp />
        ) : (
          <DevelopmentSignIn />
        )}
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
      <p className="muted">
        Local development sign-in. Type any name; a new name creates a new
        learner. With Clerk configured, this is replaced by email and Google
        sign-in.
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
