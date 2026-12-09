import { vi } from "vitest";

import type { ConceptMastery, Me } from "../api/types";

export const ME: Me = {
  account: {
    account_id: "ada",
    display_name: "",
    email: "",
    is_platform_admin: false,
  },
  memberships: [
    {
      membership_id: "m1",
      account_id: "ada",
      institution_id: "tinsel_independent",
      role: "student",
      status: "active",
      class_level: "",
      requested_class_level: "",
    },
  ],
};

const concept = (
  concept_id: string,
  name: string,
  band: ConceptMastery["band"],
  prerequisites: string[] = [],
  topic_id = "arith_division",
): ConceptMastery => ({
  concept_id,
  name,
  subject_id: "arithmetic",
  topic_id,
  description: `${name} description`,
  prerequisites,
  band,
  attempts: band === "not_started" ? 0 : 3,
  class_level: "",
  presumed: false,
});

export const CONCEPTS: ConceptMastery[] = [
  concept("multiplication_facts", "Multiplication facts", "mastered", [], "arith_multiplication"),
  concept("short_division", "Short division", "needs_work", ["multiplication_facts"]),
  concept("long_division", "Long division", "not_started", ["short_division"]),
];

export interface Call {
  method: string;
  path: string;
  headers: Record<string, string>;
  body: unknown;
}

type Handler = (call: Call) => unknown;

/** Replace fetch with a tiny in-memory API. Returns the recorded calls. */
export function fakeFetch(routes: Record<string, Handler | unknown>) {
  const calls: Call[] = [];

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = new URL(String(input), "http://localhost");
    const method = init.method ?? "GET";
    const call: Call = {
      method,
      path: url.pathname + url.search,
      headers: (init.headers ?? {}) as Record<string, string>,
      body: init.body ? JSON.parse(String(init.body)) : undefined,
    };
    calls.push(call);

    const key = Object.keys(routes).find((pattern) => {
      const [routeMethod, routePath] = pattern.split(" ");
      return routeMethod === method && url.pathname === routePath;
    });

    if (!key) {
      return new Response(JSON.stringify({ detail: "Not found" }), { status: 404 });
    }

    const route = routes[key];
    const result = typeof route === "function" ? (route as Handler)(call) : route;

    if (result instanceof Response) {
      return result;
    }

    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  });

  vi.stubGlobal("fetch", fetchMock);
  return calls;
}
