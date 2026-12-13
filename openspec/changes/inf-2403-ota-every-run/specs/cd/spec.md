## ADDED Requirements

### Requirement: OTA on every app run
When the `app` target runs, the app step SHALL publish an EAS Update to the environment's channel for each release platform before building, on every run. It SHALL NOT upload builds to EAS or look up stored builds to decide whether to publish. The `eas_upload` input SHALL be accepted and ignored.

#### Scenario: Native side unchanged
- **WHEN** the develop button runs with app ticked and the fingerprint matches installed builds
- **THEN** the update is published to channel `develop` and reaches those installs, and a new build still goes to Firebase

#### Scenario: Native side changed
- **WHEN** the app's fingerprint differs from every installed build
- **THEN** the update is published but reaches no existing install, and testers get the new build through Firebase

#### Scenario: Old caller
- **WHEN** a caller passes `eas_upload: false`
- **THEN** the run proceeds as any other: OTA, then build, with no `eas upload`
