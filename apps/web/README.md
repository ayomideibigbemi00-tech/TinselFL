# Tinsel Edu web app (students)

React + TypeScript (Vite). It talks only to the Tinsel API and holds no
learning logic of its own: recommendations, learning paths, grading and mastery
all come from the API.

## What's here

| Screen | Route | Uses |
|---|---|---|
| Sign in / sign up | (signed out) | Clerk, or a name field in development mode |
| Dashboard | `/` | recommendation with its reason, started concepts as mastery bands (gaps first), join-a-school prompt |
| Choose what to study | `/learn` | subjects, topics, concepts, "needs X first" warnings |
| Concept | `/concepts/:id` | prerequisite warning, path choice, then lesson › worked examples › questions |
| My school | `/school` | invite code, ask to join, membership status |

Decisions applied (E, 2026-12-09): mastery shows as bands, not numbers; Google
sign-in is allowed (switched on in the Clerk dashboard); a learner waiting for
school approval keeps learning independently; no streaks.

## Run it locally

From the repository root, start the API in development sign-in mode and load
the demo curriculum:

```powershell
$env:TINSEL_AUTH_MODE = "development"
python -m tinsel_edu.seed --institution tinsel_independent --curriculum curricula/nerdc/sss3-mathematics
python -m uvicorn tinsel_api.main:app --app-dir apps/api --reload
```

Then, in another terminal:

```powershell
cd apps/web
copy .env.example .env.local   # VITE_AUTH_MODE=development
npm install
npm run dev
```

Open http://localhost:5173 and sign in with any name. The dev server proxies
`/api` to the API on port 8000.

## See the real sign-in locally

Development mode (above) shows a developer-only name box. To see what learners
see (sign up with first and last name, email and password, or Google; sign in
the same way; "Forgot password?" sends a code by email), run both apps in Clerk
mode. In PowerShell, from the repository root:

```powershell
$env:TINSEL_AUTH_MODE = "clerk"
$env:TINSEL_CLERK_ISSUER = "https://actual-bee-7744.clerk.accounts.dev"
$env:TINSEL_CLERK_AUTHORIZED_PARTIES = "http://localhost:5173"
python -m uvicorn tinsel_api.main:app --app-dir apps/api --reload
```

and in `apps/web/.env.local` remove `VITE_AUTH_MODE=development` and set:

```
VITE_CLERK_PUBLISHABLE_KEY=pk_test_YWN0dWFsLWJlZS03NzQ0LmNsZXJrLmFjY291bnRzLmRldiQ
```

Restart `npm run dev`. The key belongs to Tinsel's Clerk development instance and
is public by design.

## Sign-in with Clerk

1. Create a Clerk application (free tier) and enable Email and Google.
   Under **User & authentication › User model**, turn on **First and last
   name** and make it required, so sign-up asks for names. If a learner has
   no name, the dashboard asks for one once and Tinsel stores it.
2. Put its publishable key in `.env.local` as `VITE_CLERK_PUBLISHABLE_KEY` and
   remove `VITE_AUTH_MODE=development`.
3. Start the API with `TINSEL_AUTH_MODE=clerk` and `TINSEL_CLERK_ISSUER` set to
   the instance URL (see the main README).

Only the publishable key goes in the web app. Never put Clerk's secret key here.

## Checks

```powershell
npm run typecheck
npm test
npm run build
```

CI runs all three.

## Not built yet

Mastery and progress page, teacher and school admin screens, school
onboarding screens, hosting.
