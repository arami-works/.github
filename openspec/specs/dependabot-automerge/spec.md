# dependabot-automerge Specification

## Purpose

Dependabot PRs merge themselves once every check the ruleset requires has passed, so bumps of shared packages and actions no longer sit green and unmerged. The apps auto-merge every update; `.github` leaves major updates for a person (INF-2614).

## Requirements

### Requirement: Dependabot auto-merge
On a pull request opened by `dependabot[bot]`, `dependabot-automerge.yml` SHALL turn on GitHub auto-merge with squash, so the PR merges only once every check the ruleset requires has passed. It SHALL NOT check out or run the PR's code. With `majors: false` it SHALL leave a major update, or one whose type is unknown, for a person.

#### Scenario: A minor bump in an app
- **WHEN** Dependabot opens a PR bumping `@aramiworks/design-app` from 5.14.0 to 5.16.0 in an app
- **THEN** auto-merge is on, and the PR merges once `ci / gate` and the other required checks pass

#### Scenario: A major bump in an app
- **WHEN** Dependabot opens a major update in an app (`majors` true)
- **THEN** auto-merge is on; if the update breaks typecheck or tests, the PR stays open

#### Scenario: A major action update in `.github`
- **WHEN** Dependabot opens a grouped action update in `.github` whose biggest bump is a major
- **THEN** auto-merge stays off and the job summary says it waits for a person

#### Scenario: A PR not from Dependabot
- **WHEN** any other author opens a PR
- **THEN** the `automerge` job is skipped
