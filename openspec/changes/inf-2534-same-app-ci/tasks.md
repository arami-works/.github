## 1. Spec

- [x] 1.1 This change (proposal, design D1-D4, tasks, caller-templates delta); `openspec validate --all --strict`

## 2. Stories generator in @aramiworks/expo-config (foundation)

- [x] 2.1 Move `scripts/stories-gen.mjs` (starlog's copy; diff with giveandtake's first) into `packages/expo-config` as bin `aramiworks-stories` (`--check`), with tests
- [x] 2.2 Release `@aramiworks/expo-config` minor (0.9.0, foundation #75, #76)

## 3. Apps meet the contract (one PR per app, still passing explicit inputs)

- [x] 3.1 giveandtake (#236): `typecheck`, `stories:check` → `aramiworks-stories --check`, Supabase CLI default version (regenerate types), bump expo-config
- [x] 3.2 starlog (#388): `typecheck`, `stories:check` → bin, generate and commit `database.types.ts`, bump expo-config
- [ ] 3.3 aramiclaw (needs 4.3's `test:db`): `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, `bridge` job → `test:db`, Storybook build/parity into the contract scripts, drop `bridge` from `extra_checks`
- [ ] 3.4 arami: `openspec/` init, `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, bump expo-config

## 4. Shared defaults (this repo)

- [x] 4.0 `ota / fingerprint` ignores package.json `scripts` (#362, 2.18.1); the foundation fingerprint preset skips them (#78)

- [x] 4.1 `ci.yml` `node_version` default 24; `changeset-version.yml` Node 24
- [ ] 4.2 `stories.yml` `check_command` default `npm run stories:check` (after 3.3 and 3.4: aramiclaw and arami have no `stories:check` yet)
- [x] 4.3 `db.yml` runs `npm run test:db` when the script exists, with Realtime on and the instance's keys; self-test `db` on `fixtures/db`
- [ ] 4.3a `db.yml` `types_path` default `src/shared/api/supabase/database.types.ts` (after 3.3 and 3.4)
- [ ] 4.4 `fixtures/callers/pr.yml` with no per-app inputs; self-test (`self.yml`) covers the new defaults
- [ ] 4.5 `callers-sync.yml` + `scripts/sync_callers.py` with tests; CLAUDE.md rows
- [ ] 4.6 Check each app and design/foundation against the branch, then release `v2`

## 5. Rollout

- [ ] 5.1 `callers-sync` PRs in the four apps (identical `pr.yml`, `e2e-check.yml`) merged
- [ ] 5.2 Archive this change
