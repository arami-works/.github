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

### Requirement: A release npm already holds is not a failure

When `changeset publish` fails only because npm already holds a version (E409, staged or
published), `changeset-version.yml` SHALL pass once npm shows every such version built from the commit being released (`gitHead`), after creating
the version's git tag and GitHub release, and SHALL warn. Any other publish failure SHALL fail the
run.

#### Scenario: Staged version goes live

- **WHEN** a package fails with E409 "Cannot publish over previously staged version" and npm shows that version, built from this commit, within 10 minutes
- **THEN** the run passes with a warning, and the version's tag and GitHub release are created

#### Scenario: Version built from another commit

- **WHEN** a package fails with E409 and npm's version names another commit as its `gitHead`, or none
- **THEN** the run fails, naming that commit, and no tag is created

#### Scenario: Version never shows up

- **WHEN** a package fails with E409 and npm still does not show that version after 10 minutes
- **THEN** the run fails, naming the version

#### Scenario: Another failure

- **WHEN** any failed package's reason is not a conflict (for example E404 or ENEEDAUTH)
- **THEN** the run fails at once, without waiting
