# caller-templates Specification

## Purpose

The four caller workflows (PR, Main, Develop, Production) that every repo copies from fixtures/callers/.

## Requirements

### Requirement: Four caller workflows
`fixtures/callers/` SHALL provide `pr.yml` (jobs `ci`, `changeset`, `decisions`), `main.yml` (`version`, `wiki`), `develop.yml` (`ci`, `cd`) and `production.yml` (`cd`), each calling the shared workflows at the current major tag.

#### Scenario: New repo
- **WHEN** a repo copies `pr.yml`
- **THEN** its PRs report `ci / gate` and `changeset / check`

### Requirement: Identical app callers
Every app repo's `.github/workflows/pr.yml` and `.github/workflows/e2e-check.yml` SHALL be byte-for-byte copies of `fixtures/callers/pr.yml` and `fixtures/callers/e2e-check.yml`, with no per-app inputs.

#### Scenario: Template changes
- **WHEN** a push to `main` changes `fixtures/callers/pr.yml` or `fixtures/callers/e2e-check.yml`
- **THEN** `callers-sync.yml` opens or updates a PR on `chore/callers-sync` in each app that overwrites the file with the template

#### Scenario: App unchanged
- **WHEN** an app's callers already equal the template
- **THEN** `callers-sync.yml` opens no PR in that app

### Requirement: App script contract
Every app SHALL define the `package.json` scripts `lint`, `typecheck` (TypeScript and `openspec validate --all --strict`), `test`, `format:check`, `stories:check` and `test:stories`, and SHALL commit `src/shared/api/supabase/database.types.ts` generated from its local schema. An app MAY define `test:db` for tests that need the local Supabase.

#### Scenario: Missing script
- **WHEN** an app has no `stories:check` script
- **THEN** `stories / vitest` fails

#### Scenario: Database tests
- **WHEN** an app defines `test:db`
- **THEN** `db / supabase` runs it after `supabase test db`, against the same local Supabase

### Requirement: Node 24 in CI
`ci.yml` SHALL default `node_version` to 24, and `changeset-version.yml` SHALL run on Node 24.

#### Scenario: Caller sets no version
- **WHEN** a repo calls `ci.yml` without `node_version`
- **THEN** the install and every slot run on Node 24
