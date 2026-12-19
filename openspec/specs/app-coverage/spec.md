# app-coverage Specification

## Purpose

Every Expo app keeps its app logic fully covered by unit tests, enforced in `ci / gate` by Jest's threshold from `@aramiworks/expo-config` and shown in the `ci / gate` job summary (INF-2495, INF-2504, INF-2514).

## Requirements

### Requirement: Coverage gate
Each app's `npm run test` SHALL fail when app-logic coverage is below 100% on any of lines, functions, statements or branches, so `ci / gate` fails. App logic is `src/**/*.{ts,tsx}` without stories, `*.states.*`, `src/storybook/`, type files, tests and `__mocks__`.

#### Scenario: Uncovered function
- **WHEN** a PR adds a function in `src/` that no test calls
- **THEN** `ci / gate` fails with Jest's coverage threshold message

#### Scenario: Uncovered branch
- **WHEN** a PR adds an `if` in `src/` whose else path no test takes
- **THEN** `ci / gate` fails with Jest's branches threshold message

#### Scenario: Excluded file
- **WHEN** a PR changes only a story or an `app/` route re-export
- **THEN** coverage thresholds are unaffected

### Requirement: Routes only re-export
Files under an app's `app/` (expo-router routes) SHALL contain only imports and re-exports (`export … from`, `export { X }`, `export default X`), so all app code is in `src/` where coverage and steiger measure it. The `@aramiworks/expo-config` ESLint preset SHALL fail `npm run lint` otherwise.

#### Scenario: Logic in a route
- **WHEN** a PR defines a component or calls a function in `app/_layout.tsx`
- **THEN** `ci / gate` fails at lint, asking to move the code to `src/`

### Requirement: Coverage report
Each app's `PR` workflow SHALL pass `coverage_directory: coverage` to `ci.yml`, so the coverage totals appear in the `ci / gate` job summary. Apps SHALL NOT upload coverage to an outside service (INF-2504: the threshold already gates; Codecov was dropped).

#### Scenario: PR report
- **WHEN** a PR's CI runs tests
- **THEN** the `ci / gate` job summary shows a Coverage table with lines, statements, functions and branches
