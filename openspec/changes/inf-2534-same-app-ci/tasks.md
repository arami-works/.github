## 1. Spec

- [x] 1.1 This change (proposal, design D1-D4, tasks, caller-templates delta); `openspec validate --all --strict`

## 2. Stories generator in @aramiworks/expo-config (foundation)

- [ ] 2.1 Move `scripts/stories-gen.mjs` (starlog's copy; diff with giveandtake's first) into `packages/expo-config` as bin `aramiworks-stories` (`--check`), with tests
- [ ] 2.2 Release `@aramiworks/expo-config` minor

## 3. Apps meet the contract (one PR per app, still passing explicit inputs)

- [ ] 3.1 giveandtake: `typecheck`, `stories:check` → `aramiworks-stories --check`, Supabase CLI default version (regenerate types), bump expo-config
- [ ] 3.2 starlog: `typecheck`, `stories:check` → bin, generate and commit `database.types.ts`, bump expo-config
- [ ] 3.3 aramiclaw: `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, `bridge` job → `test:db`, Storybook build/parity into the contract scripts, drop `bridge` from `extra_checks`
- [ ] 3.4 arami: `openspec/` init, `typecheck` (with openspec), `*.states.tsx` + generated stories, `database.types.ts`, bump expo-config

## 4. Shared defaults (this repo)

- [ ] 4.1 `ci.yml` `node_version` default 24; `changeset-version.yml` Node 24
- [ ] 4.2 `stories.yml` `check_command` default `npm run stories:check`
- [ ] 4.3 `db.yml` `types_path` default `src/shared/api/supabase/database.types.ts`; `npm run test:db` when the script exists
- [ ] 4.4 `fixtures/callers/pr.yml` with no per-app inputs; self-test (`self.yml`) covers the new defaults
- [ ] 4.5 `callers-sync.yml` + `scripts/sync_callers.py` with tests; CLAUDE.md rows
- [ ] 4.6 Check each app and design/foundation against the branch, then release `v2`

## 5. Rollout

- [ ] 5.1 `callers-sync` PRs in the four apps (identical `pr.yml`, `e2e-check.yml`) merged
- [ ] 5.2 Archive this change
