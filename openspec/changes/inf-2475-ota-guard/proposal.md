## Why

Apps now use the version's major.minor as the OTA runtime (INF-2473): a patch ships to the stores and as an OTA to every install of the same major.minor, while a minor or major ships through the stores only. An OTA carries JavaScript only, so a patch that changes the native side (a native module, a config plugin, native config) would reach installs that run the old native code and can crash them. Nothing caught that before (INF-2475).

## What Changes

- New reusable PR check `ota-check.yml` (`ota / fingerprint`): when the PR adds no minor or major changeset for the app, it compares the app's `@expo/fingerprint` at the merge base and at head and fails when they differ.
- `cd.yml` `plan`: with `app` ticked and a patch version X.Y.Z (Z > 0), the OTA guard compares the fingerprint of this release with the newest `vX.Y.*` tag below it and fails `plan` when they differ. It covers PRs without the check, such as dependency bots.
- `cd.yml` `plan` on master: an X.Y.0 app release adds a `Store release` notice to press Update policy once the stores approve it.
- New scripts `fingerprint.js` (writes an app's fingerprint with its sources) and `ota_guard.py` (changeset level, base tag, compare).
- Self-test: `fingerprint_stub` (dry runs) and the fixture `fixtures/expo-patch`.
- Caller template `pr.yml` gets job `ota`; starlog requires `ota / fingerprint`.

## Capabilities

### New Capabilities

- `ota-check`: the PR check that a native change comes with a minor changeset.

### Modified Capabilities

- `cd`: the OTA guard on patch releases and the store-release notice.

## Impact

- `scripts/fingerprint.js`, `scripts/ota_guard.py`, `scripts/test_ota_guard.py`, `scripts/cd_app.py` (comment), `.github/workflows/ota-check.yml`, `.github/workflows/cd.yml`, `.github/workflows/self.yml`, `fixtures/expo-patch/`, `fixtures/callers/pr.yml`, `secrets.manifest.toml`, `CLAUDE.md`.
- A patch release's `plan` installs the app's dependencies (twice when the lockfile changed since the last release), a few minutes on `ubuntu-latest`; `plan`'s timeout goes from 15 to 30 minutes.
- Each app adds the `ota` job to its `pr.yml` and `ota / fingerprint` to its `extra_checks` (starlog first, then aramiclaw, giveandtake and arami in INF-2477).
