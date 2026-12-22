# ota-rollback Specification

## Purpose

A Rollback button in each app's Actions takes a bad OTA off a channel in one press: it republishes the previous update of the same runtime, or rolls back to the embedded code, and never goes further back than one step without an explicit update group.

## Requirements

### Requirement: Rollback button
`ota-rollback.yml` SHALL, for each platform in `platforms`, undo the newest update on the EAS channel named by `environment`. It republishes the next older update group of the same platform and runtime version. When there is none, or that update is a roll-back-to-embedded, it rolls that runtime back to the embedded bundle.

#### Scenario: A previous update exists
- **WHEN** the newest android update on develop is `1.12.1+ccc` and the next older android update with runtime `1.12` is group `a2`
- **THEN** the button republishes group `a2` for android, with a message starting `rollback:`

#### Scenario: First update of its runtime
- **WHEN** the newest ios update has runtime `1.12` and no older ios update has runtime `1.12`
- **THEN** the button rolls runtime `1.12` back to the embedded bundle for ios

### Requirement: Double-press guard
The button SHALL stop and publish nothing when the newest update of a platform already is a rollback, meaning its message starts `rollback:` or it is a roll-back-to-embedded, unless `group` names the update group to republish.

#### Scenario: Pressed twice
- **WHEN** the newest android update's message is `rollback: 1.12.0+bbb (group a2)`
- **THEN** the run fails naming android and saying to pass `group`, and nothing is published

#### Scenario: Named group
- **WHEN** `group` names an older update group that holds the platform
- **THEN** that group is republished for the platform

### Requirement: All platforms or none
The button SHALL plan every platform before publishing anything. When any platform stops, nothing is published. With `dry_run`, it SHALL print the plans and publish nothing. The plans SHALL go to the job summary.

#### Scenario: One platform stops
- **WHEN** android has a target and ios stops
- **THEN** the run fails and neither platform is published

### Requirement: Stripped project
The button SHALL run `eas` from a temporary project holding only `name`, `slug`, `owner` and `extra.eas.projectId` from the app's `app.json`. It SHALL fail naming the field when one is missing. It SHALL refuse a channel that points at more than one branch (a rollout in progress).

#### Scenario: Missing project ID
- **WHEN** the app's `app.json` has no `extra.eas.projectId`
- **THEN** the run fails naming `extra.eas.projectId` before calling EAS
