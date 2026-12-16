## ADDED Requirements

### Requirement: Local e2e before ready
On a pull request that is not a draft and changes a file matching `source_paths` and not `ignore_paths`, `e2e-check.yml` SHALL fail unless the body has a line starting `e2e: passed locally (` naming every platform the app has flows for (`ios`, `android`, `web`; a platform turned off by an empty path input is not required), or a waiver from "Waiver with a reason" covers the missing platforms. Draft PRs SHALL NOT be checked for the line. The caller SHALL re-run the check when the PR is marked ready.

#### Scenario: Ready without the line
- **WHEN** a PR that changes `src/` and `.maestro/` is marked ready with no `e2e: passed locally` line
- **THEN** `e2e / check` fails naming the missing platforms

#### Scenario: Ran locally
- **WHEN** the body says `e2e: passed locally (ios, android, web)`
- **THEN** the check passes

#### Scenario: Draft
- **WHEN** the same PR is a draft
- **THEN** the line is not required
