// Takes the app pictures on the landing page from the real app, in light and
// dark, with simulated data. See README.md in this folder.
//
//   node tools/landing-pictures/capture.mjs [--out <dir>]

import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readdirSync, rmSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright");

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const API = "http://127.0.0.1:8765";
const WEB = "http://localhost:5180";
const STUDENT = "Amaka Obi";
const TEACHER = "Mrs Bello"; // seeded by tools/e2e/serve_api.py
const PYTHON = process.env.TINSEL_PYTHON ? resolve(process.env.TINSEL_PYTHON) : "python3";
const MARGIN = 20; // page background kept around a picture, in CSS pixels

const outFlag = process.argv.indexOf("--out");
const outDir = resolve(
  outFlag > 0 ? process.argv[outFlag + 1] : join(ROOT, "apps/web/public/media/landing"),
);
const work = mkdtempSync(join(tmpdir(), "tinsel-landing-"));
const children = [];

function start(command, args, options) {
  children.push(spawn(command, args, { stdio: ["ignore", "ignore", "inherit"], detached: true, ...options }));
}

async function waitFor(url) {
  for (let tries = 0; tries < 240; tries += 1) {
    try {
      if ((await fetch(url)).ok) return;
    } catch {
      // not up yet
    }
    await new Promise((done) => setTimeout(done, 500));
  }
  throw new Error(`Nothing answered at ${url}`);
}

