# End-to-end tests

The real web app in a real browser (Chromium, phone and desktop sizes),
against a real API with throwaway, simulated data. They check the pilot's
main path:

1. A student signs in, joins the demo school with an invite code and picks
   JSS1.
2. They start the evaluation, answer a question and report it.
3. The JSS1 maths teacher sees the class and the student, confirms the
   student's class, finds the report (with the class, never the name) and
   closes it.
4. A new Tinsel Independent learner still gets Maths and a recommendation.

## Run them

From `apps/web`, with the API's Python packages installed
(`pip install -e ".[api]"` at the repository root):

```sh
npm run e2e
```

Playwright starts both servers itself:

- `tools/e2e/serve_api.py` on port 8765: seeds JSS1 Mathematics into Tinsel
  Independent and the demo school (with its simulated students) in a new
  temporary folder, adds "Head Teacher" (school admin) and "Mrs Bello" (JSS1
  teacher), and deletes the folder when it stops. Developer sign-in only.
- Vite on port 5180, in developer sign-in mode, sending `/api` to that API.

Set `TINSEL_PYTHON` if `python3` is not the Python with the API installed.
The first time on a new computer, run `npx playwright install chromium`.

Clerk's real sign-in pages are not tested here (they are Clerk's, and need
the internet); everything after sign-in is.

CI runs these on every pull request (`.github/workflows/ci.yml`, job `e2e`).
A failed run keeps Playwright's report, with screenshots, for 7 days.
