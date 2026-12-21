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
The `android` and `ios` jobs SHALL claim a real phone (see "Native e2e runs only on a real phone"), and the `web` job SHALL start headless Chrome. Each SHALL expose the device to the caller's commands as `E2E_DEVICE` with `E2E_PLATFORM`.

#### Scenario: Default test command
- **WHEN** `test-command` is empty
- **THEN** the job runs the suite against `E2E_DEVICE` with a JUnit report at `<artifact-path>/report.xml`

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
When `app-artifact` is set, the job SHALL install the same-run build from artifact `<app-artifact>-<platform>` (Android: one `.apk`; iOS: the IPA in `<app-artifact>-ios-device`) instead of running `setup-command` and `build-command`, and SHALL export the installed app id as `MAESTRO_APP_ID`.

#### Scenario: Android test build
- **WHEN** `app-artifact: e2e-app` and artifact `e2e-app-android` holds one `.apk`
- **THEN** the apk is installed on the attached phone and flows can use `appId: ${MAESTRO_APP_ID}`

### Requirement: Per-platform test accounts
When the `E2E_TEST_ACCOUNTS` secret is set, the job SHALL export the platform's entry as masked `E2E_EMAIL`/`E2E_PASSWORD` and `MAESTRO_E2E_EMAIL`/`MAESTRO_E2E_PASSWORD`, and fail when the platform has no entry.

#### Scenario: Missing platform entry
- **WHEN** the secret has no `ios` key and the `ios` job runs
- **THEN** the job fails with `E2E_TEST_ACCOUNTS has no ios entry`

### Requirement: e2e run id
Every job SHALL export `E2E_RUN_ID` and `MAESTRO_E2E_RUN_ID` as the workflow run id, which apps put on every analytics event of the run (`e2e_run`).

#### Scenario: Run id in flows
- **WHEN** a flow opens `${MAESTRO_APP_ID}://e2e/analytics?run=${MAESTRO_E2E_RUN_ID}`
- **THEN** the app receives this workflow run's id

### Requirement: Mixpanel reader for analytics checks
When the secret `MIXPANEL_E2E_SERVICE_ACCOUNT` (JSON `username`, `secret`) and the Environment variable `MIXPANEL_PROJECT_ID` are both set, the android and ios jobs SHALL export a masked `MAESTRO_MIXPANEL_AUTH` (the HTTP Basic value) and `MAESTRO_MIXPANEL_PROJECT_ID`, never the raw secret, and redact the auth value from failure artifacts. With either unset they export neither.

#### Scenario: No Mixpanel reader
- **WHEN** `MIXPANEL_PROJECT_ID` is unset
- **THEN** the job logs that analytics checks are skipped and runs the flows

#### Scenario: Malformed secret
- **WHEN** `MIXPANEL_E2E_SERVICE_ACCOUNT` is not JSON with `username` and `secret`
- **THEN** the job fails with `MIXPANEL_E2E_SERVICE_ACCOUNT must be JSON with username and secret`

### Requirement: Studio runner defaults
`android-runner` SHALL default to `mac-studio-e2e-android`, `ios-runner` to `mac-studio-e2e-ios` and `web-runner` to `ubuntu-latest`. The Studio's e2e runners are org runners shared by every app repo.

#### Scenario: Default runners
- **WHEN** a caller omits the runner inputs
- **THEN** the native jobs target the Studio e2e runners and web runs on `ubuntu-latest`

### Requirement: Native e2e runs only on a real phone
The `android` and `ios` jobs SHALL run the suite on a phone attached to the runner (Android over adb, iPhone through `devicectl`) and SHALL NOT boot a simulator or an emulator on any runner. `android-prefer-real-device` and `ios-prefer-real-device` SHALL be accepted and ignored with a warning (INF-2540 D3).

#### Scenario: Phone attached
- **WHEN** an authorized, booted phone is attached and no other job holds its lock
- **THEN** `E2E_DEVICE` is its serial or UDID, `E2E_REAL_DEVICE` is `1`, and no simulator or emulator starts

#### Scenario: Old caller input
- **WHEN** a caller passes `ios-prefer-real-device: false`
- **THEN** the job warns that the input is ignored and runs on the iPhone

#### Scenario: Linux runner
- **WHEN** a caller passes a Linux `android-runner` or `ios-runner`
- **THEN** the job fails before taking a Studio slot, saying only a macOS runner with a phone is supported

