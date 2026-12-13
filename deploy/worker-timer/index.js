// Cloudflare Worker that starts the GitHub content worker every 30 minutes.
// GitHub's own timer (cron in .github/workflows/content-worker.yml) is
// best-effort on free accounts and skipped hours at a time in December 2026.
//
// Secret: GITHUB_TOKEN (fine-grained, only this repository,
// "Actions: Read and write"; the same kind as Run now's TINSEL_GITHUB_TOKEN).
// Optional variable: GITHUB_REPOSITORY (default below).
// See docs/content-generation.md, "A steadier timer".

const DEFAULT_REPOSITORY = "ayomideibigbemi00-tech/TinselFL";
const WORKFLOW = "content-worker.yml";

export async function startWorker(env, fetcher = fetch) {
  if (!env.GITHUB_TOKEN) {
    return { ok: false, status: 0, detail: "GITHUB_TOKEN is not set" };
  }

  const repository = env.GITHUB_REPOSITORY || DEFAULT_REPOSITORY;
  const response = await fetcher(
    `https://api.github.com/repos/${repository}/actions/workflows/${WORKFLOW}/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "tinsel-worker-timer",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ref: "main" }),
    },
  );

  // 204 = started. Anything else: log the status only (no token, no body).
  return { ok: response.status === 204, status: response.status, detail: "" };
}

export default {
  async scheduled(_controller, env, ctx) {
    ctx.waitUntil(
      startWorker(env).then((result) =>
        console.log(`content worker start: ${result.ok ? "ok" : "failed"} ${result.status} ${result.detail}`),
      ),
    );
  },

  // Visiting the Worker's URL does nothing but say what it is.
  async fetch() {
    return new Response("Tinsel content worker timer. Nothing to see here.\n", {
      headers: { "Content-Type": "text/plain" },
    });
  },
};
