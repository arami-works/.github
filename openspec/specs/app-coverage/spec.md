# app-coverage Specification

## Purpose

Every Expo app keeps its app logic fully covered by unit tests, enforced in `ci / gate` by Jest's threshold from `@aramiworks/expo-config` and shown in the `ci / gate` job summary (INF-2495, INF-2504).

## Requirements

### Requirement: Coverage gate
Each app's `npm run test` SHALL fail when app-logic coverage is below 100% lines, 100% functions or 90% branches, so `ci / gate` fails.

#### Scenario: Uncovered function
- **WHEN** a PR adds a function in `src/` that no test calls
- **THEN** `ci / gate` fails with Jest's coverage threshold message

#### Scenario: Excluded file
- **WHEN** a PR changes only a story or an `app/` route re-export
- **THEN** coverage thresholds are unaffected

### Requirement: Coverage report
Each app's `PR` workflow SHALL pass `coverage_directory: coverage` to `ci.yml`, so the coverage totals appear in the `ci / gate` job summary. Apps SHALL NOT upload coverage to an outside service (INF-2504: the threshold already gates; Codecov was dropped).

#### Scenario: PR report
- **WHEN** a PR's CI runs tests
- **THEN** the `ci / gate` job summary shows a Coverage table with lines, statements, functions and branches
