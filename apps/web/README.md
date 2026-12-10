# Tinsel Edu web app (students)

React + TypeScript (Vite). It talks only to the Tinsel API and holds no
learning logic of its own: recommendations, learning paths, grading and mastery
all come from the API.

## What's here

| Screen | Route | Uses |
|---|---|---|
| Landing page | `/` (signed out) | public front page: what Tinsel does, who it's for, curriculum, schools, FAQ; links to sign-up and sign-in. Static: it calls no API |
| Sign in / Sign up | `/sign-in`, `/sign-up` (signed out) | separate Clerk pages linking to each other, or a name field in development mode |
| Dashboard | `/` (signed in) | recommendation with its reason, started concepts as mastery bands (gaps first), join-a-school prompt |
| Choose what to study | `/learn` | subjects, topics, concepts, "needs X first" warnings |
| Concept | `/concepts/:id` | prerequisite warning, path choice, then lesson › worked examples › questions |
| My school | `/school` | invite code, ask to join, membership status |

Decisions applied (E, 2026-12-09): mastery shows as bands, not numbers; Google
sign-in is allowed (switched on in the Clerk dashboard); a learner waiting for
school approval keeps learning independently; no streaks.

Light and dark (E, 2026-12-10): every page follows the device's light/dark
setting. The sun/moon button switches it and saves the choice on that device;
switching back to the device's own setting forgets the choice. Colours live in
role tokens at the top of `src/styles.css` (`--card`, `--link`, `--on-accent`,
`--navy-fill`, ...), and the dark values are in the `[data-theme="dark"]` block
below them. Use a role token, not a raw brand colour, so new screens work in
both. `index.html` sets the theme before the page draws.

## Run it locally

`npm run dev` shows the real sign-in, the same as learners see: sign up with
first and last name, email and password (with a show-password button), or
Google; sign in the same way; "Forgot password?" emails a code. It uses Tinsel's
Clerk development instance, whose public key is in `.env.development`, so there
is no file to edit.

From the repository root, start the API (first window):

```powershell
.\.venv\Scripts\Activate.ps1
$env:TINSEL_AUTH_MODE = "clerk"
$env:TINSEL_CLERK_ISSUER = "https://actual-bee-7744.clerk.accounts.dev"
$env:TINSEL_CLERK_AUTHORIZED_PARTIES = "http://localhost:5173"
python -m uvicorn tinsel_api.main:app --app-dir apps/api --reload
```

Then the web app (second window):

```powershell
cd apps/web
npm install
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to the API on port 8000.

If you see an orange "Developer sign-in" strip at the top, an old
`apps/web/.env.local` still asks for developer mode: delete that file and
restart `npm run dev`.

### Quick developer sign-in (optional)

For fast local testing without Clerk, put `VITE_AUTH_MODE=development` in
`apps/web/.env.local` and start the API with `$env:TINSEL_AUTH_MODE = "development"`.
Every page then shows an orange "Developer sign-in" strip and a name box.
Never use this on a server anyone else can reach.

## Sign-in with Clerk

The app uses Clerk unless `VITE_AUTH_MODE=development` is set on purpose. If the
publishable key is missing or malformed it shows "Sign-in isn't set up" instead
of quietly switching to developer sign-in.

A hosted build (`npm run build`) does not read `.env.development`: set
`VITE_CLERK_PUBLISHABLE_KEY` in the host's build settings. To use another Clerk
application, create one (free tier) with Email and Google on and first and last
name required, put its key in `.env.development.local`, and start the API with
its instance URL as `TINSEL_CLERK_ISSUER`.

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
