# Tasks: INF-2495

## 0. Spec
- [ ] 0.1 This change merged (docs PR, empty changeset)

## 1. Targets first
- [ ] 1.1 conventions (https://github.com/arami-works/conventions/pull/240): FSD layout, import rules, coverage gate and exclusions in `mobile-app-default-stack.md`
- [ ] 1.2 foundation: `@aramiworks/expo-config` opt-in coverage gate and Steiger preset (https://github.com/arami-works/foundation/pull/59), released
- [ ] 1.4 expo-app-template: FSD layout, Steiger in `lint`, `coverage: true`, Codecov in `PR`
- [ ] 1.3 `.github`: `CODECOV_TOKEN` repos += arami, aramiclaw, giveandtake, starlog; `sync-secrets.py`; Codecov app installed on those repos (Jace, if not already)

## 2. Apps, in parallel (one agent team, branch and PR each)
For each of starlog, arami, aramiclaw, giveandtake:
- [ ] 2.x.1 Install deps; baseline coverage recorded in the PR body; fix locally failing tests
- [ ] 2.x.2 FSD move (files only, path alias `@/`), Steiger clean, existing tests green, app boots (`expo start` smoke)
- [ ] 2.x.3 Tests until 100/100/90; unreachable branches removed, not tested
- [ ] 2.x.4 `createJestConfig(__dirname, { coverage: true })`, `steiger.config.mjs`; `PR` workflow `codecov: true`, `codecov_directory: coverage`
- [ ] 2.x.5 Local e2e (`e2e: passed locally (...)`), PR ready, CI green, Codecov report visible
- [ ] 2.x.6 Merged; develop deploy on Jace's yes

## 3. Close
- [ ] 3.1 Archive this change, sync specs; close INF-2495
