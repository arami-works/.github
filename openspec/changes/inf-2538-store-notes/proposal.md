## Why

Production submits each app to App Store Connect and the Play internal track with `eas submit` only, so "What's new" stays empty until Jace types it in each store. The changesets already say what changed, but they are written for developers ("Cover every branch in unit tests"), so CD cannot copy them as they are (INF-2538).

## What Changes

- A changeset that users should hear about adds a pair of lines after its summary, `store-en:` and `store-ko:`. Changesets copies them into `CHANGELOG.md` under the version.
- New `scripts/store_notes.py`. After each master `eas submit`, `cd_app.py` runs it per platform. It asks the store which version is live and gathers the store lines of every `CHANGELOG.md` section after it, up to this release. A release with none gets a default ("Bug fixes and improvements." / "버그 수정 및 개선 사항이 포함되어 있어요.").
  - **Play:** an edit that sets `releaseNotes` on the submit track's newest release for each listing language (Korean for `ko*`, English otherwise), then commits.
  - **App Store:** `whatsNew` on each localization of the version being prepared, created for X.Y.Z when there is none. It is skipped while the app has no live version (a first release has no "What's new"), and when another version number is being prepared.
  - Standard library only. The JWTs are signed with the `openssl` CLI (RS256 for Google, ES256 for Apple).
  - The step only warns on failure, since the binary is already submitted.
- `changeset-check.yml` lints the store lines of the PR's changesets: both languages present, after the summary, at most 500 characters each. New input `scripts_ref` (default `v2`).

## Capabilities

### Modified Capabilities

- `cd`: store notes after the master submit.
- `release-versioning`: store lines in changesets, checked on the PR.

## Impact

- `scripts/store_notes.py` and `scripts/test_store_notes.py` (new), `scripts/cd_app.py` and its tests, `.github/workflows/changeset-check.yml`, `CLAUDE.md`.
- No caller change: the apps pin `cd.yml@v2` and `changeset-check.yml@v2`.
- Writes to the stores use the keys CD already has: the Play service account at `submit.master.android.serviceAccountKeyPath`, and `EXPO_ASC_API_KEY_PATH`, `EXPO_ASC_KEY_ID` and `EXPO_ASC_ISSUER_ID`. iOS also needs `submit.master.ios.ascAppId` in `eas.json`.
- The App Store side can create an App Store version as a side effect. Jace still attaches the build and submits it for review.
