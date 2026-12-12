## MODIFIED Requirements

### Requirement: Per-platform test accounts
When the `E2E_TEST_ACCOUNTS` secret is set, every job (android, ios and web) SHALL export the platform's entry as masked `E2E_EMAIL`/`E2E_PASSWORD` and `MAESTRO_E2E_EMAIL`/`MAESTRO_E2E_PASSWORD`, and fail when the platform has no entry.

#### Scenario: Missing platform entry
- **WHEN** the secret has no `ios` key and the `ios` job runs
- **THEN** the job fails with `E2E_TEST_ACCOUNTS has no ios entry`

#### Scenario: Web account
- **WHEN** the secret has a `web` key and the `web` job runs
- **THEN** flows read that account as `MAESTRO_E2E_EMAIL` and `MAESTRO_E2E_PASSWORD`

## ADDED Requirements

### Requirement: Web app id
The `web` job SHALL run in the caller's GitHub Environment and export `web-url` as `MAESTRO_APP_ID` and `E2E_APP_ID`, so flows written as `appId: ${MAESTRO_APP_ID}` target the site.

#### Scenario: Deployed site
- **WHEN** `web-url` is `https://develop.app.example.com`
- **THEN** Maestro opens that URL for `launchApp` and flows see `MAESTRO_APP_ID=https://develop.app.example.com`
