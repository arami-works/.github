## ADDED Requirements

### Requirement: Local e2e before ready
On a non-draft pull request that changes app source (`source_paths`, not `ignore_paths`), `e2e-check.yml` SHALL fail unless the body has a line starting `e2e: passed locally (` naming every platform that has flows, or a waiver covers the missing ones. Draft PRs SHALL NOT need the line, and the caller SHALL re-run the check when the PR is marked ready.

#### Scenario: Ready without the line
- **WHEN** a PR that changes `src/` and `.maestro/` is marked ready with no `e2e: passed locally` line
- **THEN** `e2e / check` fails naming the missing platforms

#### Scenario: Ran locally
- **WHEN** the body says `e2e: passed locally (ios, android, web)`
- **THEN** the check passes

#### Scenario: Draft
- **WHEN** the same PR is a draft
- **THEN** the line is not required

#### Scenario: Platform without flows
- **WHEN** the caller passes `web_paths: ""` and the body says `e2e: passed locally (ios, android)`
- **THEN** the check passes
