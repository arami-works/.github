## ADDED Requirements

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
