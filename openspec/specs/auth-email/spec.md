# auth-email Specification

## Purpose

Every app's Supabase auth emails are branded with its name, color and logo, sent through Resend from no-reply@arami.so, carry a 6-digit code instead of a link, and match the user's language (INF-2422).

## Requirements

### Requirement: Email-only auth config sync
`scripts/auth_email.py sync` SHALL PATCH only these fields of the project's Supabase auth config:
- the SMTP fields;
- `mailer_subjects_<type>` and `mailer_templates_<type>_content`, for the six types `confirmation`, `invite`, `magic_link`, `recovery`, `email_change` and `reauthentication`;
- `site_url`.

After the PATCH, it SHALL read the config back and fail if any field it sent differs.

#### Scenario: Read-back mismatch
- **WHEN** the config read back has a different sender name than the one sent
- **THEN** the sync fails and names the field

#### Scenario: Develop sync
- **WHEN** the sync runs for `develop` with a valid `email.json`
- **THEN** the project sends through `smtp.resend.com:465` from `no-reply@arami.so` as `<sender_name> (Dev)`, and every other auth setting is unchanged

#### Scenario: Missing Resend key
- **WHEN** `RESEND_SMTP_KEY` is empty
- **THEN** the sync fails before any write

#### Scenario: Dry run
- **WHEN** the sync runs with `--dry-run`
- **THEN** it prints the field names it would send and makes no request that writes

### Requirement: Secrets stay out of argv and output
The sync SHALL read `SUPABASE_ACCESS_TOKEN` and `RESEND_SMTP_KEY` only from the environment, never from argv, and SHALL never print a secret value, in `render`, a dry run or a sync.

#### Scenario: Render
- **WHEN** `render` runs with `RESEND_SMTP_KEY` set
- **THEN** the printed patch has no `smtp_pass`

### Requirement: Branded code emails
Each of the six email types SHALL be rendered from `templates/email/layout.html` and the app's `supabase/email.json`. It SHALL carry `{{ .Token }}`, SHALL NOT contain `{{ .ConfirmationURL }}`, and SHALL show the app's logo, or else its name in the app's color.

#### Scenario: App without a logo
- **WHEN** `email.json` has no `logo_url`
- **THEN** the header is the app name in `color`, with no image

### Requirement: Language per user
Each body (and each subject, where Supabase renders subjects as templates) SHALL pick its language in this order:
- Korean when the request's redirect (`.RedirectTo`) equals `site_url` followed by `?locale=ko`, English when it equals `site_url` followed by `?locale=en`;
- otherwise Korean when the user's `user_metadata.locale` is `ko`;
- otherwise English, including when there is no metadata.

#### Scenario: Existing user without a locale
- **WHEN** a user with no `locale` signs in and the request names no language
- **THEN** the email is in English

#### Scenario: Korean phone, account without a locale
- **WHEN** an existing account with no saved `locale` requests a code with `emailRedirectTo` `<site_url>?locale=ko`
- **THEN** the email is in Korean

#### Scenario: Request language beats the saved one
- **WHEN** a user whose saved `locale` is `ko` requests a code with `<site_url>?locale=en`
- **THEN** the email is in English
