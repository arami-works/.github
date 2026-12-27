# ci-gate Specification

## Purpose

Stack-agnostic shared CI (ci.yml) whose single required check is ci / gate.

## Requirements

### Requirement: Single required CI check
Shared CI (`ci.yml`) SHALL run every slot (lint, typecheck, test, format, audit, build) in one job, `gate`, so that a caller running it as job `ci` needs only `ci / gate` as its required CI check. A failed slot SHALL NOT stop the other slots.

#### Scenario: A failing step blocks the gate
- **WHEN** any slot fails
- **THEN** the remaining slots still run and `ci / gate` fails

#### Scenario: Skipped work passes the gate
- **WHEN** every file changed by a pull request matches `paths_ignore`
- **THEN** no slot runs and `ci / gate` passes

### Requirement: Presets with slot overrides
`ci.yml` SHALL take a `preset` (`node`, `python`, `shell`) that supplies each slot's default command; a `<slot>_command` input SHALL override it, and the literal `none` SHALL turn the slot off.

#### Scenario: Override a slot
- **WHEN** a caller sets `preset: shell` and `test_command: "exit 1"`
- **THEN** the test slot runs `exit 1` and fails the gate

### Requirement: Expected-failure self-test
With `expect_failure: true`, the gate SHALL pass only when at least one slot failed.

#### Scenario: Red fixture
- **WHEN** `expect_failure` is true and no slot failed
- **THEN** the gate fails with `expect_failure is set but no slot failed`

### Requirement: Migrations check
When `migration_paths` is set, `ci.yml` SHALL add a `migrations` step on pull requests that writes a risk report to the job summary and fails on an unmarked contract change or a contract migration without a minor changeset.

#### Scenario: Contract migration without minor changeset
- **WHEN** a PR adds a contract migration and only a patch changeset
- **THEN** `ci / gate` fails

### Requirement: Gitleaks scan
On pull requests, `ci.yml` SHALL scan the commits between the merge base and the head with a pinned, checksum-verified gitleaks and the shared `templates/gitleaks.toml` from `scripts_ref`, whatever `paths_ignore` skips, and fail `ci / gate` on any finding. A repo SHALL silence a finding only by its fingerprint in `.gitleaksignore`. Input `gitleaks: false` turns the step off.

#### Scenario: A PR adds a token
- **WHEN** a commit in the PR adds a GitHub token
- **THEN** the `Gitleaks` step fails with the redacted finding and `ci / gate` fails naming `gitleaks`

#### Scenario: Public values
- **WHEN** a PR changes a Figma file key, the Supabase CLI demo key or a `google-services.json`
- **THEN** the scan passes

#### Scenario: Docs-only PR
- **WHEN** every file the PR changes matches `paths_ignore`
- **THEN** no slot runs, the scan still runs, and the gate passes when it finds nothing

### Requirement: Licence allow-list

On a node-preset pull request that changes `package-lock.json`, `ci / gate` SHALL run a `licenses`
slot that fails unless every production package in the lockfile carries a licence on the
allow-list in `scripts/licenses.py`, naming each package that does not. `@aramiworks/*` packages
SHALL be exempt, and `licenses: false` SHALL turn the slot off.

#### Scenario: A dependency under a new licence

- **WHEN** a PR adds a production dependency licensed `AGPL-3.0`
- **THEN** `ci / gate` fails, naming the package, its version and its licence

#### Scenario: A choice of licences

- **WHEN** a package's licence is `(BSD-3-Clause OR GPL-2.0)`
- **THEN** it passes, since one side is allowed

#### Scenario: No lockfile change

- **WHEN** a PR does not change `package-lock.json`
- **THEN** the slot does not run
