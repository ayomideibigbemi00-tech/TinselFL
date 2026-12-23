# Database backups

Status: **built (December 2026); live once the one-time set-up below is
done.** E chose a private GitHub repository as the store (2026-12-13).

## What is backed up

Every SQLite database the API uses:

- `data/directory.db`: accounts, schools, memberships, invite codes.
- `data/institutions/<id>.db`, one per school and for Tinsel Independent:
  curriculum, lessons, questions, every learner's answers and mastery, and the
  AI generation logs (the content jobs' training-data records live here).

Each database is a separate encrypted file inside the backup, with its own
key, so one school can be checked or restored without opening another.

## How it works

```
GitHub Actions (nightly 01:00 UTC = 02:00 Lagos, or "Run workflow")
   │  POST /api/v1/backups   (Authorization: Bearer TINSEL_BACKUP_TOKEN)
   ▼
API on PythonAnywhere
   │  SQLite backup API snapshot of each database (safe while in use)
   │  integrity check, gzip, AES-256-GCM with a fresh key per database,
   │  that key sealed with Tinsel's RSA public key
   ▼
encrypted zip ──► GitHub Actions checks the manifest, prints counts only
   ▼
private repository: one release per backup (tinsel-backup-<time>.zip)
   then prunes: keep 14 daily, 8 weekly, 12 monthly
```

- **Encrypted before it leaves the server.** The server holds only the public
  key. GitHub, the Actions log (public, because TinselFL is public) and the
  private repository only ever see ciphertext. The private key stays offline
  with Tinsel.
- **A separate token.** `TINSEL_BACKUP_TOKEN` is not the content worker's
  token, so the worker cannot fetch learner data.
- **Pull, not push.** PythonAnywhere's free plan has no scheduled tasks for
  new accounts, so the server cannot start a backup itself.
- **Cost.** Free: Actions minutes are free on a public repository, and
  GitHub sets no total-size or bandwidth limit on release files (each file
  under 2 GB). Today a backup is a few MB.
- **Failures.** A failed nightly run fails the workflow, and GitHub emails the
  person who last changed the workflow's schedule (whoever merged it). If one
  database cannot be read, the others are still backed up and stored, and
  the run still goes red so the damaged one gets looked at. GitHub pauses scheduled workflows in a public repository
  after 60 days with no commits; it emails a warning first, and the Actions tab
  has an "Enable workflow" button.

## File format

`src/tinsel_edu/backup.py` documents the `.tbak` layout. In short: a
readable header (which database, when, its SHA-256, the key's fingerprint;
no learner data), the AES key sealed with RSA-OAEP (SHA-256), then the
gzip'd database encrypted with AES-256-GCM, with the header authenticated so
it cannot be swapped or edited. Restoring checks the zip's manifest, the
authentication tag, the SHA-256 and SQLite's `integrity_check` before it
touches anything.

## One-time set-up

1. **Make the key pair, on your own computer** (not PythonAnywhere):

   ```
   pip install -e ".[api]"
   python -m tinsel_edu.backup keygen
   ```

   Choose a passphrase when asked. This writes
   `tinsel-backup-private.pem` (secret) and `tinsel-backup-public.pem`.
   **Keep the private key and its passphrase in two safe places** (for
   example a password manager and a USB stick). Without them no backup can
   ever be opened. Never upload the private key anywhere.

2. **Make the private repository**: GitHub > New repository, e.g.
   `tinsel-backups`, **Private**, tick "Add a README" (releases need one
   commit).

3. **Make a token for it**: GitHub > Settings > Developer settings >
   Fine-grained tokens > Generate. Repository access: only
   `tinsel-backups`. Permission: **Contents: Read and write**. Pick an
   expiry (a year is the maximum) and note the date: backups stop when it
   expires.

4. **Server (PythonAnywhere)**: `git pull`, then
   - paste the contents of `tinsel-backup-public.pem` into
     `~/TinselFL/deploy/backup-public-key.pem` (git-ignored);
   - make a long random token,
     `python -c "import secrets; print(secrets.token_urlsafe(40))"`, and add
     `TINSEL_BACKUP_TOKEN=<it>` to `deploy/pythonanywhere.env`;
   - Reload on the Web tab.

5. **TinselFL repository secrets** (Settings > Secrets and variables >
   Actions): `TINSEL_BACKUP_TOKEN` (same value as the server),
   `TINSEL_BACKUP_REPO` (e.g. `ayomideibigbemi00-tech/tinsel-backups`) and
   `TINSEL_BACKUP_REPO_TOKEN` (the step 3 token). `TINSEL_API_URL` is already
   there for the content worker.

6. **First backup and restore drill**: Actions > Database backup > Run
   workflow. When it is green, download the zip from the private
   repository's Releases and run, on your computer:

   ```
   python -m tinsel_edu.backup verify tinsel-backup-<time>.zip --key tinsel-backup-private.pem
   ```

   It should list every database as OK. Repeat this check now and then: a
   backup that has never been opened is not yet a backup.

## Restoring

1. Download the backup zip from the private repository's Releases.
2. Upload it and the private key to PythonAnywhere (Files tab), into a
   folder outside `TinselFL`, e.g. `~/restore/`.
3. In a Bash console:

   ```
   cd ~/TinselFL && workon <virtualenv>
   python -m tinsel_edu.backup verify ~/restore/tinsel-backup-<time>.zip --key ~/restore/tinsel-backup-private.pem
   python -m tinsel_edu.backup restore ~/restore/tinsel-backup-<time>.zip --key ~/restore/tinsel-backup-private.pem --only demo_school
   ```

   `--only` takes a school's ID, or `directory`, and can be repeated. `--all`
   restores everything. The files being replaced are moved to
   `data/restore-aside/<time>/`, never deleted.
4. Reload on the Web tab.
5. **Delete the private key from PythonAnywhere** (`rm ~/restore/*.pem`).

Restoring one school brings back its learners' answers and mastery from the
time of the backup; anything since is in the set-aside file. Restoring only
the directory can leave memberships pointing at a school's newer data, or the
other way round, so after a full loss restore both (`--all`).

## Deleted students and backups

When a student's data is deleted (`docs/student-records.md`), backups made
before that still hold it, encrypted. They cannot be edited: the server has no
key to open them. So:

- each old backup goes when the retention above removes it, after about 12
  months at most;
- every deletion is listed in the directory (`student_deletions`: opaque IDs
  and a time, no names), and `restore` deletes those students again from
  whatever it restores, including when only one school is restored;
- if the server's directory is lost or damaged, the list comes from the backup
  itself, so deletions made after that backup have to be repeated by hand. The
  restore logs a warning when it cannot read the current list.

Backups you have downloaded yourself are not pruned: delete old ones. If you
ever put a database file back by hand instead of with `restore`, run
`python -m tinsel_edu.student_deletion reapply` before reloading the API.

## Copies before upgrades

Separate from the encrypted backups: when a new version of Tinsel starts and
finds an older database that needs a change (a new column, or the one-off
memberships rebuild), it first copies that database to
`<its folder>/.upgrade-snapshots/<name>-<UTC time>.db`, using SQLite's backup
API. Databases that are new or already up to date are never copied, and only
the newest 2 copies per database are kept. Each copy is as big as its
database, so after an upgrade check disk use on PythonAnywhere's Files tab
(the free plan has 512 MB). If a copy cannot be made, the upgrade does not
run and the error is in the log. A warning naming the copy goes to
the API's log (on PythonAnywhere, the error log on the Web tab).

To undo a bad upgrade: stop the web app, move the current `<name>.db` (and any
`<name>.db-wal` and `<name>.db-shm`) aside, copy the snapshot back as
`<name>.db`, go back to the older code (`git checkout <older commit>`), and
Reload. These copies are plain, unencrypted files on the same disk: a safety
net for upgrades, not a replacement for backups. Deleting a student's data
deletes it from these copies too, and from `data/restore-aside/`. Code: `tinsel_edu.upgrade_snapshots`.

## Not covered yet

- A "Back up now" button on the Tinsel admin page (today: the workflow's
  "Run workflow" button on GitHub).
- Off-GitHub copies. If GitHub were unavailable, the latest backups are
  whatever has been downloaded. Downloading one a month to the USB stick that
  holds the key covers this.
- Clerk's own records (sign-in accounts) live at Clerk, not here.
