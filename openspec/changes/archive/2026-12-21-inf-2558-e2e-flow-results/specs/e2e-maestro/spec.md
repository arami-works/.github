## ADDED Requirements

### Requirement: Per-flow results on every run
Each android, ios and web job SHALL, after the `Redact test account` step and whatever the suite's result, write a table of every flow in its JUnit reports (stage, flow, result, time) to the job summary. It SHALL count passed, failed and skipped flows, leaving out a first attempt that was retried, and SHALL upload the redacted `report.xml` files as `e2e-<platform>-reports`. The step SHALL never fail the job.

#### Scenario: Staged run with a retry
- **WHEN** the smoke stage passed on its retry and one other flow failed
- **THEN** the summary lists the smoke flows, the retried first attempt marked as such, and the failed flow, and counts only the final attempts

#### Scenario: Green run
- **WHEN** every flow passes
- **THEN** the job summary shows each flow with its time and `e2e-<platform>-reports` holds the reports

#### Scenario: No report
- **WHEN** the job fails before any flow runs
- **THEN** the summary says no JUnit report was written and the step passes
