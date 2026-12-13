## Why

Every Supabase auth email should look like it comes from the app the user signed up for (INF-2422). Today:

- arami (develop and master), aramiclaw develop, giveandtake develop and starlog develop send through Supabase's default sender, which is rate limited to about 2 emails an hour.
- arami and aramiclaw send the default "Your sign-in link" email from "Supabase Auth".
- starlog master's template has drifted back to the default, because `supabase/config.toml` templates are never pushed to hosted projects.
- arami dev and master, and aramiclaw master, have `site_url` set to `http://localhost:3000`.

## What Changes

- New script `scripts/auth_email.py`:
  - It renders the six Supabase auth emails from a shared layout in `templates/auth-email/` and the app's `supabase/email.json`.
  - It PATCHes only the email fields and `site_url` of the project's auth config through the Supabase Management API.
- `cd.yml`'s `backend` job runs that sync after `functions deploy` when the app has `supabase/email.json`.
- New callable workflow `auth-email.yml` runs the same sync on its own from an app's "Auth email" button.
- Every email:
  - Is sent through Resend SMTP from `no-reply@arami.so`, under the app's name (with " (Dev)" on develop).
  - Carries a 6-digit code and no link.
  - Is in Korean or English, from the user's `locale` metadata, with English as the default.
- New secret `RESEND_SMTP_KEY`, one Resend key per project, in each repo's `develop` and `master` GitHub Environments.
- App repos (separate PRs):
  - starlog and giveandtake drop the email sign-in link (`emailRedirectTo` and the email branch of `/auth-callback`).
  - starlog, giveandtake and aramiclaw save the device locale to the user.

## Capabilities

### New Capabilities

- `auth-email`: the shared auth email layout, the per-app `email.json` contract, and the sync from repo to the Supabase project.

### Modified Capabilities

- `cd`: the `backend` job syncs auth email settings when the app has `supabase/email.json`.

## Impact

- `.github`:
  - New: `scripts/auth_email.py` and `scripts/test_auth_email.py`, `templates/auth-email/`, `.github/workflows/auth-email.yml`, and `fixtures/callers/auth-email.yml`.
  - Changed: `.github/workflows/cd.yml`, `secrets.manifest.toml` and `CLAUDE.md`.
- App repos:
  - `supabase/email.json` in arami, aramiclaw, giveandtake and starlog.
  - The sign-in changes in starlog, giveandtake and aramiclaw.
  - The old `supabase/templates/*.html` and the `[auth.email.template.*]` blocks in `config.toml` are removed, so there is one source.
- Resend: 8 new API keys, one per project, each with sending access only.
- The production auth config changes when Jace presses Production with `backend` ticked, or the "Auth email" button on master.
