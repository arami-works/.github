## ADDED Requirements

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
