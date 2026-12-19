/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Node's process, without adding Node's types to the app's type check.
declare const process: { env: Record<string, string | undefined> };

// In development the API runs on :8000 and the web app proxies /api to it,
// so the browser sees one origin and no CORS set-up is needed. The end-to-end
// tests point it at their own throwaway API (TINSEL_API_PROXY).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": process.env.TINSEL_API_PROXY || "http://127.0.0.1:8000",
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
    // Browser end-to-end tests run with Playwright (npm run e2e), not Vitest.
    exclude: ["e2e/**", "node_modules/**"],
  },
});
