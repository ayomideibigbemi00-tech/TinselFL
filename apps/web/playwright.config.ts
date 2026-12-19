import { defineConfig, devices } from "@playwright/test";

// Browser end-to-end tests: the real web app against a real, throwaway API
// (tools/e2e/serve_api.py seeds simulated data into a temporary folder).
// Run with `npm run e2e` from apps/web; see e2e/README.md.

declare const process: { env: Record<string, string | undefined> };

const API_PORT = 8765;
const WEB_PORT = 5180;
const PYTHON = process.env.TINSEL_PYTHON || "python3";

export default defineConfig({
  testDir: "./e2e",
  // One shared database, so the flows run in order, one at a time.
  workers: 1,
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "off",
    screenshot: "only-on-failure",
  },
  projects: [
    // Most testers will use a phone.
    { name: "phone", use: { ...devices["Pixel 7"] } },
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
  ],
  webServer: [
    {
      command: `${PYTHON} ../../tools/e2e/serve_api.py --port ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/health`,
      timeout: 180_000,
      reuseExistingServer: false,
      stdout: "pipe",
    },
    {
      command: `npx vite --port ${WEB_PORT} --strictPort`,
      url: `http://localhost:${WEB_PORT}`,
      timeout: 120_000,
      reuseExistingServer: false,
      env: {
        VITE_AUTH_MODE: "development",
        TINSEL_API_PROXY: `http://127.0.0.1:${API_PORT}`,
      },
    },
  ],
});
