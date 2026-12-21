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
Every app repo's `.github/workflows/pr.yml`, `.github/workflows/e2e-check.yml` and `.github/workflows/title.yml` SHALL be byte-for-byte copies of the files of the same name in `fixtures/callers/`, with no per-app inputs.

#### Scenario: Template changes
- **WHEN** a push to `main` changes `fixtures/callers/pr.yml`, `fixtures/callers/e2e-check.yml` or `fixtures/callers/title.yml`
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

### Requirement: Conventional Commit PR titles
`title / check` SHALL fail a pull request whose title is not `type(scope)?!?: description` with a Conventional Commits type, and SHALL run again when the title is edited. `dependabot/*` branches are exempt.

#### Scenario: Title fixed
- **WHEN** a PR titled `Update stuff` is renamed to `fix(auth): keep the session`
- **THEN** `title / check` runs again and passes

### Requirement: Expo dependencies match the SDK
On a pull request that changes the dependency maps of `package.json` or the locked packages of `package-lock.json` of an app depending on `expo`, `ci / gate` SHALL run `expo install --check` and fail when any dependency is off the major or minor version the SDK expects; a package off only by a patch SHALL be a warning (INF-2571).

#### Scenario: Upstream patch release
- **WHEN** Expo publishes a patch and a PR changes no dependency file
- **THEN** `ci / gate` does not run `expo install --check`

#### Scenario: Version PR
- **WHEN** a PR changes only the `version` fields of `package.json` and `package-lock.json`
- **THEN** the `expo-deps` slot passes without running `expo install --check`

#### Scenario: Patch drift
- **WHEN** a PR adds a dependency and `expo@57.0.33` is installed where Expo expects `~57.0.34`
- **THEN** `ci / gate` passes with a warning naming `expo`

#### Scenario: Minor drift
- **WHEN** a PR leaves `react-native-reanimated@4.1.0` where Expo expects `~4.2.1`
- **THEN** `ci / gate` fails naming the package

### Requirement: Row level security on every table
`db / supabase` SHALL fail when any table in the `public` schema has row level security off, naming each table.

#### Scenario: New table without RLS
- **WHEN** a migration creates `public.items` without `enable row level security`
- **THEN** `db / supabase` fails with an error naming `public.items`
