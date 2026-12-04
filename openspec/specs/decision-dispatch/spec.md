# decision-dispatch Specification

## Purpose

Sending merged decision PRs from caller repos to arami-works/engineering-log.

## Requirements

### Requirement: Dispatch merged decision PRs
`decision-dispatch.yml` SHALL send a merged pull request to arami-works/engineering-log when its head branch starts with `feat/` or `fix/`, or it carries the `decision-log` label.

#### Scenario: Merged feature branch
- **WHEN** a PR from `feat/INF-1-x` merges
- **THEN** a decision entry is dispatched

#### Scenario: Unlabelled chore branch
- **WHEN** a PR from `chore/x` without the label merges
- **THEN** nothing is dispatched
