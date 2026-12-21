## Why

e2e failures cost the most where they are found latest. On 2026-12-20 giveandtake's `Develop` failed six times in a row at `cd / e2e / ios`. Each run built the app, ran the whole suite, failed on a deterministic `Element not found: id="settings-sign-out"`, then ran the whole suite again on the same iPhone and failed the same way. (All four apps already run native e2e on the Studio's phones; the simulator and emulator paths are an unused fallback.)

On the PR side, `e2e / check` fails any app change that does not touch both `.maestro/` and `e2e/web/`, unless the body carries an `e2e: none — <reason>` line. Nothing verifies that reason. The rule blocked starlog #383 (analytics wiring) and giveandtake INF-2520, and it would not have caught the giveandtake break: in run 50537516062 web and Android passed and only iOS failed.

The aim is for a CD e2e failure to be cheap, not to move native e2e onto every PR. The Studio has two heavy-job slots and one phone per platform, shared by four apps.

## What Changes

- **BREAKING** `e2e-check.yml`: removes the rule that an app change must touch the flows, and the PR-body waiver. `source_paths` and `ignore_paths` stay as inputs but are ignored. The `testID` coverage check stays as it is.
- `fixtures/callers/e2e-check.yml`: no longer listens to `edited`. The PR template drops the waiver hint.
- **BREAKING** `e2e-maestro.yml`: native e2e runs only on real phones. The iOS simulator, the macOS Android emulator and the Linux KVM emulator paths are removed. `android-prefer-real-device` and `ios-prefer-real-device` are ignored, with a warning.
- `e2e-maestro.yml`: when no phone is usable, the job waits only while another run holds the phone. A phone that is missing, unauthorized, locked, not in Developer Mode or not in the IPA's profile fails the job at once, with the reason.
- `e2e-maestro.yml`: a suite is retried once only after an infra error (driver start, install, disconnect, adb or maestro-runner error). An assertion failure (`Element not found`, `Assertion is false`, an `extendedWaitUntil` timeout) fails at once.
- `e2e-maestro.yml`: flows tagged `smoke` run first. The rest of the suite runs only if they pass.
- `cd.yml` / `scripts/cd_app.py`: when e2e covers iOS, every run uploads `e2e-app-ios-device` (the `<env>` build when it is not store-signed, else `<env>-internal`), or fails the build naming the missing profile.

## Impact

- Workflows: `e2e-check.yml`, `e2e-maestro.yml`, `cd.yml`; scripts `cd_app.py`, plus a new classifier for suite failures; their tests.
- Specs: `e2e-check`, `e2e-maestro`, `cd`.
- Apps: each tags its sign-in, tabs and sign-out flows `smoke` and has an iOS profile that builds an iPhone-installable IPA. A missing phone now fails a deploy instead of falling back.
- Out of scope: a self-fixing agent loop, web Playwright on PRs, phone e2e on PRs (possible later behind a label), and the giveandtake iOS bug itself.
