# caller-templates Specification

## Purpose

The four caller workflows (PR, Main, Develop, Production) that every repo copies from fixtures/callers/.

## Requirements

### Requirement: Four caller workflows
`fixtures/callers/` SHALL provide `pr.yml` (jobs `ci`, `changeset`, `decisions`), `main.yml` (`version`, `notify`, `wiki`), `develop.yml` (`ci`, `cd`) and `production.yml` (`cd`), each calling the shared workflows at the current major tag.

#### Scenario: New repo
- **WHEN** a repo copies `pr.yml`
- **THEN** its PRs report `ci / gate` and `changeset / check`
