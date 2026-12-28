// Records Tinsel Edu's student demo video. See README.md in this folder.
//
//   node tools/demo-video/record.mjs [--out <dir>] [--keep-frames]
//
// It seeds a throwaway copy of the Mathematics curriculum, starts the API and
// the web app in developer sign-in mode, then films the real app in a phone
// frame with Playwright while a scripted student works through it. Output:
// tinsel-demo.mp4 (with a soft background tune from music.py),
// tinsel-demo-poster.jpg and tinsel-demo.vtt (the captions, with their times)
// in --out (default: apps/web/public/media).

import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");
const API = "http://127.0.0.1:8000";
const WEB = "http://localhost:5173";
const INSTITUTION = "tinsel_independent";
const STUDENT = "Amaka Obi";
const PYTHON = process.env.TINSEL_PYTHON || (process.platform === "win32" ? "python" : "python3");
const FFMPEG = process.env.FFMPEG || "ffmpeg";

const args = process.argv.slice(2);
const outDir = resolve(argValue("--out") ?? join(ROOT, "apps/web/public/media"));
const keepFrames = args.includes("--keep-frames");

function argValue(name) {
  const index = args.indexOf(name);
  return index >= 0 ? args[index + 1] : undefined;
}

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

// --- Servers -----------------------------------------------------------------

const children = [];

function run(command, commandArgs, options) {
  return new Promise((done, fail) => {
    const child = spawn(command, commandArgs, { stdio: "inherit", ...options });
    child.on("exit", (code) =>
      code === 0 ? done() : fail(new Error(`${command} exited with ${code}`)),
    );
  });
}

function start(command, commandArgs, options) {
  // Its own process group, so stopping it also stops what it started (npx
  // starts Vite as a child process).
  const child = spawn(command, commandArgs, {
    stdio: ["ignore", "ignore", "pipe"],
    detached: process.platform !== "win32",
    ...options,
  });
  let log = "";
  child.stderr.on("data", (chunk) => (log = (log + chunk).slice(-4000)));
  child.on("exit", (code) => {
    if (code && !stopping) console.error(`${command} stopped (${code}):\n${log}`);
  });
  children.push(child);
  return child;
}

let stopping = false;

function stopAll() {
  stopping = true;
  for (const child of children) {
    try {
      if (process.platform === "win32") spawn("taskkill", ["/pid", String(child.pid), "/T", "/F"]);
      else process.kill(-child.pid);
    } catch {
      // already stopped
    }
  }
}

async function waitFor(url, what) {
  for (let i = 0; i < 120; i += 1) {
    try {
      if ((await fetch(url)).ok) return;
    } catch {
      // not up yet
    }
    await sleep(500);
  }
  throw new Error(`${what} did not start at ${url}`);
}

async function assertFree(url, what) {
  try {
    await fetch(url);
  } catch {
    return;
  }
  throw new Error(`Something is already running at ${url}. Stop your own ${what} first.`);
}

// --- The student's history, written through the real API ---------------------

let db;
let dbFile;
let learnerId;

function headers() {
  return {
    "Content-Type": "application/json",
    "X-Tinsel-Dev-User": STUDENT,
    "X-Tinsel-Institution": INSTITUTION,
  };
}

