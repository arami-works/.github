# ota-check Specification

## Purpose

A patch release reaches installs of the same major.minor over the air, and an OTA carries JavaScript only, so a pull request that changes the app's native side must add a minor changeset (INF-2475).

## Requirements

### Requirement: A native change needs a minor changeset

`ota-check.yml` SHALL fail a pull request whose app native fingerprint (`@expo/fingerprint` with the app's `fingerprint.config.js`) at head differs from the one at its merge base, unless the PR adds a `minor` or `major` changeset for the app's package. It SHALL list the sources that changed and say to add a minor changeset. `changeset-release/*` branches SHALL be exempt. When the app's Expo config does not load, the fingerprint SHALL fail instead of comparing without it.

#### Scenario: Patch with a native change

- **WHEN** a PR adds a config plugin to `app.json` and only a `patch` changeset
- **THEN** `ota / fingerprint` fails and names the changed source

#### Scenario: Minor with a native change

- **WHEN** the same PR adds a `minor` changeset for the app
- **THEN** `ota / fingerprint` passes without fingerprinting

#### Scenario: JavaScript-only patch

- **WHEN** a PR changes only screens and adds a `patch` changeset
- **THEN** the fingerprints match and `ota / fingerprint` passes

#### Scenario: Unchanged lockfile

- **WHEN** `package-lock.json` is the same at the merge base and at head
- **THEN** the dependencies are installed once and reused for both fingerprints

#### Scenario: Config does not load

- **WHEN** `app.json` lists a config plugin that is not installed
- **THEN** `ota / fingerprint` fails with "the Expo config did not load" instead of comparing two partial fingerprints
