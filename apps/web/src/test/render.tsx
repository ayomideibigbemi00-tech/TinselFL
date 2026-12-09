import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, Route, Routes } from "react-router";

import { LearnerProvider } from "../session/learner";
import { SessionContext, type Session } from "../session/session";

export const devSession: Session = {
  mode: "development",
  status: "signed-in",
  authHeaders: async () => ({ "X-Tinsel-Dev-User": "ada" }),
  signOut: () => undefined,
};

/** Render a page as signed-in learner "ada" at a route. */
export function renderAs(
  element: ReactElement,
  {
    route = "/",
    path = "/",
    providerName = null,
  }: { route?: string; path?: string; providerName?: string | null } = {},
) {
  return render(
    <SessionContext.Provider value={{ ...devSession, providerName }}>
      <MemoryRouter initialEntries={[route]}>
        <LearnerProvider>
          <Routes>
            <Route path={path} element={element} />
          </Routes>
        </LearnerProvider>
      </MemoryRouter>
    </SessionContext.Provider>,
  );
}
