## MODIFIED Requirements

### Requirement: Android prefers a real phone
On the Studio, the Android job SHALL run on a real phone attached over adb and boot the emulator only when no usable phone is attached or `android-prefer-real-device` is `false` (INF-2421). A phone another job holds SHALL be waited for, not skipped (INF-2439 D2).

#### Scenario: A free phone is attached
- **WHEN** one phone is attached, authorized and booted, and no other job holds its lock
- **THEN** `E2E_DEVICE` is its serial, no emulator boots, and the app is uninstalled before the install and again at the end

#### Scenario: The phone is busy
- **WHEN** the only usable phone is locked by another job
- **THEN** the job logs the holder, waits, and runs on the phone once the lock is free

#### Scenario: The phone is busy or absent
- **WHEN** no attached phone is authorized and online
- **THEN** the job logs `No usable real phone` and boots the emulator as before

#### Scenario: Lock release
- **WHEN** the job fails or is cancelled
- **THEN** the phone's lock is released; a lock older than `timeout-minutes` plus 15 minutes is stale and cleared

## ADDED Requirements

### Requirement: iOS prefers a real iPhone
In installed-app mode on the Studio, the iOS job SHALL run on a connected iPhone with Developer Mode on whose UDID is in the provisioning profile of artifact `<app-artifact>-ios-device`, installing that IPA and running the suite with pinned maestro-runner (`maestro-runner-version`, default `1.1.31`) and `apple-team-id`. It SHALL boot a simulator only when no such iPhone is connected, the artifact is missing, or `ios-prefer-real-device` is `false`. A busy iPhone SHALL be waited for.

#### Scenario: Eligible iPhone
- **WHEN** the iPhone is connected and listed in the IPA's profile, and no other job holds it
- **THEN** no simulator boots, `E2E_DEVICE` is the UDID, `E2E_REAL_DEVICE` is `1`, and the suite writes `<artifact-path>/report.xml`

#### Scenario: iPhone not in the profile
- **WHEN** the connected iPhone's UDID is not in the IPA's profile
- **THEN** the job logs why and runs on a simulator as before

#### Scenario: No device build
- **WHEN** the run has no `<app-artifact>-ios-device` artifact
- **THEN** the job runs on a simulator as before

#### Scenario: Retry on the phone
- **WHEN** the first suite run on the iPhone fails
- **THEN** it runs once more on the same iPhone, keeping the first output under `<artifact-path>/attempt-1/`
