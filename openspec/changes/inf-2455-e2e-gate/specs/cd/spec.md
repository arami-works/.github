## MODIFIED Requirements

### Requirement: Fixed target order
Targets SHALL run in the order `plan` → `backend` → `build / ios`, `build / android` and `build / web` → `e2e / <platform>` → `app / ios`, `app / android` and `web` → `storybook`; a failed `backend` SHALL skip every later target except `storybook`, each platform's e2e SHALL wait only on its own build, each platform's publish SHALL wait only on its own e2e, and a `storybook` failure SHALL block nothing.

#### Scenario: Backend failure
- **WHEN** `backend` fails
- **THEN** every build, e2e, `app / <platform>` and `web` job is skipped

#### Scenario: One platform fails
- **WHEN** `build / android` fails and `build / ios` succeeds
- **THEN** `e2e / ios` and `app / ios` run and `e2e / android` is skipped

#### Scenario: One platform's e2e fails
- **WHEN** `e2e / android` fails and `e2e / ios` succeeds
- **THEN** `app / ios` publishes and `app / android` is skipped

### Requirement: App build per platform
`cd.yml` SHALL build each platform in `platforms` in its own `build / <platform>` job, on `build_runner_ios` (default `mac-studio-build-ios`) and `build_runner_android` (default `mac-studio-build-android`); the build job SHALL upload the store and installable builds and the e2e build as artifacts and SHALL NOT publish. The `app / <platform>` job SHALL download them and run the OTA update, Firebase distribution, on master with `store_submit` the store submit, and the `Deployed` step.

#### Scenario: Both platforms
- **WHEN** the develop button runs with android and ios ticked
- **THEN** `build / ios` and `build / android` run at the same time, and nothing is published until each platform's e2e passes

#### Scenario: Production submit
- **WHEN** the production button runs with ios ticked, `store_submit` set and `e2e / ios` green
- **THEN** `app / ios` submits the store build to App Store Connect

### Requirement: e2e follows the ticked targets
Each ticked app platform and web SHALL run its own e2e on the build of this run, and nothing else SHALL; there SHALL be no input that makes a run test-only. `skip_e2e` SHALL skip every e2e job and publish without it.

#### Scenario: iOS ticked
- **WHEN** the develop button runs with only ios ticked
- **THEN** `e2e / ios` runs, `e2e / web` does not, and `app / ios` publishes after it passes

#### Scenario: Test-only
- **WHEN** a caller still passes the deprecated `e2e: true`
- **THEN** `plan` warns that the input is ignored and the run publishes after e2e as usual

#### Scenario: e2e fails
- **WHEN** `e2e / ios` fails
- **THEN** no OTA update, Firebase release or store submit happens for iOS and the gate does not count the run as an iOS deploy

#### Scenario: Emergency
- **WHEN** the develop button runs with ios and `skip_e2e` ticked
- **THEN** no e2e runs and `app / ios` publishes

### Requirement: Firebase IPA handed to e2e
When `build / ios` builds an installable IPA for Firebase, it SHALL upload it as artifact `e2e-app-ios-device`, alongside the simulator build `e2e-app-ios`; iOS e2e SHALL test that IPA on the phone, and `app / ios` SHALL send the same IPA to Firebase.

#### Scenario: Develop deploy with e2e
- **WHEN** the develop button runs with ios ticked and `firebase_groups` set
- **THEN** the IPA tested by `e2e / ios` is the one Firebase receives

#### Scenario: e2e only
- **WHEN** `firebase_groups` is empty
- **THEN** no `e2e-app-ios-device` artifact is uploaded and iOS e2e uses the simulator

### Requirement: Production release gate
On `master`, `plan` SHALL run the release gate with `require-e2e`, which requires a prior develop deploy of the code being released and a green develop e2e on it; a failed gate SHALL fail `plan` and skip every target. A dry run SHALL name the job `plan (dry run)`. The gate SHALL count as an app deploy a successful `app / ios` or `app / android` job, and the single `app` job of older runs, whose `Deployed` step succeeded.

#### Scenario: Untested code
- **WHEN** production is pressed with code newer than the last develop deploy
- **THEN** `plan` fails and nothing deploys

#### Scenario: Split develop deploy
- **WHEN** the last develop run on the code has a successful `cd / app / ios` with a successful `Deployed` step and a green `cd / e2e / ios`
- **THEN** the gate counts it as a tested develop deploy

#### Scenario: Develop deploy skipped e2e
- **WHEN** the last develop deploy of the code ran with `skip_e2e`
- **THEN** `plan` fails and nothing deploys

### Requirement: Smoke e2e on production
Every production run SHALL run `e2e-maestro.yml` on this run's builds with only flows tagged `smoke`, unless `skip_e2e` is ticked.

#### Scenario: Production e2e
- **WHEN** the production button runs with ios ticked
- **THEN** Maestro runs `e2e / ios` with `--include-tags smoke` before `app / ios` submits

## ADDED Requirements

### Requirement: Web deploys after its e2e
`build / web` SHALL deploy a Vercel preview and expose its URL; `e2e / web` SHALL test that URL; `web` SHALL promote the preview to production only when `e2e / web` passed (or `skip_e2e` is ticked).

#### Scenario: Web e2e fails
- **WHEN** `e2e / web` fails
- **THEN** the production domain still serves the previous deployment
