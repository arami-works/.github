## MODIFIED Requirements

### Requirement: Identical app callers
Every app repo's `.github/workflows/pr.yml`, `.github/workflows/e2e-check.yml` and `.github/workflows/title.yml` SHALL be byte-for-byte copies of the files of the same name in `fixtures/callers/`, with no per-app inputs.

#### Scenario: Template changes
- **WHEN** a push to `main` changes `fixtures/callers/pr.yml`, `fixtures/callers/e2e-check.yml` or `fixtures/callers/title.yml`
- **THEN** `callers-sync.yml` opens or updates a PR on `chore/callers-sync` in each app that overwrites the file with the template

#### Scenario: App unchanged
- **WHEN** an app's callers already equal the template
- **THEN** `callers-sync.yml` opens no PR in that app

## ADDED Requirements

### Requirement: Conventional Commit PR titles
`title / check` SHALL fail a pull request whose title is not `type(scope)?!?: description` with a Conventional Commits type, and SHALL run again when the title is edited. `dependabot/*` branches are exempt.

#### Scenario: Title fixed
- **WHEN** a PR titled `Update stuff` is renamed to `fix(auth): keep the session`
- **THEN** `title / check` runs again and passes

### Requirement: Expo dependencies match the SDK
On a pull request that changes `package.json` or `package-lock.json` of an app depending on `expo`, `ci / gate` SHALL run `expo install --check` and fail when any dependency is off the version the SDK expects.

#### Scenario: Upstream patch release
- **WHEN** Expo publishes a patch and a PR changes no dependency file
- **THEN** `ci / gate` does not run `expo install --check`

### Requirement: Row level security on every table
`db / supabase` SHALL fail when any table in the `public` schema has row level security off, naming each table.

#### Scenario: New table without RLS
- **WHEN** a migration creates `public.items` without `enable row level security`
- **THEN** `db / supabase` fails with an error naming `public.items`
