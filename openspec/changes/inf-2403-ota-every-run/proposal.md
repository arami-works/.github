## Why

The app step sends an OTA update only when `eas build:list --fingerprint-hash` finds a finished build of the fingerprint, and a build is on record only after `eas upload`. On the Expo free plan `eas upload` counts as a local build. Once the account runs out of those (the aramiworks account did, until 2027-01-01), every upload fails, the lookup finds nothing, and no app gets an OTA. aramiclaw, starlog and giveandtake already turned uploads off (`eas_upload: false`), so they never get an OTA either (INF-2403).

## What Changes

- Every app run publishes the OTA (`eas update`) first, then builds. The apps use the fingerprint runtime version, so an update reaches only installs whose native side matches; when none match it reaches nobody.
- No `eas upload`, no `eas build:list` lookup, no `eas fingerprint:generate`, and no develop/master fingerprint check (R15 existed only because uploaded builds carry no environment).
- e2e copies an APK this run built, else builds profile `e2e-<env>`; it no longer downloads a stored test build.
- `eas_upload` is kept for old callers, deprecated and ignored. The `modes` output is `OTA + build` for each release platform.

## Capabilities

### Modified Capabilities

- `cd`: the app step publishes the OTA on every run and uploads no build to EAS.

## Impact

- `scripts/cd_app.py`, `scripts/test_cd_app.py`, `.github/workflows/cd.yml`, `fixtures/callers/develop.yml`, `CLAUDE.md`.
- Each app run makes one EAS Update per platform, including runs whose native side changed. That is harmless: the update's runtime version matches only the new build.
- An e2e-only run (`app` unticked) now always builds `e2e-<env>` locally instead of reusing an uploaded one.
- Callers need no change; `v2` moves forward after merge.
