# e2e-check Specification

## Purpose

Every app PR that changes the app also updates its e2e tests: the Maestro flows (iOS and Android) and the Playwright specs (web), or says in its body why none are needed (INF-2412).

## Requirements

### Requirement: App changes update the e2e tests

`e2e-check.yml` SHALL fail a pull request whose diff against its own base changes a file matching `source_paths` and not `ignore_paths`, unless the diff also changes a file matching `native_paths` and a file matching `web_paths`. Each missing platform SHALL get its own error.

#### Scenario: Screen change without e2e

- **WHEN** a PR changes `src/pages/home/Home.tsx` and nothing under `.maestro/` or `e2e/web/`
- **THEN** `e2e / check` fails with one error for iOS and Android (Maestro) and one for web (Playwright)

#### Scenario: Tests and stories only

- **WHEN** a PR changes only `*.test.ts`, `*.stories.tsx`, `*.states.tsx` or `src/storybook/` files
- **THEN** the check passes

### Requirement: Waiver with a reason

A line in the PR body that starts with `e2e: none` followed by a separator and a reason SHALL waive both platforms; `e2e-native:` and `e2e-web:` SHALL waive one. A waiver without a reason, or not at the start of a line, SHALL NOT count. The caller SHALL re-run the check when the body is edited.

#### Scenario: Native-only change

- **WHEN** a PR changes `app/`, updates `.maestro/flows/` and its body says `e2e-web: none — native-only screen`
- **THEN** the check passes

### Requirement: Platform off

An empty `native_paths` or `web_paths` SHALL turn that platform's check off, for an app that has no tests for it yet.

#### Scenario: App without Maestro flows

- **WHEN** a caller passes `native_paths: ""` and the PR changes `src/` and `e2e/web/`
- **THEN** the check passes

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
