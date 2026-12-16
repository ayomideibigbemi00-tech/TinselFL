import { describe, expect, it } from "vitest";

import { fakeFetch } from "../test/fakeApi";
import { ApiError, createApi } from "./client";

describe("createApi", () => {
  it("sends auth and institution headers on every request", async () => {
    const calls = fakeFetch({ "GET /api/v1/subjects": [] });
    const api = createApi(async () => ({ Authorization: "Bearer t" }), () => "greenfield");

    await api.subjects();

    expect(calls[0].headers).toMatchObject({
      Authorization: "Bearer t",
      "X-Tinsel-Institution": "greenfield",
    });
  });

  it("raises the API's detail as an ApiError", async () => {
    fakeFetch({
      "GET /api/v1/me": () => new Response(JSON.stringify({ detail: "Sign in required" }), { status: 401 }),
    });
    const api = createApi(async () => ({}), () => null);

    await expect(api.me()).rejects.toEqual(new ApiError(401, "Sign in required"));
  });

  it("escapes identifiers in paths", async () => {
    const calls = fakeFetch({});
    const api = createApi(async () => ({}), () => null);

    await api.topics("a/b").catch(() => undefined);

    expect(calls[0].path).toBe("/api/v1/subjects/a%2Fb/topics");
  });

  it("joins FastAPI 422 validation error arrays and strips trailing baseUrl slashes", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": () =>
        new Response(
          JSON.stringify({
            detail: [{ msg: "Field required" }, { msg: "Value too long" }],
          }),
          { status: 422 },
        ),
    });
    const api = createApi(async () => ({}), () => null, "https://api.example.com///");

    await expect(api.me()).rejects.toEqual(
      new ApiError(422, "Field required; Value too long"),
    );
    expect(calls[0].path).toBe("/api/v1/me");
  });
});
