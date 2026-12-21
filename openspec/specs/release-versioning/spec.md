# release-versioning Specification

## Purpose

Changeset checks, Version PRs, release tags and the floating major tag callers pin.

## Requirements

### Requirement: Every PR adds a changeset
`changeset-check.yml` SHALL fail a pull request that adds no `.changeset/*.md`, except branches starting `changeset-release/` or `dependabot/`.

#### Scenario: Missing changeset
- **WHEN** a feature PR adds no changeset
- **THEN** `changeset / check` fails

#### Scenario: Version PR
- **WHEN** the PR branch is `changeset-release/main`
- **THEN** the check is skipped

### Requirement: Release tags and floating major tag
On a push to `main`, this repo SHALL open or update the Version PR and, when it merges, tag `vX.Y.Z`; `major-tag.yml` SHALL then move `v<MAJOR>` to that stable tag and ignore prereleases.

#### Scenario: Version PR merge
- **WHEN** the Version PR bumping to 2.0.0 merges
- **THEN** tag `v2.0.0` is created and `v2` points at it

### Requirement: Store lines in changesets
An app changeset MAY carry a `store-en:` and a `store-ko:` line after its summary, as the users' "What's new" text. `changeset / check` SHALL fail a PR whose changeset has only one of the pair, puts them before the summary, leaves one empty, or has one over 500 characters.

#### Scenario: A pair after the summary
- **WHEN** a changeset has its summary, then `store-en: Fixed.` and `store-ko: 고쳤어요.`
- **THEN** the check passes

#### Scenario: A lone line
- **WHEN** a changeset has `store-en:` and no `store-ko:`
- **THEN** the check fails with "has store lines but no store-ko"

#### Scenario: No store lines
- **WHEN** no changeset in the PR has store lines
- **THEN** the step prints "No store notes in this PR's changesets" and passes