async function api(path, body) {
  const response = await fetch(API + path, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      "X-Tinsel-Dev-User": STUDENT,
      "X-Tinsel-Institution": "tinsel_independent",
    },
    body: body && JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${path}: ${response.status} ${await response.text()}`);
  return response.json();
}

/** Answer the concept's easiest questions: `right` correctly, then `wrong` not. */
async function practise(db, learner, conceptId, right, wrong) {
  const questions = db
    .prepare(
      "SELECT question_id, correct_answer, options FROM questions " +
        "WHERE concept_id = ? AND COALESCE(template_id, '') = '' ORDER BY difficulty, question_id",
    )
    .all(conceptId);
  for (const [index, question] of questions.slice(0, right + wrong).entries()) {
    const other = JSON.parse(question.options || "[]").find((item) => item !== question.correct_answer);
    await api(`/api/v1/learners/${learner}/answers?context=practice`, {
      question_id: question.question_id,
      submitted_answer: index < right ? question.correct_answer : (other ?? "0"),
    });
  }
}

/** Wait for data and layout to stop moving, so the measured boxes stay true. */
async function settle(page) {
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(800);
}

/** Save the part of the page that holds these elements, with a margin round it. */
async function save(page, name, locators, margin = MARGIN) {
  await settle(page);
  const boxes = [];
  for (const locator of locators) boxes.push(await locator.first().boundingBox());
  const scroll = await page.evaluate(() => scrollY);
  const left = Math.min(...boxes.map((box) => box.x)) - margin;
  const top = Math.min(...boxes.map((box) => box.y)) + scroll - margin;
  const right = Math.max(...boxes.map((box) => box.x + box.width)) + margin;
  const bottom = Math.max(...boxes.map((box) => box.y + box.height)) + scroll + margin;
  await write(page, name, { fullPage: true, clip: { x: left, y: top, width: right - left, height: bottom - top } });
}

/** Take the same picture in light and dark: the app follows the device setting. */
async function write(page, name, options) {
  for (const theme of ["light", "dark"]) {
    await page.emulateMedia({ colorScheme: theme });
    await page.locator(`html[data-theme="${theme}"]`).waitFor();
    await page.waitForTimeout(300);
    const png = join(work, `${name}-${theme}.png`);
    await page.screenshot({ path: png, ...options });
    const made = spawnSync(
      process.env.FFMPEG || "ffmpeg",
      ["-v", "error", "-y", "-i", png, "-c:v", "libwebp", "-quality", "82", join(outDir, `${name}-${theme}.webp`)],
      { stdio: "inherit" },
    );
    if (made.status !== 0) throw new Error(`FFmpeg could not write ${name}`);
  }
}

async function signIn(browser, name, width, height) {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 2,
    colorScheme: "light",
  });
  // The developer sign-in strip is never shown to learners.
  await context.addInitScript(() =>
    addEventListener("DOMContentLoaded", () => {
      const style = document.createElement("style");
      style.textContent = ".dev-banner { display: none !important; }";
      document.head.append(style);
    }),
  );
  const page = await context.newPage();
  await page.goto(`${WEB}/sign-in`);
  await page.getByLabel("Your name").fill(name);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("button", { name: "Sign out" }).waitFor();
  await page.evaluate(() => document.fonts.ready);
  return page;
}

async function captureStudent(browser) {
  const card = (page, heading) => page.locator(".card", { hasText: heading });

  // The student's home page, wide and on a phone.
  const wide = await signIn(browser, STUDENT, 1000, 800);
  await card(wide, "Your concepts").first().waitFor();
  await save(wide, "home", [card(wide, "Recommended next"), card(wide, "Your concepts")]);

  const phone = await signIn(browser, STUDENT, 390, 800);
  await card(phone, "Recommended next").first().waitFor();
  await save(phone, "home-phone", [card(phone, "Recommended next")]);

  // The lesson: the still shown before the demo video plays.
  const concept = await wide.locator("a", { hasText: /^Start / }).first().getAttribute("href");
  await wide.setViewportSize({ width: 1120, height: 630 });
  await wide.goto(WEB + concept);
  await wide.getByRole("button", { name: "Start with the lesson" }).click();
  await wide.getByRole("radio", { name: "Simplified" }).waitFor();
  await settle(wide);
  await wide.evaluate(() => scrollTo(0, 0));
  await write(wide, "lesson", {});

  // A wrong answer, with the working shown.
  await phone.goto(WEB + concept);
  await phone.getByText("Evaluation first").click();
  await phone.getByRole("button", { name: "Start the evaluation" }).click();
  const choices = phone.locator("form.question label.choice");
  await choices.last().click();
  await phone.getByRole("button", { name: "Check answer" }).click();
  await phone.locator("details.working").waitFor();
  await save(phone, "question", [
    phone.getByText(/Evaluation · question/i),
    phone.locator("form.question"),
    phone.locator("details.working"),
  ]);
}

async function captureClass(browser) {
  const page = await signIn(browser, TEACHER, 1000, 800);
  await page.goto(`${WEB}/teach/jss1`);
  const map = page.locator(".card", { hasText: "Class mastery map" });
  await map.first().waitFor();
  await save(page, "class", [
    map.getByText("Mastered", { exact: true }),
    map.locator("thead"),
    map.locator("tbody tr", { hasText: "Changing base two to base ten" }),
  ], 6);
}

async function main() {
  mkdirSync(outDir, { recursive: true });
  // TMPDIR puts the API's throwaway data where this script can read it.
  start(PYTHON, [join(ROOT, "tools/e2e/serve_api.py"), "--port", "8765"], {
    env: { ...process.env, TMPDIR: work },
  });
  start("npx", ["vite", "--port", "5180", "--strictPort"], {
    cwd: join(ROOT, "apps/web"),
    env: { ...process.env, VITE_AUTH_MODE: "development", TINSEL_API_PROXY: API },
  });
  await Promise.all([waitFor(`${API}/health`), waitFor(WEB)]);

  const browser = await chromium.launch();
  try {
    const first = await signIn(browser, STUDENT, 1000, 800);
    await first.locator(".class-picker select").selectOption({ label: "JSS1" });
    await first.waitForTimeout(1500);

    const data = readdirSync(work).find((name) => name.startsWith("tinsel-e2e-"));
    const db = new DatabaseSync(join(work, data, "data/institutions/tinsel_independent.db"), {
      readOnly: true,
    });
    const learner = encodeURIComponent((await api("/api/v1/me")).account.account_id);
    await practise(db, learner, "jss1_large_numbers", 6, 0);
    await practise(db, learner, "jss1_factors_multiples", 6, 0);
    await practise(db, learner, "jss1_fraction_types", 5, 1);
    await practise(db, learner, "jss1_prime_factorisation", 3, 1);
    await practise(db, learner, "jss1_hcf", 0, 4); // the gap
    db.close();

    await Promise.all([captureStudent(browser), captureClass(browser)]);
  } finally {
    await browser.close();
  }
  console.log(`Saved to ${outDir}`);
}

main()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(() => {
    for (const child of children) {
      try {
        process.kill(-child.pid);
      } catch {
        // already stopped
      }
    }
    setTimeout(() => rmSync(work, { recursive: true, force: true }), 500);
  });
