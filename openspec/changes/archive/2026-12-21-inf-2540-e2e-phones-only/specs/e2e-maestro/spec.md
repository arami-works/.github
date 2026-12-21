## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Workflow-owned device
The `android` and `ios` jobs SHALL claim a real phone (see "Native e2e runs only on a real phone"), and the `web` job SHALL start headless Chrome. Each SHALL expose the device to the caller's commands as `E2E_DEVICE` with `E2E_PLATFORM`.

#### Scenario: Default test command
- **WHEN** `test-command` is empty
- **THEN** the job runs the suite against `E2E_DEVICE` with a JUnit report at `<artifact-path>/report.xml`

### Requirement: Installed-app mode
When `app-artifact` is set, the job SHALL install the same-run build from artifact `<app-artifact>-<platform>` (Android: one `.apk`; iOS: the IPA in `<app-artifact>-ios-device`) instead of running `setup-command` and `build-command`, and SHALL export the installed app id as `MAESTRO_APP_ID`.

#### Scenario: Android test build
- **WHEN** `app-artifact: e2e-app` and artifact `e2e-app-android` holds one `.apk`
- **THEN** the apk is installed on the attached phone and flows can use `appId: ${MAESTRO_APP_ID}`

## REMOVED Requirements

### Requirement: Android prefers a real phone
**Reason**: replaced by "Native e2e runs only on a real phone" and "No usable phone fails at once"; the emulator fallback is gone (INF-2540 D3).
**Migration**: keep a phone attached to the Studio's Android e2e runner. A Linux `android-runner` no longer works.

### Requirement: iOS suite retry on a fresh simulator
**Reason**: no simulators (INF-2540 D3); retries follow "Retry only after infra errors".
**Migration**: none.

### Requirement: iOS prefers a real iPhone
**Reason**: replaced by "Native e2e runs only on a real phone" and "No usable phone fails at once".
**Migration**: every iOS e2e run needs `<app-artifact>-ios-device` (see the cd spec).
