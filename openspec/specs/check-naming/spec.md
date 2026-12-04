# check-naming Specification

## Purpose

How shared workflow jobs and caller jobs combine into lowercase <area> / <action> check names.

## Requirements

### Requirement: Shared jobs complete an area / action check name
Each job in a shared reusable workflow SHALL be named with a short lowercase action, so that a caller job named for the area produces a check `<area> / <action>` without stutter.

#### Scenario: Changeset check
- **WHEN** a caller runs `changeset-check.yml` as job `changeset`
- **THEN** the check is named `changeset / check`

#### Scenario: Merge notification
- **WHEN** a caller runs `notify-merge.yml` as job `notify`
- **THEN** the check is named `notify / slack`, not `notify / notify`

#### Scenario: Version bump
- **WHEN** a caller runs `changeset-version.yml` as job `version`
- **THEN** the check is named `version / bump`

### Requirement: Repo-local workflow jobs follow the pattern
A workflow in this repo that is not called by another job SHALL name its job with the full `<area> / <action>` string.

#### Scenario: Major tag move
- **WHEN** `major-tag.yml` runs on a release tag
- **THEN** its job shows as `release / major-tag`
