## Context

The iOS job boots a throwaway simulator, installs the simulator build `e2e-app-ios` and runs `maestro test`. On 2026-12-15 every starlog iOS run and giveandtake's first attempt failed because xcodebuild could not launch Maestro's XCTest runner on the simulator (Mach error -308). Maestro's README: "Physical iOS devices are not yet supported."

A spike on 2026-12-15 ran maestro-runner 1.1.31 (`devicelab-dev/maestro-runner`, Apache-2.0) with `--team-id GN753HPX64 --device 00008101-000275800A51001E --app-file develop.ipa` on starlog's develop Firebase IPA: it signed its agent through Xcode's account, installed the IPA and passed a launch flow. `maestro-runner doctor` found the team's signing certificate on the Studio.

## Decisions (Jace, 2026-12-15)

- **D1. Phone first, simulator or emulator only when none is plugged in.**
- **D2. A busy phone is waited for, not skipped** (both platforms). Supersedes INF-2421's "busy → emulator".
- **D3. Test the Firebase build.** The IPA the run sends to Firebase is the one e2e installs on the phone; no extra build on develop.
- **D4. maestro-runner on the iPhone (ai, no alternative).** Official Maestro cannot drive a real iPhone. Pinned to 1.1.31, sha256-checked, telemetry off (`MAESTRO_RUNNER_NO_TELEMETRY=1`). Android phones and simulators keep Maestro 2.12.1.
- **D5. Eligibility (ai).** A phone counts only when `devicectl` reports it connected with Developer Mode on and its UDID is in the IPA's `embedded.mobileprovision` `ProvisionedDevices`; otherwise the job logs why and uses the simulator.
- **D6. No uninstall on iOS (ai).** The flows reset state with `launchApp clearState`; installing the same app over the tester's copy keeps it usable. Android keeps INF-2421's uninstall, since its e2e APK may carry another signing key.

## Design

- **cd_app.py:** when `--e2e` covers ios and the release part built an installable IPA (`<env>` when not store-signed, else `<env>-internal`), copy it to `<out>/ios/e2e-device/app.ipa`. `cd.yml` uploads that directory as `e2e-app-ios-device` (retry once, like `e2e-app-ios`).
- **e2e-maestro.yml iOS job** (`ios-prefer-real-device`, default `true`, only with `app-artifact`):
  1. `Pick iOS device`: download `<app-artifact>-ios-device` (missing artifact → simulator). Read the IPA's provisioned UDIDs; list `devicectl` devices; for each eligible one, take lock `~/Library/Caches/cheunjm-phone-lock/<udid>.lock` (mkdir; stale after `timeout-minutes`+15 min), waiting and retrying every 30 s while it is held. Export `E2E_DEVICE=<udid>`, `E2E_REAL_DEVICE=1`, `E2E_PHONE_LOCK`, `MAESTRO_APP_ID` from the IPA's `Info.plist`.
  2. Simulator boot, simulator install and the simulator retry are skipped when `E2E_REAL_DEVICE=1`.
  3. `Install maestro-runner` into `$RUNNER_TOOL_CACHE/maestro-runner/<version>`.
  4. Suite: the default test command becomes `maestro-runner --platform ios --team-id <apple-team-id> --device <udid> --app-file <ipa> test <flows-path> --output <artifact-path>` (with `--include-tags`), JUnit at `<artifact-path>/report.xml`. One retry on failure, same phone. A caller `test-command` gets `E2E_REAL_DEVICE` and `E2E_RUNNER=maestro-runner` and runs as is.
  5. `Release phone` (always) removes the lock.
- **Android:** `Pick Android device` waits for a locked phone instead of skipping it; unauthorized or offline phones are still skipped.
- New input `apple-team-id` (default `GN753HPX64`).

## Risks

- maestro-runner is third-party; its YAML support may differ from Maestro's in edge commands. Mitigation: run both apps' full suites on the phone before merge; a flow that fails only on the phone is fixed in the flow or reported.
- The phone must stay unlocked and charged; a passcode prompt blocks every run. The job fails with maestro-runner's message rather than silently falling back.
- A device added to the team after a build was signed is not in that build's profile (D5 falls back).
