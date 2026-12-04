## MODIFIED Requirements

### Requirement: Single required CI check
Shared CI (`ci.yml`) SHALL run every slot (lint, typecheck, test, format, audit, build) in one job, `gate`, so that a caller running it as job `ci` needs only `ci / gate` as its required CI check. A failed slot SHALL NOT stop the other slots.

#### Scenario: A failing step blocks the gate
- **WHEN** any slot fails
- **THEN** the remaining slots still run and `ci / gate` fails

#### Scenario: Skipped work passes the gate
- **WHEN** every file changed by a pull request matches `paths_ignore`
- **THEN** no slot runs and `ci / gate` passes

## ADDED Requirements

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
