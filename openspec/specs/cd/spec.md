# cd Specification

## Purpose

Shared develop and production deploy (cd.yml) called from a repo's release buttons.

## Requirements

### Requirement: Button-driven deploy
`cd.yml` SHALL be called from a repo's Develop and Production buttons with `environment` `develop` or `master`; an empty `environment` SHALL deploy nothing, and it SHALL have no push or tag trigger.

#### Scenario: Empty environment
- **WHEN** `cd.yml` is called with `environment: ""`
- **THEN** no target deploys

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

### Requirement: Smoke e2e on production
The `e2e` target SHALL run `e2e-maestro.yml` on the test builds, and on `master` SHALL run only flows tagged `smoke`.

#### Scenario: Production e2e
- **WHEN** the production button runs with e2e ticked
- **THEN** Maestro runs with `--include-tags smoke`

### Requirement: Develop deploy guards
On `develop`, `plan` SHALL fail when no target is ticked, when the run is not on the default branch, or when the repo is in changesets pre mode.

#### Scenario: Nothing ticked
- **WHEN** the Develop button runs with every target unticked
- **THEN** `plan` fails and nothing deploys

#### Scenario: Pre mode
- **WHEN** `.changeset/pre.json` exists
- **THEN** `plan` fails asking to leave pre mode

### Requirement: Doppler config matches the environment
Before the `app` and `web` jobs read Doppler, they SHALL fail when `DOPPLER_TOKEN` resolves to a Doppler config other than the deploy environment (`develop` or `master`). Dry runs skip the check.

#### Scenario: Token from the other environment
- **WHEN** the `master` environment's `DOPPLER_TOKEN` reads the `develop` config
- **THEN** the job fails before building, naming both configs and the `sync-secrets.py --repo <repo> --name DOPPLER_TOKEN` command that fixes it

### Requirement: Production deploys the latest stable tag
On `master` with an empty `tag`, `plan` SHALL resolve and deploy the newest stable `vX.Y.Z` tag.

#### Scenario: No tag input
- **WHEN** the Production button runs without `tag`
- **THEN** the newest stable release tag is deployed

### Requirement: Backend deploy syncs auth email
When the `backend` target runs and `<working_directory>/supabase/email.json` exists, `cd / backend` SHALL run the auth email sync for the run's environment after `functions deploy`. Without the file, it SHALL skip the sync. The callable workflow `auth-email.yml` SHALL run the same sync on its own.

#### Scenario: App without email.json
- **WHEN** the backend deploys for a repo with no `supabase/email.json`
- **THEN** the job skips the sync and passes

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

### Requirement: Firebase IPA handed to e2e
When the app job builds an installable iOS IPA for Firebase and e2e covers ios, it SHALL upload that IPA as artifact `e2e-app-ios-device`, alongside the simulator build `e2e-app-ios`.

#### Scenario: Develop deploy with e2e
- **WHEN** the develop button runs with app, ios and e2e ticked and `firebase_groups` set
- **THEN** artifact `e2e-app-ios-device` holds the develop IPA that went to Firebase

#### Scenario: e2e only
- **WHEN** only e2e is ticked
- **THEN** no `e2e-app-ios-device` artifact is uploaded and iOS e2e uses the simulator
