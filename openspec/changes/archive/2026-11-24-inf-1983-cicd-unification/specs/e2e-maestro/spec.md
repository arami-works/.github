## ADDED Requirements

### Requirement: Studio slot lock
On macOS, the `android` and `ios` jobs SHALL acquire a Studio slot through `.github/actions/studio-lock` before the suite when `studio-lock` is true (default) and release it in an always-run step.

#### Scenario: Lock released after failure
- **WHEN** the suite fails on the Studio
- **THEN** the slot is still released

### Requirement: Installed-app mode
When `app-artifact` is set, the job SHALL install the same-run build from artifact `<app-artifact>-<platform>` instead of running `setup-command` and `build-command`, and SHALL export the installed app id as `MAESTRO_APP_ID`.

#### Scenario: Android test build
- **WHEN** `app-artifact: e2e-app` and artifact `e2e-app-android` holds one `.apk`
- **THEN** the apk is installed on the booted emulator and flows can use `appId: ${MAESTRO_APP_ID}`

### Requirement: Per-platform test accounts
When the `E2E_TEST_ACCOUNTS` secret is set, the job SHALL export the platform's entry as masked `E2E_EMAIL`/`E2E_PASSWORD` and `MAESTRO_E2E_EMAIL`/`MAESTRO_E2E_PASSWORD`, and fail when the platform has no entry.

#### Scenario: Missing platform entry
- **WHEN** the secret has no `ios` key and the `ios` job runs
- **THEN** the job fails with `E2E_TEST_ACCOUNTS has no ios entry`

### Requirement: Studio runner defaults
`android-runner` SHALL default to `mac-studio-android`, `ios-runner` to `mac-studio-ios` and `web-runner` to `ubuntu-latest`.

#### Scenario: Default runners
- **WHEN** a caller omits the runner inputs
- **THEN** the native jobs target the Studio runners and web runs on `ubuntu-latest`
