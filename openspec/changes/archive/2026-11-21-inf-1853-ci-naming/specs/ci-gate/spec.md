## ADDED Requirements

### Requirement: Single required CI check
Shared CI SHALL report its result through one job, `gate`, so that a caller running it as job `ci` needs only `ci / gate` as its required CI check.

#### Scenario: A failing step blocks the gate
- **WHEN** any CI slot (lint, typecheck, test, format, audit, build) fails
- **THEN** `ci / gate` fails

#### Scenario: Skipped work passes the gate
- **WHEN** a pull request changes only files ignored by the path filter
- **THEN** no slot runs and `ci / gate` passes
