## 1. Spec

- [x] 1.1 This change (proposal, design D1-D4, tasks, caller-templates delta); `openspec validate --all --strict`

## 2. Stories generator in @aramiworks/expo-config (foundation)

- [x] 2.1 Move `scripts/stories-gen.mjs` (starlog's copy; diff with giveandtake's first) into `packages/expo-config` as bin `aramiworks-stories` (`--check`), with tests
- [x] 2.2 Release `@aramiworks/expo-config` minor (0.9.0, foundation #75, #76)

## 3. Apps meet the contract (one PR per app, still passing explicit inputs)

- [x] 3.1 giveandtake (#236): `typecheck`, `stories:check` → `aramiworks-stories --check`, Supabase CLI default version (regenerate types), bump expo-config
- [x] 3.2 starlog (#388): `typecheck`, `stories:check` → bin, generate and commit `database.types.ts`, bump expo-config
- [x] 3.3 aramiclaw (#233; ruleset drops `bridge`, .github #370): `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, `bridge` job → `test:db`, Storybook build/parity into the contract scripts, drop `bridge` from `extra_checks`
- [x] 3.4 arami (#48): `openspec/` init, `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, bump expo-config

- [x] 3.5 expo-app-template: the same contract, so every new app starts on it (added mid-plan): expo-app-template#28 (empty taxonomy and figma.json, no Figma frame needed)

## 4. Shared defaults (this repo)

- [x] 4.0 `ota / fingerprint` ignores package.json `scripts` (#362, 2.18.1); the foundation fingerprint preset skips them (#78)

- [x] 4.1 `ci.yml` `node_version` default 24; `changeset-version.yml` Node 24
- [x] 4.2 `stories.yml` `check_command` default `npm run stories:check`
- [x] 4.3 `db.yml` runs `npm run test:db` when the script exists, with Realtime on and the instance's keys; self-test `db` on `fixtures/db`
- [x] 4.3a `db.yml` `types_path` default `src/shared/api/supabase/database.types.ts`; `fixtures/db` commits its types
- [x] 4.4 `fixtures/callers/pr.yml` with no per-app inputs (test in `test_sync_callers.py`); self-test `db` covers the `types_path` default
- [x] 4.5 `callers-sync.yml` + `scripts/sync_callers.py` with tests; CLAUDE.md rows; arami added to `hooks-sync.yml`
- [x] 4.6 Check each app and design/foundation against the branch, then release `v2`: v2 = 2.21.0

## 5. Rollout

- [x] 5.1 `callers-sync` PRs in the four apps (identical `pr.yml`, `e2e-check.yml`) merged, and expo-app-template#27
- [x] 5.2 Archive this change
