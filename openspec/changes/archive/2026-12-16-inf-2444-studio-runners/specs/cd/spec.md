## MODIFIED Requirements

### Requirement: Fixed target order
Targets SHALL run in the order `plan` → `backend` → `app / ios`, `app / android` and `web` → `e2e` and `storybook`; a failed `backend` SHALL skip both app jobs, `web` and `e2e`, each platform's e2e SHALL wait only on its own app job, and a `storybook` failure SHALL block nothing.

#### Scenario: Backend failure
- **WHEN** `backend` fails
- **THEN** `app / ios`, `app / android`, `web` and `e2e` are skipped

#### Scenario: One platform fails
- **WHEN** `app / android` fails and `app / ios` succeeds
- **THEN** `e2e / ios` runs and `e2e / android` is skipped

### Requirement: Production release gate
On `master`, `plan` SHALL run the release gate, which requires a prior develop deploy of the code being released; a failed gate SHALL fail `plan` and skip every target. A dry run SHALL name the job `plan (dry run)`. The gate SHALL count as an app deploy a successful `app / ios` or `app / android` job, and the single `app` job of older runs, whose `Deployed` step succeeded.

#### Scenario: Untested code
- **WHEN** production is pressed with code newer than the last develop deploy
- **THEN** `plan` fails and nothing deploys

#### Scenario: Split develop deploy
- **WHEN** the last develop run on the code has a successful `cd / app / ios` with a successful `Deployed` step
- **THEN** the gate counts it as a develop deploy

## ADDED Requirements

### Requirement: App build per platform
`cd.yml` SHALL build each platform in `platforms` in its own job, `app / ios` on `build_runner_ios` (default `mac-studio-build-ios`) and `app / android` on `build_runner_android` (default `mac-studio-build-android`), on develop and master; each job SHALL run its platform's OTA update, builds, Firebase distribution, e2e artifact, `Deployed` step and, on master with `store_submit`, its store submit. A non-empty `eas_runner` SHALL be used for both when the platform input is empty.

#### Scenario: Both platforms
- **WHEN** the develop button runs with android and ios ticked
- **THEN** `app / ios` and `app / android` run at the same time on their runners

#### Scenario: Production submit
- **WHEN** the production button runs with ios ticked and `store_submit`
- **THEN** `app / ios` submits the store build to App Store Connect

### Requirement: e2e follows the ticked targets
Each ticked app platform and web SHALL run its own e2e, and nothing else SHALL. The e2e box SHALL make the run test-only: the ticked app platforms are built and tested but not published (no OTA, Firebase, store submit or `Deployed` step) and web is not deployed; with no app platform or web ticked it SHALL run nothing.

#### Scenario: iOS ticked
- **WHEN** the develop button runs with only ios ticked
- **THEN** `e2e / ios` runs and `e2e / web` does not

#### Scenario: Test-only
- **WHEN** the develop button runs with ios and e2e ticked
- **THEN** the iOS test build runs `e2e / ios`, nothing is published and the gate does not count the run as a deploy
