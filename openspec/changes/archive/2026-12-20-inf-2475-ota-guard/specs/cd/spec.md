## ADDED Requirements

### Requirement: OTA guard on patch releases

With `app` ticked and a patch version X.Y.Z (Z > 0), `plan` SHALL compare the app's native fingerprint at the release commit with the one at the newest stable `vX.Y.*` tag below X.Y.Z, and SHALL fail when they differ, naming the changed sources and saying to add a minor changeset. X.Y.0, or no such tag, SHALL skip the guard. In a dry run, `fingerprint_stub` SHALL replace both fingerprints with `base.json` and `head.json` from that directory; outside a dry run it SHALL fail.

#### Scenario: Native change in a patch

- **WHEN** develop releases 1.9.1 and a native module changed since `v1.9.0`
- **THEN** `plan` fails with "native change in a patch release" and nothing deploys

#### Scenario: JavaScript-only patch

- **WHEN** develop releases 1.9.1 and the fingerprint equals `v1.9.0`'s
- **THEN** `plan` passes and the app job publishes the OTA

#### Scenario: Store release

- **WHEN** the version is 1.10.0
- **THEN** the guard is skipped

### Requirement: Store release notice

On master, with `app` ticked and a version X.Y.0, `plan` SHALL add a `Store release` notice and job summary line saying that no OTA reaches older installs and that Update policy should be pressed once the stores approve the release.

#### Scenario: Minor release to production

- **WHEN** Production releases `v1.10.0` with the app ticked
- **THEN** the run shows the `Store release` notice
