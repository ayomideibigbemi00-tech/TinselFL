# Student demo video

The landing page's "See it in action" video (`apps/web/public/media/`) is
recorded from the real app by a script, so it can be made again in about two
minutes whenever the screens change. Students only: no teacher, school or
admin screens (E, 2026-12-13).

## What it shows (about a minute and a half)

1. The landing page, then "Create your account" (a title card: see below).
2. Choosing a class (JSS1) and the first recommendation with its "Why this?".
3. A lesson, switching between Simplified and Regular wording, then a worked
   example.
4. "A few days later": the dashboard with mastery bands. HCF needs work, so the
   recommendation is its building block, Prime numbers and prime factors.
5. An evaluation of that concept: difficulty labels, one wrong answer with
   "How to work it out", questions getting harder.
6. The results screen, then an end card with the slogan.

The student, Amaka Obi, is example data. Her history in step 4 is written
through the real API by the script (`practise(...)` in `record.mjs`), so the
bands and the recommendation are what Tinsel actually computes for those
answers. They are sent as practice, so her evaluation of prime factors still
starts at question 1 of 10.

## How it works

- `stage.html` is the set: captions on the left, the app at real phone size
  (390 x 844) in a phone frame on the right.
- `record.mjs` seeds the Mathematics curriculum into a throwaway folder,
  starts the API and the web app in developer sign-in mode, drives the app
  with Playwright and films the page with Chrome's screencast. ffmpeg turns
  the frames into a 1280 x 720 H.264 MP4, a poster image and a WebVTT file of
  the captions with their times.
- `music.py` writes the background tune: a slow, calm loop in C major made
  from sine waves in plain Python, so it is Tinsel's own and needs no licence.
  It is mixed in quietly (AAC, 64 kbit/s, mono).
- `answer_key.py` gives the answer to the question on screen, including fresh
  number questions from templates, so the "student" answers correctly except
  where the script means to get one wrong.
- Developer sign-in is never filmed: its strip is hidden, and the sign-in
  itself happens behind the "Create your account" card. Real learners sign up on
  Clerk's page with email or Google.

## Run it

Needs Node 22 (for `node:sqlite`), Python with the project installed
(`pip install -e ".[dev,api]"`), `npm install` done in `apps/web`, Playwright
with Chromium, and ffmpeg on the PATH. Stop your own API (port 8000) and web
dev server (port 5173) first; the script starts its own.

```powershell
npm install --no-save playwright    # once, in the repository root
npx playwright install chromium     # once
node tools/demo-video/record.mjs
```

Options: `--out <folder>` writes somewhere other than
`apps/web/public/media`; `--keep-frames` keeps the raw frames for checking.
Set `TINSEL_PYTHON` or `FFMPEG` if those aren't called `python` and `ffmpeg`.

After recording, watch it, then check `DEMO_STEPS` and `DEMO_SIZE` in
`apps/web/src/pages/LandingPage.tsx` still match the captions and file size.

## Hosting

The files are static assets of the web app, so Cloudflare serves them for
free with the rest of the site (Workers static assets allow files up to
25 MiB; this one is about 3.3 MB). The page sets `preload="none"`: nothing
downloads until a visitor presses play.

## Not done

- No voiceover. A free open-source voice (for example Piper) could be added
  later; the captions carry the story, with a soft tune underneath.
- The Clerk sign-up page is not filmed (the recorder can't reach Clerk), so
  sign-up is a title card.
