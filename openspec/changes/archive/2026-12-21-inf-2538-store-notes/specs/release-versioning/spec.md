## ADDED Requirements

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
