## 1. Build

- [x] 1.1 `scripts/ota_rollback.py` with tests (`scripts/test_ota_rollback.py`)
- [x] 1.2 `.github/workflows/ota-rollback.yml` and `fixtures/callers/ota-rollback.yml`
- [x] 1.3 Dry run against starlog's develop channel (read-only): both platforms plan a roll-back-to-embedded for 1.12
- [ ] 1.4 PR merged and released (`v2` carries the workflow)

## 2. Rehearse on develop

- [ ] 2.1 Add the caller to `callers-sync` (second PR) so every app gets the Rollback button
- [ ] 2.2 Press Rollback on one app's develop channel with `dry_run`, then for real (needs Jace's yes). Check on a phone that the app comes back to the previous bundle
- [ ] 2.3 Publish forward again with a Develop run, so develop is back on current code

## 3. Close

- [ ] 3.1 Runbook row "A bad OTA reached users" in `arami-works/conventions` gets the tested procedure
- [ ] 3.2 Archive this change and close INF-2560
