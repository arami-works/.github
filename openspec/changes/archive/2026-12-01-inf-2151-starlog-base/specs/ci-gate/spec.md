## ADDED Requirements

### Requirement: Migrations check
When `migration_paths` is set, `ci.yml` SHALL add a `migrations` step on pull requests that writes a risk report to the job summary and fails on an unmarked contract change or a contract migration without a minor changeset.

#### Scenario: Contract migration without minor changeset
- **WHEN** a PR adds a contract migration and only a patch changeset
- **THEN** `ci / gate` fails
