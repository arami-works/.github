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
