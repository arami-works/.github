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
`cd.yml` SHALL build each platform in `platforms` in its own `build / <platform>` job, on `build_runner_ios` (default `mac-studio-build-ios`) and `build_runner_android` (default `mac-studio-build-android`); the build job SHALL upload the store and installable builds and the e2e build as artifacts and SHALL NOT publish. The `app / <platform>` job SHALL download them and run the OTA update, Firebase distribution, on master with `store_submit` the store submit, and the `Deployed` step.

#### Scenario: Both platforms
- **WHEN** the develop button runs with android and ios ticked
- **THEN** `build / ios` and `build / android` run at the same time, and nothing is published until each platform's e2e passes

#### Scenario: Production submit
- **WHEN** the production button runs with ios ticked, `store_submit` set and `e2e / ios` green
- **THEN** `app / ios` submits the store build to App Store Connect

### Requirement: OTA on every app run
When the `app` target publishes, `app / <platform>` SHALL publish an EAS Update to the environment's channel on every run (INF-2403). It SHALL NOT upload builds to EAS or look up stored builds to decide whether to publish. A publish that still fails after its retries SHALL only warn, and the platform SHALL go on to Firebase and the store submit. The `eas_upload` input SHALL be accepted and ignored.

#### Scenario: Same major.minor installed
- **WHEN** the develop button runs with app ticked and testers run a build of the same major.minor
- **THEN** the update is published to channel `develop` and reaches those installs, and the new build still goes to Firebase

#### Scenario: Publish fails
- **WHEN** `eas update` fails on every attempt
- **THEN** the job logs a warning and still distributes the build

#### Scenario: Old caller
- **WHEN** a caller passes `eas_upload: false`
- **THEN** the run proceeds as any other, with no `eas upload`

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

### Requirement: Web deploys after its e2e
`build / web` SHALL deploy a Vercel preview and expose its URL; `e2e / web` SHALL test that URL; `web` SHALL promote the preview to production only when `e2e / web` passed (or `skip_e2e` is ticked).

#### Scenario: Web e2e fails
- **WHEN** `e2e / web` fails
- **THEN** the production domain still serves the previous deployment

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

### Requirement: Every iOS e2e run has a device IPA
When e2e covers iOS, `build / ios` SHALL upload artifact `e2e-app-ios-device` holding an IPA installable on the Studio's iPhone: the `<env>` build when it is not store-signed, else the `<env>-internal` build. When the app has neither profile, the build SHALL fail naming the profile to add, before any e2e runs (INF-2540 D8).

#### Scenario: Store-signed env with an internal profile
- **WHEN** `<env>` builds a store-signed IPA and `eas.json` has `<env>-internal`
- **THEN** the `<env>-internal` IPA is uploaded as `e2e-app-ios-device`

#### Scenario: No installable profile
- **WHEN** `<env>` is store-signed and `eas.json` has no `<env>-internal`
- **THEN** `build / ios` fails with an error naming `<env>-internal`, and `e2e / ios` does not run

#### Scenario: No simulator build
- **WHEN** e2e covers iOS
- **THEN** no `e2e-<env>` simulator build is made and no `e2e-app-ios` artifact is uploaded

### Requirement: Store notes after the master submit
After each `eas submit` on master, the app job SHALL fill the store's "What's new" from the `store-en`/`store-ko` lines of every `CHANGELOG.md` section after the version live in that store, up to the released version, and SHALL use the default text for a language with no lines. A failure SHALL only warn.

#### Scenario: Play release with store lines
- **WHEN** Production submits 1.10.2 to the Play internal track, 1.10.0 is live on production, and 1.10.1 and 1.10.2 carry store lines
- **THEN** the internal release with the newest versionCode gets release notes for each listing language, Korean for `ko*` and English for the rest, with the lines of 1.10.1 and 1.10.2 as bullets

#### Scenario: No store lines
- **WHEN** no section in the range has store lines
- **THEN** the notes are "Bug fixes and improvements." and "버그 수정 및 개선 사항이 포함되어 있어요."

#### Scenario: First App Store release
- **WHEN** the app has no live App Store version
- **THEN** the iOS notes are skipped with a note, and the run stays green

#### Scenario: Another version being prepared
- **WHEN** App Store Connect has version 1.10.0 being prepared and Production submits 1.10.2
- **THEN** nothing is changed on App Store Connect and the summary says why

#### Scenario: Store API fails
- **WHEN** a store call fails
- **THEN** the step warns, the summary says to fill "What's new" by hand, and the platform does not fail

### Requirement: Each platform waits only on its own build
`cd.yml` SHALL run `build / ios` and `build / android` as separate jobs, not legs of one matrix job, and `e2e / <platform>` and `app / <platform>` SHALL need only that platform's build job (INF-2559).

#### Scenario: One build finishes first
- **WHEN** `build / android` finishes while `build / ios` is still running
- **THEN** `e2e / android` starts at once, without waiting for `build / ios`

#### Scenario: One platform ticked
- **WHEN** the develop button runs with only ios ticked
- **THEN** `build / android`, `e2e / android` and `app / android` are skipped and the iOS jobs run as before

### Requirement: Develop never deploys older code
On develop, `plan` SHALL skip every target, with a green run and a `Nothing deployed` warning, when the newest develop deploy other than this run is of a commit ahead of this run's commit (INF-2581). A dry run SHALL only warn, and an error reading the deploys SHALL only warn.

#### Scenario: Run queued behind a newer deploy
- **WHEN** a Develop run on commit A starts after a Develop run on B, a descendant of A, deployed
- **THEN** `plan` warns `Nothing deployed` and no target runs

#### Scenario: Redeploy the same commit
- **WHEN** a Develop run starts on the commit of the last develop deploy
- **THEN** it deploys as usual

#### Scenario: Caller without actions read
- **WHEN** the caller's `cd` job grants only `contents: read`
- **THEN** `plan` warns that the develop order was not checked and the run deploys
