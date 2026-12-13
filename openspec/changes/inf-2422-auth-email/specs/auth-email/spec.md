## ADDED Requirements

### Requirement: Email-only auth config sync
`scripts/auth_email.py sync` SHALL PATCH only these fields of the project's Supabase auth config:
- the SMTP fields;
- `mailer_subjects_<type>` and `mailer_templates_<type>_content`, for the six types `confirmation`, `invite`, `magic_link`, `recovery`, `email_change` and `reauthentication`;
- `site_url`.

It SHALL read secrets only from the environment (`SUPABASE_ACCESS_TOKEN`, `RESEND_SMTP_KEY`), never from argv, and SHALL never print a secret value. After the PATCH, it SHALL read the config back and fail if any field it sent differs.

#### Scenario: Develop sync
- **WHEN** the sync runs for `develop` with a valid `email.json`
- **THEN** the project sends through `smtp.resend.com:465` from `no-reply@arami.so` as `<sender_name> (Dev)`, and every other auth setting is unchanged

#### Scenario: Missing Resend key
- **WHEN** `RESEND_SMTP_KEY` is empty
- **THEN** the sync fails before any write

#### Scenario: Dry run
- **WHEN** the sync runs with `--dry-run`
- **THEN** it prints the field names it would send and makes no request that writes

### Requirement: Branded code emails
Each of the six email types SHALL be rendered from `templates/auth-email/layout.html` and the app's `supabase/email.json`. It SHALL carry `{{ .Token }}`, SHALL NOT contain `{{ .ConfirmationURL }}`, and SHALL show the app's logo, or else its name in the app's color.

#### Scenario: App without a logo
- **WHEN** `email.json` has no `logo_url`
- **THEN** the header is the app name in `color`, with no image

### Requirement: Language per user
Each body (and each subject, where Supabase renders subjects as templates) SHALL render Korean when the user's `user_metadata.locale` is `ko`, and English otherwise, including when there is no metadata.

#### Scenario: Existing user without a locale
- **WHEN** a user with no `locale` signs in
- **THEN** the email is in English
