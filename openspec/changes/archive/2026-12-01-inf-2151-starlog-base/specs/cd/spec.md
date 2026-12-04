## ADDED Requirements

### Requirement: Develop deploy guards
On `develop`, `plan` SHALL fail when no target is ticked, when the run is not on the default branch, or when the repo is in changesets pre mode.

#### Scenario: Nothing ticked
- **WHEN** the Develop button runs with every target unticked
- **THEN** `plan` fails and nothing deploys

#### Scenario: Pre mode
- **WHEN** `.changeset/pre.json` exists
- **THEN** `plan` fails asking to leave pre mode

### Requirement: Production deploys the latest stable tag
On `master` with an empty `tag`, `plan` SHALL resolve and deploy the newest stable `vX.Y.Z` tag.

#### Scenario: No tag input
- **WHEN** the Production button runs without `tag`
- **THEN** the newest stable release tag is deployed
