# Hosting a tester build (proposal)

Status: **proposal, not a decision.** Nothing here is deployed. It covers a small
round of testers (tens of learners), not a launch. The API still has no rate
limiting and all curriculum content is an unreviewed AI draft.

## Recommended set-up

| Part | Host | Why |
|---|---|---|
| API (`apps/api`) | Fly.io, one `shared-cpu-1x` machine with a 1 GB volume | SQLite needs a disk that survives restarts. Fly volumes do, and the machine never sleeps. The Free plan includes $5 of usage a month, which covers one small machine running all month |
| Web app (`apps/web`) | Cloudflare Pages | Free static hosting with no bandwidth bill. `public/_redirects` sends every route to `index.html` |
| Sign-in | Clerk **development** instance (the one we have) | Works on any web address with no domain of our own. Allows up to 100 users and shows a "development" notice. A production instance needs a domain we own |

### Options ruled out

- **Render free web service.** Its disk is wiped whenever the service sleeps
  (after 15 idle minutes) or redeploys, so every learner's answers would be lost.
  Persistent disks are paid only.
- **PythonAnywhere free.** The web app expires monthly unless renewed by hand,
  ASGI (FastAPI) support is still in beta, and outbound internet is limited,
  which may block fetching Clerk's signing keys.
- **Moving to a hosted database.** That would replace the one-SQLite-file-per-institution
  design and isn't needed for a tester round.

### Trade-offs to know

- Fly.io asks for a payment card at sign-up. Usage beyond the $5 allowance is
  billed rather than stopped. Expected usage is well under that.
- One machine with one volume means no redundancy. Back up with
  `fly ssh sftp get /app/data/institutions/tinsel_independent.db` (and
  `/app/data/directory.db`).
- The first boot of an empty volume loads all of Maths (JSS1 to SS3). Later
  deploys keep the data. To reload the curriculum, delete
  `tinsel_independent.db` on the volume and restart. That also deletes the
  learners' answers.

## Steps (when E has approved and created the accounts)

API on Fly.io (from the repository root, with `flyctl` installed):

```powershell
fly auth login
# Edit fly.toml: set `app` to a free name, e.g. tinsel-api-test.
fly launch --no-deploy --copy-config
fly volumes create tinsel_data --size 1 --region lhr
fly secrets set TINSEL_CLERK_ISSUER=https://actual-bee-7744.clerk.accounts.dev `
  TINSEL_CORS_ORIGINS=https://<pages-project>.pages.dev `
  TINSEL_CLERK_AUTHORIZED_PARTIES=https://<pages-project>.pages.dev
fly deploy
curl https://<app>.fly.dev/ready
```

Web app on Cloudflare Pages (connect the GitHub repository in the dashboard):

| Setting | Value |
|---|---|
| Root directory | `apps/web` |
| Build command | `npm ci && npm run build` |
| Output directory | `dist` |
| `NODE_VERSION` | `22` |
| `VITE_CLERK_PUBLISHABLE_KEY` | the development instance's `pk_test_...` key |
| `VITE_API_URL` | `https://<app>.fly.dev` |

Never set `VITE_AUTH_MODE=development` or `TINSEL_AUTH_MODE=development` on a hosted
build. `deploy/start.sh` refuses to start the API in development mode.
