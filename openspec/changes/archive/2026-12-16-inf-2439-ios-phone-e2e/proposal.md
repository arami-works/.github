## Why

iOS e2e fails on the Studio's simulators: the iOS 26.4 simulator's XCTest driver dies at launch (Mach error -308), and the retry on a fresh simulator dies the same way. A real iPhone (iPhone 12 mini, UDID 00008101-000275800A51001E) is plugged into the Studio and is already in the ad hoc profile the apps' Firebase builds are signed with. Android already prefers a real phone (INF-2421). Jace wants e2e to test on a plugged-in phone first, using the build testers get from Firebase, and to boot a simulator or emulator only when no phone is plugged in (INF-2439).

## What Changes

- `cd.yml`: when the app job builds an installable iOS IPA for Firebase and e2e runs, it also uploads that IPA as artifact `e2e-app-ios-device`.
- `e2e-maestro.yml` iOS job: before booting a simulator, it looks for a plugged-in iPhone (`xcrun devicectl`) whose UDID is in the IPA's provisioning profile. With one, it waits for that phone's lock, installs the IPA and runs the suite with **maestro-runner** (pinned), since Maestro cannot drive a real iPhone. With none, the simulator path runs unchanged.
- Both native jobs: a phone that another job holds is **waited for** (up to `timeout-minutes`), not skipped. The emulator or simulator boots only when no usable phone is plugged in.
- starlog, giveandtake, arami and aramiclaw already send an installable IPA to Firebase on develop and production, so no caller changes.

## Capabilities

### Modified Capabilities

- `e2e-maestro`: iOS prefers a real iPhone; Android and iOS wait for a busy phone.
- `cd`: the Firebase IPA is handed to e2e.

## Impact

- `.github/workflows/e2e-maestro.yml`, `.github/workflows/cd.yml`, `scripts/cd_app.py` and tests, `CLAUDE.md`, `openspec/specs/e2e-maestro`, `openspec/specs/cd`.
- A run that only ticks `e2e` (no `app`) builds no Firebase IPA, so iOS runs on the simulator.
- Runs queue behind each other on the phone; a busy phone adds wait time instead of a simulator.
