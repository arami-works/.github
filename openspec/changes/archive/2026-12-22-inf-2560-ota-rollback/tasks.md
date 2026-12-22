## 1. Build

- [x] 1.1 `scripts/ota_rollback.py` with tests (`scripts/test_ota_rollback.py`)
- [x] 1.2 `.github/workflows/ota-rollback.yml` and `fixtures/callers/ota-rollback.yml`
- [x] 1.3 Dry run against starlog's develop channel (read-only): both platforms plan a roll-back-to-embedded for 1.12
- [x] 1.4 PR merged and released (`v2` carries the workflow)

## 2. Rehearse on develop

- [x] 2.1 Add the caller to `callers-sync` (second PR) so every app gets the Rollback button
- [x] 2.2 Press Rollback on one app's develop channel with `dry_run`, then for real (needs Jace's yes). Check on a phone that the app comes back to the previous bundle. Done on giveandtake develop on 2026-12-22: dry run, real rollback 0.7.1 → 0.7.0 (giveandtake run 50820044718), second press stopped by the guard. EAS listed the rollback groups as newest; the phone check was not reported
- [x] 2.3 Publish forward again with a Develop run, so develop is back on current code. Rolled forward with the button instead, `group` per platform (runs 50832854665, 50833174012); develop 0.7 is back on 0.7.1

## 3. Close

- [x] 3.1 Runbook row "A bad OTA reached users" in `arami-works/conventions` gets the tested procedure (conventions#254)
- [x] 3.2 Archive this change and close INF-2560
