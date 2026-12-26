## ADDED Requirements

### Requirement: Licence allow-list

On a node-preset pull request that changes `package-lock.json`, `ci / gate` SHALL run a `licenses`
slot that fails unless every production package in the lockfile carries a licence on the
allow-list in `scripts/licenses.py`, naming each package that does not. `@aramiworks/*` packages
SHALL be exempt, and `licenses: false` SHALL turn the slot off.

#### Scenario: A dependency under a new licence

- **WHEN** a PR adds a production dependency licensed `AGPL-3.0`
- **THEN** `ci / gate` fails, naming the package, its version and its licence

#### Scenario: A choice of licences

- **WHEN** a package's licence is `(BSD-3-Clause OR GPL-2.0)`
- **THEN** it passes, since one side is allowed

#### Scenario: No lockfile change

- **WHEN** a PR does not change `package-lock.json`
- **THEN** the slot does not run
