## Why

The four app repos (arami, aramiclaw, giveandtake, starlog) call the same shared workflows, but each `pr.yml` passes its own inputs, so they run different checks: only giveandtake and starlog validate OpenSpec and check generated stories, only giveandtake checks Supabase generated types, aramiclaw alone builds Storybook and has a repo-local `bridge` job. Nothing keeps the callers in step, so they drift further with each change. `ci.yml` also installs on Node 20 while the apps' dependencies need Node 24, which prints 65-135 `npm warn EBADENGINE` lines in every `ci / gate`.

## What Changes

- Every app runs the same PR checks, and its `pr.yml` and `e2e-check.yml` are byte-for-byte copies of `fixtures/callers/` (no per-app inputs). App-specific work lives behind standard `package.json` script names.
- Script contract, required in every app: `typecheck` (`tsc --noEmit && openspec validate --all --strict`), `stories:check` (generated stories current), `test:stories`, `test`, `lint`, `format:check`, and `src/shared/api/supabase/database.types.ts` generated from the local schema. Optional: `test:db` (tests that need the local Supabase, e.g. aramiclaw's bridge poller).
- `ci.yml` node preset: `node_version` default 20 → 24. `changeset-version.yml`: Node 22 → 24.
- `stories.yml`: `check_command` default `npm run stories:check`.
- `db.yml`: `types_path` default `src/shared/api/supabase/database.types.ts`; after `supabase test db`, runs `npm run test:db` when the script exists.
- New local workflow `callers-sync.yml` (like `hooks-sync.yml`): on a push to `main` that changes `fixtures/callers/pr.yml` or `e2e-check.yml`, overwrites them in each app and opens or updates one PR per repo on `chore/callers-sync`.
- The stories generator (`scripts/stories-gen.mjs`, today copied in giveandtake and starlog) moves into `@aramiworks/expo-config` as the `aramiworks-stories` bin; arami and aramiclaw adopt `*.states.tsx`.
- Each app adds the missing pieces: arami gets `openspec/`; arami, aramiclaw and starlog generate and commit `database.types.ts`; aramiclaw's `bridge` job becomes `test:db` and its Storybook build/parity moves into `test:stories` or `typecheck`.

## Impact

- Repos: arami-works/.github (this change, shared workflows, `callers-sync.yml`), arami-works/foundation (`aramiworks-stories`), the four apps.
- Required checks unchanged: `ci / gate`, `changeset / check`, `db / supabase`, `stories / vitest`, `ota / fingerprint`, `e2e / check`. aramiclaw drops `bridge`, so its ruleset's `extra_checks` loses `bridge`.
- Node 24 reaches every caller of `ci.yml` at `@v2` that does not set `node_version` (the four apps, design, foundation), on the next `v2` release.
- Out of scope: CD (`develop.yml`, `production.yml`, `cd.yml` Node version), the Main workflow, libraries' callers (design, foundation keep their own `pr.yml`), and deprecated-package warnings from transitive dependencies.
