## 1. Shared pipeline (arami-works/.github)

- [x] 1.1 `cd_app.py`: copy the installable Firebase IPA to `<out>/ios/e2e-device/app.ipa` when e2e covers ios; tests in `test_cd_app.py`
- [x] 1.2 `cd.yml`: upload `e2e-app-ios-device` (retry once)
- [x] 1.3 `e2e-maestro.yml`: inputs `ios-prefer-real-device`, `apple-team-id`, `maestro-runner-version`; `Pick iOS device` with profile check and waiting lock; skip simulator steps on a phone; install maestro-runner (sha256, telemetry off); default test command and retry on the phone; `Release phone`
- [x] 1.4 `e2e-maestro.yml` Android: wait for a locked phone instead of skipping
- [x] 1.5 `CLAUDE.md`; actionlint and script tests pass (main specs sync at archive)
- [x] 1.6 Local check: starlog and giveandtake full suites on the iPhone with maestro-runner and the develop IPAs

## 2. Callers

- [x] 2.1 giveandtake `production.yml`: `firebase_groups` (already `master` on main; no change)
- [x] 2.2 Dropped: iOS e2e runs on the iPhone, where the alert taps fine; a coordinate tap on the simulator fallback was too fragile to keep (was: starlog `confirm-open-link.yaml`, giveandtake `sign-in.yaml`: coordinate tap fallback for the "Open in app?" alert on simulators)

## 3. Rollout

- [x] 3.1 Merge, move `v2`; Develop with e2e on starlog runs iOS on the iPhone, giveandtake too
- [x] 3.2 Close INF-2439
