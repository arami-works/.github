## Context

`cd_app.py` ran, per platform: fingerprint both environments (R15), look up a finished build of the fingerprint, OTA only if one exists, `eas build --local`, Firebase / `eas submit`, then a non-fatal `eas upload --fingerprint`. The upload existed only so a later run's lookup could decide "OTA" versus "build". The Expo free plan counts each upload as a local build, so the decision broke once the monthly cap was hit, and callers with `eas_upload: false` never reached it.

## Decisions (Jace, 2026-12-13)

- **D1. Publish the OTA on every run.** Apps use `runtimeVersion: { policy: "fingerprint" }`, so EAS Update delivers an update only to installs with the same runtime version. An update for a changed native side reaches only the build this run makes. No lookup is needed to decide.
- **D2. Upload nothing to EAS.** Testers get builds through Firebase App Distribution and the stores; the OTA needs no build on record. This removes the quota dependency and the R15 check, which existed only to tell uploaded builds apart.
- **D3. Compatible `v2`.** `eas_upload` stays as an ignored input (and `--eas-upload` as an ignored flag) so existing callers keep working.

## Design

- Release part per platform: `ota` → `build <env>` → optional `build <env>-internal` / `<env>-apk` → Firebase → `submit` (master).
- e2e: copy the run's Android APK when there is one, else `eas build --local` of `e2e-<env>`.
- `run_platforms` takes no lookups; `modes` reports `OTA + build` for each release platform.

## Risks

- An OTA that fails (e.g. Doppler or EAS down) fails the platform before the build, as before.
- An update published for a runtime with no installs counts toward EAS Update usage; the free plan's update quota is far above the release rate.
