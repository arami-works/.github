## ADDED Requirements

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