#### Scenario: iOS without app-artifact
- **WHEN** the `ios` job runs with an empty `app-artifact`
- **THEN** it fails at once: native iOS e2e needs the device IPA from `<app-artifact>-ios-device`, and there is no simulator to build for

### Requirement: No usable phone fails at once
When the only phone is held by another job, the job SHALL wait for its lock as before. When no phone is usable for any other reason, the job SHALL fail at once with an error naming the reason: none attached, not authorized, offline, locked, Developer Mode off, or UDID not in the provisioning profile of `<app-artifact>-ios-device` (INF-2540 D4).

#### Scenario: iPhone unplugged
- **WHEN** the `ios` job starts and `devicectl` lists no connected iPhone
- **THEN** the job fails with `No usable iPhone: none connected` and no suite runs

#### Scenario: iPhone not in the profile
- **WHEN** the connected iPhone's UDID is not in the IPA's profile
- **THEN** the job fails naming the UDID and the profile

#### Scenario: No device build
- **WHEN** the run has no `<app-artifact>-ios-device` artifact
- **THEN** the job fails with `no device IPA in <app-artifact>-ios-device`

### Requirement: Retry only after infra errors
After a failed suite run, the job SHALL run the suite once more on the same phone only when its output shows an infra error and no assertion failure, keeping the first output under `<artifact-path>/attempt-1/`. Any assertion failure SHALL fail the job without a retry (INF-2540 D5).

#### Scenario: Failure kinds
- **WHEN** the output shows a driver start, app install, device disconnect, adb or maestro-runner error
- **THEN** it is infra; `Element not found`, `Assertion is false` and an `extendedWaitUntil` timeout are assertions, and an output with both is an assertion

#### Scenario: Element not found
- **WHEN** the suite fails with `Element not found: id="settings-sign-out"`
- **THEN** the job fails after one run, with an error saying it was not retried because an assertion failed

#### Scenario: Driver did not start
- **WHEN** the suite fails because the XCTest driver did not start
- **THEN** the suite runs once more on the same iPhone

#### Scenario: One retry per job
- **WHEN** the smoke stage was retried after an infra error and the next stage hits another
- **THEN** the job fails without a second retry

#### Scenario: Unrecognised failure
- **WHEN** a failed run's output shows neither an infra error nor an assertion
- **THEN** the job fails without a retry

### Requirement: Smoke flows first
With an empty `test-command` and empty `include-tags`, the android and ios jobs SHALL run the flows tagged `smoke` first and, only if they pass, the remaining flows with `--exclude-tags smoke`. When no flow is tagged `smoke`, it SHALL run the whole suite in one stage with a warning. A non-empty `include-tags` SHALL run only those tags, in one stage (INF-2540 D6).

#### Scenario: Sign-in broken
- **WHEN** the `smoke` flow `sign-in.yaml` fails
- **THEN** the job fails without running the other flows

#### Scenario: No smoke tags
- **WHEN** no flow under `flows-path` carries the `smoke` tag
- **THEN** the job warns `no smoke flows` and runs the whole suite once

#### Scenario: Smoke passes
- **WHEN** the `smoke` flows pass and other flows exist
- **THEN** the job runs the other flows with `--exclude-tags smoke`; the smoke report is under `<artifact-path>/smoke/` and the rest's at `<artifact-path>/report.xml`

#### Scenario: Production smoke run
- **WHEN** `include-tags` is `smoke`
- **THEN** only the `smoke` flows run, in one stage

### Requirement: Per-flow results on every run
Each android, ios and web job SHALL, after the `Redact test account` step and whatever the suite's result, write a table of every flow in its JUnit reports (stage, flow, result, time) to the job summary. It SHALL count passed, failed and skipped flows, leaving out a first attempt that was retried, and SHALL upload the redacted `report.xml` files as `e2e-<platform>-reports`. The step SHALL never fail the job.

#### Scenario: Staged run with a retry
- **WHEN** the smoke stage passed on its retry and one other flow failed
- **THEN** the summary lists the smoke flows, the retried first attempt marked as such, and the failed flow, and counts only the final attempts

#### Scenario: Green run
- **WHEN** every flow passes
- **THEN** the job summary shows each flow with its time and `e2e-<platform>-reports` holds the reports

#### Scenario: No report
- **WHEN** the job fails before any flow runs
- **THEN** the summary says no JUnit report was written and the step passes
