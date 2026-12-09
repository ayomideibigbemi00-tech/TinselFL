import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { SessionContext, type Session } from "../session/session";
import { SignInPage } from "./SignInPage";

const clerkProps: Record<string, unknown> = {};

vi.mock("@clerk/react", () => ({
  SignIn: (props: Record<string, unknown>) => {
    Object.assign(clerkProps, { SignIn: props });
    return <div>Clerk sign-in</div>;
  },
  SignUp: (props: Record<string, unknown>) => {
    Object.assign(clerkProps, { SignUp: props });
    return <div>Clerk sign-up</div>;
  },
}));

const clerkSession: Session = {
  mode: "clerk",
  status: "signed-out",
  authHeaders: async () => ({}),
  signOut: () => undefined,
};

function renderAt(path: string) {
  window.history.pushState(null, "", path);
  render(
    <SessionContext.Provider value={clerkSession}>
      <SignInPage />
    </SessionContext.Provider>,
  );
}

describe("SignInPage with Clerk", () => {
  afterEach(() => {
    window.history.pushState(null, "", "/");
    for (const key of Object.keys(clerkProps)) delete clerkProps[key];
  });

  it("shows the sign-in page, linking to sign-up, not the combined flow", () => {
    renderAt("/sign-in");

    expect(screen.getByText("Clerk sign-in")).toBeInTheDocument();
    expect(clerkProps.SignIn).toMatchObject({ signUpUrl: "/sign-up" });
    expect(clerkProps.SignIn).not.toHaveProperty("withSignUp");
  });

  it("shows the sign-up page, linking to sign-in", () => {
    renderAt("/sign-up");

    expect(screen.getByText("Clerk sign-up")).toBeInTheDocument();
    expect(clerkProps.SignUp).toMatchObject({ signInUrl: "/sign-in" });
  });

  it("shows sign-in on any other page a signed-out visitor opens", () => {
    renderAt("/learn");

    expect(screen.getByText("Clerk sign-in")).toBeInTheDocument();
  });
});
