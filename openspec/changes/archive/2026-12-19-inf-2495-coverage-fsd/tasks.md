# Tasks: INF-2495

## 0. Spec
- [x] 0.1 This change merged (https://github.com/arami-works/.github/pull/339)

## 1. Targets first
- [x] 1.1 conventions (https://github.com/arami-works/conventions/pull/240, router root pin https://github.com/arami-works/conventions/pull/242): FSD layout, import rules, coverage gate and exclusions in `mobile-app-default-stack.md`
- [x] 1.2 foundation: `@aramiworks/expo-config` opt-in coverage gate and Steiger preset (https://github.com/arami-works/foundation/pull/59), released as 0.6.0
- [x] 1.4 expo-app-template: FSD layout, Steiger in `lint`, `coverage: true`, Codecov in `PR`, router root pin (https://github.com/arami-works/expo-app-template/pull/19)
- [ ] 1.3 `.github`: `CODECOV_TOKEN` repos += arami, aramiclaw, giveandtake, starlog; `sync-secrets.py` — moved to INF-2504 (waits on Jace's Codecov token)

## 2. Apps, in parallel (one agent team, branch and PR each)
Coverage (lines / functions / branches), before → after:
- arami 5/7/16 → 100/100/100 (https://github.com/arami-works/arami/pull/39, Codecov https://github.com/arami-works/arami/pull/40)
- starlog 50/41/43 → 100/100/98 (https://github.com/arami-works/starlog/pull/369, Codecov https://github.com/arami-works/starlog/pull/371)
- giveandtake 89/85/85 → 100/100/94 (https://github.com/arami-works/giveandtake/pull/219, Codecov https://github.com/arami-works/giveandtake/pull/220)
- aramiclaw 49/45/48 → 100/100/95 (https://github.com/arami-works/aramiclaw/pull/225, Codecov https://github.com/arami-works/aramiclaw/pull/226)

- [x] 2.x.1 Install deps; baseline coverage recorded; locally failing tests fixed
- [x] 2.x.2 FSD move, Steiger clean, existing tests green; routes pinned to `app/` (`["expo-router", { "root": "./app" }]`), so each app's changeset is minor
- [x] 2.x.3 Tests until 100/100/90; unreachable branches removed, not tested
- [x] 2.x.4 `createJestConfig(__dirname, { coverage: true })`, `steiger.config.mjs`; `PR` workflow `codecov: true`, `codecov_directory: coverage`
- [x] 2.x.5 Local web e2e (Playwright) passed in each app; PR CI green. Native Maestro not run locally (Studio load)
- [ ] 2.x.6 Develop deploy with native e2e — moved to INF-2504 (on Jace's yes)

## 3. Close
- [x] 3.1 Archive this change, sync specs; close INF-2495. Preset gaps found on the way (fingerprint scripts skip, `.otf`/css mapping, safe-area mock, Node 20 WebSocket stub, Storybook FSD settings) are INF-2502
