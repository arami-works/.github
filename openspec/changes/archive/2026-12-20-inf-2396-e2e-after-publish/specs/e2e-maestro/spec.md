## MODIFIED Requirements

### Requirement: Per-platform test accounts
When the `E2E_TEST_ACCOUNTS` secret is set, every job (android, ios and web) SHALL export the platform's entry as masked `E2E_EMAIL`/`E2E_PASSWORD` (the native jobs also as `MAESTRO_E2E_EMAIL`/`MAESTRO_E2E_PASSWORD`), and fail when the platform has no entry.

#### Scenario: Missing platform entry
- **WHEN** the secret has no `ios` key and the `ios` job runs
- **THEN** the job fails with `E2E_TEST_ACCOUNTS has no ios entry`

#### Scenario: Web account
- **WHEN** the secret has a `web` key and the `web` job runs
- **THEN** the Playwright tests read that account as `E2E_EMAIL` and `E2E_PASSWORD`

## ADDED Requirements

### Requirement: Web runs Playwright
The `web` job SHALL run in the caller's GitHub Environment and test the site with Playwright instead of Maestro (INF-2405), exporting `web-url` as `E2E_BASE_URL`; with an empty `test-command` it runs `npx playwright test` from the app's `playwright.config.ts`.

#### Scenario: Deployed site
- **WHEN** `web-url` is `https://develop.app.example.com` and `include-tags` is empty
- **THEN** `npx playwright test` runs every test against `E2E_BASE_URL=https://develop.app.example.com`

### Requirement: Web tags
On the `web` job a non-empty `include-tags` (comma-separated) SHALL limit the run to tests whose titles carry those tags.

#### Scenario: Master smoke
- **WHEN** `include-tags` is `smoke`
- **THEN** only tests whose title carries `@smoke` run

### Requirement: Web traces stay on the runner
The `web` job SHALL delete trace zips before failure artifacts upload, since the redaction cannot scrub compressed files.

#### Scenario: Failed web run
- **WHEN** a Playwright test fails and leaves `trace.zip`
- **THEN** the uploaded artifact has the screenshots and report but no `trace.zip`
