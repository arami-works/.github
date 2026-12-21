## ADDED Requirements

### Requirement: Gitleaks scan
On pull requests, `ci.yml` SHALL scan the commits between the merge base and the head with a pinned, checksum-verified gitleaks and the shared `templates/gitleaks.toml` from `scripts_ref`, whatever `paths_ignore` skips, and fail `ci / gate` on any finding. A repo SHALL silence a finding only by its fingerprint in `.gitleaksignore`. Input `gitleaks: false` turns the step off.

#### Scenario: A PR adds a token
- **WHEN** a commit in the PR adds a GitHub token
- **THEN** the `Gitleaks` step fails with the redacted finding and `ci / gate` fails naming `gitleaks`

#### Scenario: Public values
- **WHEN** a PR changes a Figma file key, the Supabase CLI demo key or a `google-services.json`
- **THEN** the scan passes

#### Scenario: Docs-only PR
- **WHEN** every file the PR changes matches `paths_ignore`
- **THEN** no slot runs, the scan still runs, and the gate passes when it finds nothing
