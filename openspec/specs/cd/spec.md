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
Targets SHALL run in the order `plan` → `backend` → `app` and `web` → `e2e` and `storybook`; a failed `backend` SHALL skip `app`, `web` and `e2e`, and a `storybook` failure SHALL block nothing.

#### Scenario: Backend failure
- **WHEN** `backend` fails
- **THEN** `app`, `web` and `e2e` are skipped

### Requirement: Production release gate
On `master`, `plan` SHALL run the release gate, which requires a prior develop deploy of the code being released; a failed gate SHALL fail `plan` and skip every target. A dry run SHALL name the job `plan (dry run)`.

#### Scenario: Untested code
- **WHEN** production is pressed with code newer than the last develop deploy
- **THEN** `plan` fails and nothing deploys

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
