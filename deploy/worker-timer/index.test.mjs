// Run with: node --test deploy/worker-timer/index.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

import { startWorker } from "./index.js";

test("starts the content worker workflow on main", async () => {
  const calls = [];
  const result = await startWorker({ GITHUB_TOKEN: "secret" }, async (url, init) => {
    calls.push({ url, init });
    return { status: 204 };
  });

  assert.deepEqual(result, { ok: true, status: 204, detail: "" });
  assert.equal(
    calls[0].url,
    "https://api.github.com/repos/ayomideibigbemi00-tech/TinselFL/actions/workflows/content-worker.yml/dispatches",
  );
  assert.equal(calls[0].init.method, "POST");
  assert.equal(calls[0].init.headers.Authorization, "Bearer secret");
  assert.ok(calls[0].init.headers["User-Agent"]);
  assert.deepEqual(JSON.parse(calls[0].init.body), { ref: "main" });
});

test("another repository can be set", async () => {
  let seen = "";
  await startWorker({ GITHUB_TOKEN: "t", GITHUB_REPOSITORY: "me/fork" }, async (url) => {
    seen = url;
    return { status: 204 };
  });
  assert.match(seen, /repos\/me\/fork\/actions/);
});

test("no token: nothing is called", async () => {
  const result = await startWorker({}, async () => {
    throw new Error("should not be called");
  });
  assert.equal(result.ok, false);
});

test("a refusal is reported, not thrown", async () => {
  const result = await startWorker({ GITHUB_TOKEN: "t" }, async () => ({ status: 401 }));
  assert.deepEqual(result, { ok: false, status: 401, detail: "" });
});