async function api(path, body) {
  const response = await fetch(API + path, {
    method: body ? "POST" : "GET",
    headers: headers(),
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error(`${path}: ${response.status} ${await response.text()}`);
  return response.json();
}

/** Answer `right` questions correctly and `wrong` incorrectly, easiest first. */
async function practise(conceptId, right, wrong) {
  const questions = db
    .prepare(
      "SELECT question_id, correct_answer, options FROM questions " +
        "WHERE concept_id = ? AND COALESCE(template_id, '') = '' ORDER BY difficulty, question_id",
    )
    .all(conceptId);
  const plan = [...Array(right).fill(true), ...Array(wrong).fill(false)];
  if (questions.length < plan.length) throw new Error(`Not enough questions in ${conceptId}`);

  for (const [index, correct] of plan.entries()) {
    const question = questions[index];
    await api(`/api/v1/learners/${learnerId}/answers?context=practice`, {
      question_id: question.question_id,
      submitted_answer: correct ? question.correct_answer : wrongAnswer(question),
    });
  }
}

function wrongAnswer(question) {
  const options = JSON.parse(question.options || "[]");
  return options.find((option) => option !== question.correct_answer) ?? "0";
}

/**
 * The answer to the question the app is showing now. The API gives the same
 * question until it is answered, so asking for the next activity here sees
 * the question on screen; answer_key.py works out its answer.
 */
async function currentAnswer(conceptId, path, prompt) {
  const next = await api(
    `/api/v1/learners/${learnerId}/next-activity?path=${path}&concept_id=${encodeURIComponent(conceptId)}`,
  );
  if (next.question?.prompt.trim() !== prompt.trim()) {
    throw new Error(`The API's question is not the one on screen: ${prompt}`);
  }
  const answer = await output(PYTHON, [join(HERE, "answer_key.py"), dbFile, next.question.question_id]);
  return { answer: answer.trim(), typed: next.question.question_type === "short_answer" };
}

function output(command, commandArgs) {
  return new Promise((done, fail) => {
    const child = spawn(command, commandArgs, { stdio: ["ignore", "pipe", "inherit"] });
    let text = "";
    child.stdout.on("data", (chunk) => (text += chunk));
    child.on("exit", (code) =>
      code === 0 ? done(text) : fail(new Error(`${command} exited with ${code}`)),
    );
  });
}

// --- Filming -----------------------------------------------------------------

const frames = [];
const cues = [];
let filmStart = 0;
let frameDir;

async function startFilming(page) {
  const cdp = await page.context().newCDPSession(page);
  cdp.on("Page.screencastFrame", async ({ data, metadata, sessionId }) => {
    const file = join(frameDir, `${String(frames.length).padStart(6, "0")}.jpg`);
    writeFileSync(file, Buffer.from(data, "base64"));
    frames.push({ file, time: metadata.timestamp });
    await cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, everyNthFrame: 1 });
  filmStart = Date.now() / 1000;
  return cdp;
}

let openCue = null;

function cue(text) {
  const now = Date.now() / 1000 - filmStart;
  if (openCue) openCue.end = now;
  openCue = text ? { start: now, end: null, text } : null;
  if (openCue) cues.push(openCue);
}

async function encode(cdp) {
  await cdp.send("Page.stopScreencast");
  await sleep(300);
  const end = Date.now() / 1000;
  if (openCue) openCue.end = end - filmStart;

  const list = ["ffconcat version 1.0"];
  frames.forEach((frame, index) => {
    const next = frames[index + 1]?.time ?? end;
    list.push(`file '${frame.file.replaceAll("\\", "/")}'`);
    list.push(`duration ${Math.max(next - frame.time, 0.001).toFixed(4)}`);
  });
  // The concat demuxer ignores the last duration unless the file repeats.
  list.push(`file '${frames.at(-1).file.replaceAll("\\", "/")}'`);
  const listFile = join(frameDir, "frames.ffconcat");
  writeFileSync(listFile, list.join("\n"));

  // The background tune (music.py: made from sine waves, so it is our own),
  // as long as the film and kept soft under the captions.
  const seconds = end - filmStart;
  const music = join(frameDir, "music.wav");
  await run(PYTHON, [join(HERE, "music.py"), music, seconds.toFixed(2)]);

  mkdirSync(outDir, { recursive: true });
  const video = join(outDir, "tinsel-demo.mp4");
  await run(FFMPEG, [
    "-y", "-loglevel", "error",
    "-f", "concat", "-safe", "0", "-i", listFile,
    "-i", music,
    "-vf", "fps=30,scale=1280:720:flags=lanczos,format=yuv420p",
    "-af", "volume=-6dB",
    "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-tune", "stillimage",
    "-c:a", "aac", "-b:a", "64k", "-ac", "1",
    "-shortest", "-movflags", "+faststart", video,
  ]);
  await run(FFMPEG, [
    "-y", "-loglevel", "error", "-ss", String(posterAt.toFixed(2)), "-i", video,
    "-frames:v", "1", "-q:v", "4", join(outDir, "tinsel-demo-poster.jpg"),
  ]);
  writeFileSync(join(outDir, "tinsel-demo.vtt"), vtt());
  console.log(`Wrote ${video} (${seconds.toFixed(1)} s, ${frames.length} frames)`);
}

function vtt() {
  const stamp = (seconds) => {
    const ms = Math.round(seconds * 1000);
    const pad = (value, size = 2) => String(value).padStart(size, "0");
    return `${pad(Math.floor(ms / 3600000))}:${pad(Math.floor(ms / 60000) % 60)}:${pad(
      Math.floor(ms / 1000) % 60,
    )}.${pad(ms % 1000, 3)}`;
  };
  return (
    "WEBVTT\n\n" +
    cues.map((item) => `${stamp(item.start)} --> ${stamp(item.end)}\n${item.text}\n`).join("\n")
  );
}

let posterAt = 1;

// --- In the phone ------------------------------------------------------------

// Runs in the app's frame: hide the developer sign-in strip (learners never
// see it) and show a soft circle wherever the "finger" taps.
function inApp() {
  if (location.port !== "5173") return;
  const style = document.createElement("style");
  style.textContent = `
    .dev-banner { display: none !important; }
    html { scroll-behavior: smooth; }
    .demo-tap { position: fixed; z-index: 99999; width: 44px; height: 44px;
      margin: -22px 0 0 -22px; border-radius: 50%; pointer-events: none;
      background: rgba(30, 79, 214, 0.28); border: 2px solid rgba(30, 79, 214, 0.55);
      animation: demo-tap 0.6s ease-out forwards; }
    @keyframes demo-tap { from { transform: scale(0.4); opacity: 1; }
      to { transform: scale(1.3); opacity: 0; } }`;
  const attach = () => {
    if (!style.isConnected && document.documentElement) {
      document.documentElement.appendChild(style);
    }
  };
  attach();
  document.addEventListener("readystatechange", attach);
  addEventListener(
    "pointerdown",
    (event) => {
      const dot = document.createElement("div");
      dot.className = "demo-tap";
      dot.style.left = `${event.clientX}px`;
      dot.style.top = `${event.clientY}px`;
      document.body.appendChild(dot);
      setTimeout(() => dot.remove(), 700);
    },
    true,
  );
}

async function main() {
  await assertFree(`${API}/health`, "Tinsel API");
  await assertFree(WEB, "web dev server");

  const work = mkdtempSync(join(tmpdir(), "tinsel-demo-"));
  frameDir = join(work, "frames");
  mkdirSync(frameDir);

  console.log("Seeding the Mathematics curriculum into a throwaway database...");
  await run(
    PYTHON,
    ["-m", "tinsel_edu.seed", "--institution", INSTITUTION, "--curriculum",
      join(ROOT, "curricula/nerdc/sss3-mathematics")],
    { cwd: work, stdio: ["ignore", "ignore", "inherit"] },
  );
  dbFile = join(work, "data/institutions", `${INSTITUTION}.db`);
  db = new DatabaseSync(dbFile, { readOnly: true });

  console.log("Starting the API and the web app...");
  start(
    PYTHON,
    ["-m", "uvicorn", "tinsel_api.main:app", "--app-dir", join(ROOT, "apps/api"), "--port", "8000"],
    { cwd: work, env: { ...process.env, TINSEL_AUTH_MODE: "development" } },
  );
  start(
    process.platform === "win32" ? "npx.cmd" : "npx",
    ["vite", "--port", "5173", "--strictPort"],
    {
      cwd: join(ROOT, "apps/web"),
      env: { ...process.env, VITE_AUTH_MODE: "development" },
      shell: process.platform === "win32",
    },
  );
  await waitFor(`${API}/health`, "The API");
  await waitFor(WEB, "The web app");

  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({
      viewport: { width: 1560, height: 878 },
      // Keep this at 1: at 1.25 Chromium draws the app frame too small and taps
      // miss. The film is 1280 wide, so nothing is lost.
      deviceScaleFactor: 1,
      colorScheme: "light",
    });
    await context.addInitScript(inApp);
    const page = await context.newPage();
    await page.goto(pathToFileURL(join(HERE, "stage.html")).href);
    await page.evaluate(() => document.fonts.ready);
    await film(page);
  } finally {
    await browser.close();
    stopAll();
    db?.close();
    if (!keepFrames) rmSync(work, { recursive: true, force: true });
    else console.log(`Frames kept in ${frameDir}`);
  }
}

async function film(page) {
  const app = page.frameLocator("#app");
  const frame = () => page.frames().find((item) => item.url().startsWith(WEB));
  const stage = (method, ...rest) =>
    page.evaluate(([name, values]) => window.stage[name](...values), [method, rest]);

  async function caption(step, title, sub) {
    cue(sub ? `${title} ${sub}` : title);
    await stage("caption", step, title, sub);
  }

  async function card(title, sub, options) {
    cue(sub ? `${title} ${sub}` : title);
    await stage("card", title, sub, options ?? {});
  }

  async function show(locator, block = "center") {
    await locator.first().evaluate((element, where) => {
      element.scrollIntoView({ behavior: "smooth", block: where });
    }, block);
    await sleep(700);
  }

  async function tap(locator, pause = 900) {
    const target = locator.first();
    await target.scrollIntoViewIfNeeded();
    await sleep(250);
    await target.click();
    await sleep(pause);
  }

  async function ripple(locator) {
    await locator.first().evaluate((element) => {
      const box = element.getBoundingClientRect();
      element.dispatchEvent(
        new PointerEvent("pointerdown", {
          bubbles: true,
          clientX: box.left + box.width / 2,
          clientY: box.top + box.height / 2,
        }),
      );
    });
  }

  async function scrollTop() {
    await frame().evaluate(() => scrollTo({ top: 0, behavior: "smooth" }));
    await sleep(600);
  }

  await page.evaluate(() => window.stage.steps(6));
  await page.locator("#app").evaluate((iframe, url) => (iframe.src = url), `${WEB}/`);
  await app.getByRole("heading", { level: 1 }).waitFor();
  await sleep(1500);

  const cdp = await startFilming(page);

  // 1. Landing page.
  await caption(0, "Know exactly what to learn next.", "Tinsel Edu, a personal tutor for JSS1 to SS3.");
  await sleep(2600);
  await tap(app.locator(".lp-hero").getByRole("link", { name: "Get started" }), 300);

  // Sign-up happens on Clerk's page; locally the app uses developer sign-in,
  // so it is covered by a card and done behind it.
  await card("Create your account", "With your email or Google account.", { logo: true });
  await app.getByLabel("Your name").fill(STUDENT);
  await app.getByRole("button", { name: "Sign in" }).click();
  await app.getByText("Which class are you in?").waitFor();
  await sleep(1400);
  await caption(1, "Tell Tinsel your class.", "Recommendations start at your level.");
  await stage("hideCard");
  await sleep(1000);

  // 2. Pick a class; see the first recommendation and why.
  await show(app.getByText("Which class are you in?"), "start");
  // A native drop-down list doesn't show in the recording: tap, then choose.
  const classList = app.locator(".class-picker select");
  await ripple(classList);
  await sleep(500);
  await classList.selectOption({ label: "JSS1" });
  await sleep(1800);
  await caption(2, "It tells you what to learn next, and why.", "No placement exam. Just start.");
  await show(app.getByText("Recommended next"));
  await sleep(2800);

  // 3. Lesson, Simplified and Regular wording, worked examples.
  const firstConcept = await app.locator("a", { hasText: /^Start / }).first().innerText();
  console.log(`First recommendation: ${firstConcept}`);
  await tap(app.locator("a", { hasText: /^Start / }));
  await caption(3, "Short lessons, then worked examples.", "Learn first, or test yourself first.");
  await sleep(1200);
  await tap(app.getByRole("button", { name: "Start with the lesson" }), 1500);
  await sleep(1500);
  const toggle = app.getByRole("radio", { name: "Regular" });
  await caption(3, "Simple words, or regular wording.", "Switch any time. Your choice is remembered.");
  await show(toggle);
  await tap(toggle, 1800);
  await tap(app.getByRole("radio", { name: "Simplified" }), 1200);
  for (let part = 0; part < 4; part += 1) {
    const next = app.getByRole("button", { name: /^(Next part|Done, next)$/ });
    const label = await next.first().innerText();
    await tap(next, 900);
    if (label.startsWith("Done")) break;
  }
  await scrollTop();
  await caption(3, "Worked examples, easiest first.", "Every step is written out.");
  await sleep(2200);
  await show(app.getByRole("button", { name: "Done, next" }), "end");
  await sleep(800);

  // Time passes: give the student a few days of history through the API.
  await card("A few days later", "Amaka has practised a few more topics.");
  const me = await api("/api/v1/me");
  learnerId = encodeURIComponent(me.account.account_id);
  await practise("jss1_large_numbers", 6, 0);
  await practise("jss1_factors_multiples", 6, 0);
  await practise("jss1_fraction_types", 5, 1);
  await practise("jss1_prime_factorisation", 3, 1);
  await practise("jss1_hcf", 0, 4);
  await page.locator("#app").evaluate((iframe, url) => (iframe.src = url), `${WEB}/`);
  await app.getByText("Recommended next").waitFor();
  await sleep(1200);

  // 4. Bands, gaps first, and the next recommendation.
  await caption(4, "See where you stand.", "Every concept shows a band. No scores, no streaks.");
  await stage("hideCard");
  await sleep(1000);
  await show(app.getByRole("heading", { name: "Your concepts" }), "start");
  posterAt = Date.now() / 1000 - filmStart;
  await sleep(3000);
  await caption(4, "Gaps come first.", "HCF needs work, so Tinsel goes back to its building block: prime factors.");
  console.log("Recommendation:", await app.locator(".card", { hasText: "Recommended next" }).first().innerText());
  await scrollTop();
  await show(app.getByText("Recommended next"));
  await sleep(3200);

  // 5. Evaluation with difficulty labels and step-by-step working.
  await tap(app.locator("a", { hasText: /^Start / }));
  await caption(5, "Or test yourself first.", "A short evaluation that starts easy and builds up.");
  await tap(app.getByText("Evaluation first"), 700);
  await tap(app.getByRole("button", { name: "Start the evaluation" }), 1400);

  let answered = 0;
  while (await app.getByText(/Evaluation · question/).count()) {
    const prompt = await app.locator("form.question h2").innerText();
    const conceptId = decodeURIComponent(new URL(frame().url()).pathname.split("/").pop());
    const { answer: right, typed } = await currentAnswer(conceptId, "evaluation_first", prompt);
    const wrongOne = answered === 1;
    const slow = answered < 3;
    if (answered === 0) {
      await caption(5, "Every question shows its difficulty.", "Easy, medium or hard.");
    }
    if (answered === 2) {
      await caption(5, "Questions get harder as you go.", "");
    }
    const choices = app.locator("form.question label.choice");
    if (!typed) {
      await choices.first().waitFor();
      const options = await choices.allInnerTexts();
      const pick = wrongOne ? options.find((text) => text.trim() !== right) : right;
      const exact = new RegExp(`^\\s*${pick.trim().replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\s*$`);
      await tap(choices.filter({ hasText: exact }), slow ? 700 : 150);
    } else {
      const box = app.locator("form.question input");
      await box.click();
      await box.pressSequentially(wrongOne ? "7" : right, { delay: slow ? 90 : 20 });
      await sleep(slow ? 500 : 150);
    }
    await tap(app.getByRole("button", { name: "Check answer" }), slow ? 1400 : 350);
    if (wrongOne) {
      await caption(5, "Got it wrong? See how to work it out.", "Step by step, in simple words.");
      await show(app.locator("details.working"), "start");
      await sleep(3800);
    }
    await tap(app.getByRole("button", { name: "Next" }), slow ? 1000 : 250);
    answered += 1;
  }

  // 6. Results as bands, and what comes next.
  await caption(6, "Your result, as a band.", "Then Tinsel tells you what to do next.");
  await sleep(2600);
  await show(app.getByRole("button").last(), "end");
  await sleep(2800);

  await card("For the acquisition of infinite knowledge", "Tinsel Edu. For JSS1 to SS3.", {
    logo: true,
  });
  await sleep(3500);
  await encode(cdp);
}

main().catch((error) => {
  stopAll();
  console.error(error);
  process.exit(1);
});
