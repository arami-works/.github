## ADDED Requirements

### Requirement: Each platform waits only on its own build
`cd.yml` SHALL run `build / ios` and `build / android` as separate jobs, not legs of one matrix job, and `e2e / <platform>` and `app / <platform>` SHALL need only that platform's build job (INF-2559).

#### Scenario: One build finishes first
- **WHEN** `build / android` finishes while `build / ios` is still running
- **THEN** `e2e / android` starts at once, without waiting for `build / ios`

#### Scenario: One platform ticked
- **WHEN** the develop button runs with only ios ticked
- **THEN** `build / android`, `e2e / android` and `app / android` are skipped and the iOS jobs run as before
