## ADDED Requirements

### Requirement: Coverage gate
Each app's `npm run test` SHALL fail when app-logic coverage is below 100% lines, 100% functions or 90% branches, so `ci / gate` fails.

#### Scenario: Uncovered function
- **WHEN** a PR adds a function in `src/` that no test calls
- **THEN** `ci / gate` fails with Jest's coverage threshold message

#### Scenario: Excluded file
- **WHEN** a PR changes only a story or an `app/` route re-export
- **THEN** coverage thresholds are unaffected

### Requirement: Coverage report
Each app's `PR` workflow SHALL upload coverage to Codecov through `ci.yml`'s `codecov` input.

#### Scenario: PR report
- **WHEN** a PR's CI runs tests
- **THEN** Codecov receives the lcov report for that commit
