## 1. Shared workflows (this repo)

- [x] 1.1 `ci.yml`: `expo-deps` slot on Expo PRs that change dependencies (D1)
- [x] 1.2 `db.yml`: `Row level security` step (D3)
- [x] 1.3 `pr-title.yml` + `fixtures/callers/title.yml`; self-test `title-good`, `title-bad` (D2)
- [x] 1.4 `sync_callers.py` and `callers-sync.yml` carry `title.yml`; tests
- [x] 1.5 `secrets.manifest.toml`: `title / check` for the apps and the template; the template gets the apps' checks
- [x] 1.6 Release `v2`

## 2. Rollout

- [x] 2.1 callers-sync PRs (`title.yml`) merged in every app and the template
- [x] 2.2 `apply-rulesets.py` for arami, aramiclaw, giveandtake, starlog, expo-app-template
- [x] 2.3 Archive this change
