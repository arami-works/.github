## Context

The Supabase Management API exposes a project's auth config at `GET`/`PATCH https://api.supabase.com/v1/projects/{ref}/config/auth`. The email fields are:

- SMTP settings: `smtp_host`, `smtp_port`, `smtp_user`, `smtp_pass`, `smtp_admin_email`, `smtp_sender_name`.
- One subject and one template body per email type: `mailer_subjects_<type>` and `mailer_templates_<type>_content`. The types are `confirmation`, `invite`, `magic_link`, `recovery`, `email_change` and `reauthentication`.
- `site_url`.

The `cd.yml` `backend` job already links the project with `SUPABASE_ACCESS_TOKEN` and `SUPABASE_PROJECT_REF` from the environment. Resend's SMTP is `smtp.resend.com:465`, with user `resend` and an API key as the password. `arami.so` is already verified in Resend.

Supabase renders templates as Go templates. `{{ .Token }}` is the 6-digit code, and `{{ .Data }}` is the user's `user_metadata`.

Audit of the 8 projects (2026-12-13), with read-only GETs:

| Project | SMTP | Template | site_url |
|---|---|---|---|
| arami dev and master | default | default | localhost |
| aramiclaw dev | default | default | localhost |
| aramiclaw master | Resend | default | localhost |
| giveandtake dev | default | default | develop.app.giveandtake.arami.so |
| giveandtake master | Resend | custom | app.giveandtake.arami.so |
| starlog dev | default | custom | develop.app.starlog.arami.so |
| starlog master | Resend | default (drifted) | app.starlog.arami.so |

## Decisions (Jace, 2026-12-13/14)

- **D1. Sync in the shared pipeline, email fields only.**
  - Proposed by ai, chosen by human. Impact high.
  - Options: (A) push the whole `config.toml` auth section; (B) sync only the email fields from `.github`.
  - B: it can't change unrelated auth settings, and every app gets it from one place.
  - It runs on every backend deploy, plus a dispatch button.
- **D2. Resend only delivers. Templates live in the repos.**
  - Proposed by ai, chosen by human. Impact med.
  - Options: (X) Supabase renders the email and Resend sends it over SMTP; (Y) a Send Email Hook function per app, with the templates kept in Resend.
  - X: sign-in never depends on our own function staying up.
  - Content: a shared layout in `.github`, plus a per-app `supabase/email.json`.
- **D3. One sender address, per-app display name.**
  - Proposed by human, chosen by human. Impact low.
  - Every project sends from `no-reply@arami.so`, so no new DNS is needed.
  - The display names are "Starlog", "주고받고", "AramiClaw" and "Arami", with " (Dev)" on develop.
  - Replies are not read.
- **D4. Brand all six email types.**
  - Proposed by ai, chosen by human. Impact low.
  - Options: (A) all six; (B) only sign-in and confirm.
  - A: a flow turned on later can never fall back to the default "Supabase Auth" email.
- **D5. Match the user's language.**
  - Proposed by ai, chosen by human. Impact med.
  - Options: (A) one language per app; (B) both languages in every email; (C) per user.
  - C:
    - Apps pass `locale` (`ko` or `en`) in `signInWithOtp` `options.data`, which applies to new users.
    - They also call `updateUser({ data: { locale } })` after sign-in, which covers existing users.
    - Templates branch on it.
- **D6. Fallback language is English for every app.**
  - Proposed by human, chosen by human. Impact low.
  - Supersedes the AI's per-app suggestion.
  - It applies when there's no saved locale, or the locale isn't `ko` or `en`.
- **D7. One Resend key per project.**
  - Proposed by ai, chosen by human. Impact low.
  - 8 keys, each with sending access only. The secret is `RESEND_SMTP_KEY` in each repo's `develop` and `master` Environments, and `secrets.manifest.toml` lists the 1Password references.
- **D8. Roll out develop first.**
  - Proposed by ai, chosen by human. Impact med.
  - All 4 apps go to develop first. Jace checks a real email from each, then all 4 go to master.
  - Jace runs the master writes.
- **D9. Codes, no links.**
  - Proposed by ai, chosen by human. Impact med.
  - All six emails carry `{{ .Token }}` and no `{{ .ConfirmationURL }}`. The sync also sets `site_url`, so nothing points at localhost.
  - starlog and giveandtake drop the link from email sign-in. No app uses reset password, change email, invite or signup confirmation today.

## Design

**`supabase/email.json` (per app).** Example:

```json
{
  "name": { "en": "Starlog", "ko": "스타로그" },
  "sender_name": "Starlog",
  "color": "#ee6560",
  "logo_url": "https://app.starlog.arami.so/icon.png",
  "site_url": {
    "develop": "https://develop.app.starlog.arami.so",
    "master": "https://app.starlog.arami.so"
  },
  "text": { "en": { "magic_link": { "subject": "...", "lead": "..." } }, "ko": {} }
}
```

- `text` is optional. Missing entries take the layout's default copy, with the app name filled in.
- `logo_url` is optional. Without it, the header is the name in `color`.
- An app with no web URL sets `site_url` to its scheme, for example `arami://`.

**`templates/auth-email/`.**
- `layout.html` is a single-column, inline-CSS layout with a header (logo or wordmark), a lead line, the code in a large box, a footer line, and the app name.
- `copy.json` holds the default subject and lead per type and language.

**Language branch.** The body is rendered for both languages and wrapped in a Go template branch:

```
{{ if and .Data (eq (index .Data "locale") "ko") }}…ko…{{ else }}…en…{{ end }}
```

Subjects use the same branch. If Supabase doesn't render subjects as templates, the subject stays English (see Risks).

**`scripts/auth_email.py`.**
- `render --email-json <path> --environment <env>` prints the JSON patch. It never prints `smtp_pass`.
- `sync --email-json <path> --environment <env> [--dry-run]`:
  - Builds the patch.
  - Adds `smtp_host` `smtp.resend.com`, `smtp_port` `465`, `smtp_user` `resend`, `smtp_pass` from `RESEND_SMTP_KEY` (env only), and `smtp_admin_email` `no-reply@arami.so`.
  - Adds `smtp_sender_name`: `sender_name`, plus " (Dev)" on develop.
  - Sends it with `SUPABASE_ACCESS_TOKEN` to `SUPABASE_PROJECT_REF`.
  - Then GETs the config again and fails if any field it sent differs.
  - It reports the changed field names, never their values.
- A missing `RESEND_SMTP_KEY` fails, with no partial write.

**Pipeline.**
- `cd.yml` `backend`: after `functions deploy`, when `<working_directory>/supabase/email.json` exists, it runs `auth_email.py sync`. A dry run prints the field names only.
- `auth-email.yml` takes `environment`, `working_directory`, `scripts_ref`, `dry_run` and `runner`, and runs only that step in the GitHub Environment. The caller template is `fixtures/callers/auth-email.yml`.

## Risks

- **Subjects may not support Go templates.**
  - Check on one develop project in stage 1.
  - If they don't, the subject is English.
- **`eq` on a missing key.**
  - Go's `eq` with a nil value can error in some versions.
  - The `and .Data` guard covers users with no metadata at all. A user with metadata but no `locale` is checked in stage 1 too.
  - If it errors, wrap the lookup in `printf "%v"`.
- **The sync overwrites templates edited in the Supabase dashboard.**
  - This is intended: the repo is the source.
- **A wrong Resend key breaks every sign-in email for that project.**
  - The sync can't test delivery, so the stage 2 check is a real email from each develop app before master.
