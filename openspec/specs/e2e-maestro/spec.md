# e2e-maestro Specification

## Purpose

Shared Maestro UI e2e (e2e-maestro.yml) for Android, iOS and web.

## Requirements

### Requirement: Platform fan-out
The workflow SHALL run one job per platform listed in the comma-separated `platforms` input, with job ids `android`, `ios` and `web`.

#### Scenario: Two platforms
- **WHEN** a caller job `e2e` passes `platforms: android,ios`
- **THEN** checks `e2e / android` and `e2e / ios` run and `web` is skipped

### Requirement: Workflow-owned device
Each job SHALL boot its device (Android emulator, iOS simulator, headless Chrome) and expose it to the caller's commands as `E2E_DEVICE` with `E2E_PLATFORM`; the iOS simulator it creates SHALL be deleted afterwards.

#### Scenario: Default test command
- **WHEN** `test-command` is empty
- **THEN** the job runs `maestro test <flows-path>` against `E2E_DEVICE` with a JUnit report at `<artifact-path>/report.xml`

### Requirement: Android prefers a real phone
On the Studio, the Android job SHALL first look for a real phone attached over adb (state `device`, booted, not `emulator-*`) and claim it with a per-serial lock directory; a phone that is busy, unauthorized or offline is skipped. It SHALL boot the emulator only when no phone is free, or when `android-prefer-real-device` is `false`. On a phone the job SHALL uninstall the app before installing it and again at the end, and SHALL release the lock even when the job fails (INF-2421). A lock older than `timeout-minutes` plus 15 minutes is stale and is cleared.

#### Scenario: A free phone is attached
- **WHEN** one phone is attached and no other job holds it
- **THEN** `E2E_DEVICE` is its serial, no emulator boots, and the lock is released at the end

#### Scenario: The phone is busy or absent
- **WHEN** no attached phone is free
- **THEN** the job logs `No free real phone` and boots the emulator as before

### Requirement: iOS suite retry on a fresh simulator
When the iOS suite fails, the job SHALL delete its simulator, boot a new one of the same device type and runtime, reinstall the app in installed-app mode, and run the suite once more; the job fails only if that second run fails (INF-2213: the iOS 26.4 simulator sometimes kills the app and the XCTest driver at launch).

#### Scenario: First attempt fails, retry passes
- **WHEN** the first iOS suite run exits non-zero and the second passes
- **THEN** the job succeeds with a `retrying once on a fresh simulator` warning, the first run's output sits under `<artifact-path>/attempt-1/`, and `E2E_DEVICE` names the new simulator, which the last step deletes

### Requirement: Pinned tooling
The workflow SHALL install Maestro at `maestro-version` (default `2.12.1`) rather than the latest release.

#### Scenario: Default version
- **WHEN** a caller omits `maestro-version`
- **THEN** Maestro 2.12.1 is installed

### Requirement: Running suites are never cancelled
Each platform job SHALL use a concurrency group per repository, platform and PR or ref with `cancel-in-progress: false`.

#### Scenario: Push during a run
- **WHEN** a new push arrives while a suite is running for the same ref
- **THEN** the new run waits and the running suite completes

### Requirement: Self-hosted jobs skip fork PRs
The `android` and `ios` jobs SHALL run only for non-PR events or pull requests from the same repository.

#### Scenario: Fork pull request
- **WHEN** the triggering pull request comes from a fork
- **THEN** the `android` and `ios` jobs are skipped

### Requirement: Failure artifacts
A failed job SHALL upload `artifact-path` (default `.e2e`) as an artifact.

#### Scenario: Failed flow
- **WHEN** a Maestro flow fails
- **THEN** the job's report and debug output are uploaded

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
