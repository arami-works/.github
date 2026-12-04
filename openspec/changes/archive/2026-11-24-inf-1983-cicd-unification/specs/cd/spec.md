## ADDED Requirements

### Requirement: Button-driven deploy
`cd.yml` SHALL be called from a repo's Develop and Production buttons with `environment` `develop` or `master`; an empty `environment` SHALL deploy nothing, and it SHALL have no push or tag trigger.

#### Scenario: Empty environment
- **WHEN** `cd.yml` is called with `environment: ""`
- **THEN** no target deploys

### Requirement: Fixed target order
Targets SHALL run in the order `plan` → `backend` → `app` and `web` → `e2e` and `storybook`, with `notify` last; a failed `backend` SHALL skip `app`, `web` and `e2e`, and a `storybook` failure SHALL block nothing.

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
