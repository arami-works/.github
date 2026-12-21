# e2e-check Specification

## Purpose

Every app PR that changes the app also updates its e2e tests: the Maestro flows (iOS and Android) and the Playwright specs (web), or says in its body why none are needed (INF-2412).

## Requirements

### Requirement: Exempt branches

The check SHALL NOT run on `changeset-release/*` or `dependabot/*` branches.

#### Scenario: Dependabot bump

- **WHEN** a Dependabot PR changes `package.json`
- **THEN** `e2e / check` is skipped

### Requirement: Every testID has an e2e flow

`e2e-check.yml` SHALL fail a pull request when, for a platform, a `testID` set in the app appears in none of that platform's e2e files (`.maestro/` for native, `e2e/web/` for web) and `e2e/uncovered.json` does not list it under that platform with a reason. Each missing `testID` SHALL get its own error naming the file that sets it. The check SHALL run on every pull request, whether or not it changes the app.

#### Scenario: Screen without a flow

- **WHEN** `src/Home.tsx` sets `testID="home-screen"` and `.maestro/` asserts it but `e2e/web/` does not
- **THEN** `e2e / check` fails with an error for web naming `home-screen`

#### Scenario: Listed as uncovered

- **WHEN** `e2e/uncovered.json` lists `home-screen` under `web` with a reason
- **THEN** the web coverage check passes

### Requirement: What counts as the app

The check SHALL read `testID`s from `app/` and `src/`, excluding tests, stories, `*.states.*`, `__mocks__` and `src/storybook/`. A dynamic `testID` SHALL count by its fixed prefix.

#### Scenario: Dynamic testID

- **WHEN** a row sets ``testID={`row-${id}`}`` and a flow taps `row-1`
- **THEN** `row-` counts as reached

### Requirement: The uncovered list only shrinks

The check SHALL fail when `e2e/uncovered.json` lists a `testID` that no longer exists in `app/` or `src/`.

#### Scenario: Stale entry

- **WHEN** `e2e/uncovered.json` lists `gone-id` under `native` and no app file sets it
- **THEN** `e2e / check` fails naming `gone-id`

### Requirement: Coverage follows the platform switches

An empty `native_paths` or `web_paths` SHALL turn that platform's coverage check off.

#### Scenario: App without Maestro flows

- **WHEN** a caller passes `native_paths: ""`
- **THEN** only web coverage is checked

### Requirement: App changes need no flow change
`e2e-check.yml` SHALL NOT fail a pull request because its diff changes the app without changing `.maestro/` or `e2e/web/`, and SHALL NOT read the PR body. `source_paths` and `ignore_paths` SHALL stay accepted as inputs and be ignored (INF-2540 D7).

#### Scenario: Analytics wiring
- **WHEN** a PR changes `src/app/layouts/RootLayout.tsx` and nothing under `.maestro/` or `e2e/web/`, and every `testID` is covered
- **THEN** `e2e / check` passes

#### Scenario: Old caller input
- **WHEN** a caller still passes `source_paths`
- **THEN** the workflow accepts it and the check ignores it
