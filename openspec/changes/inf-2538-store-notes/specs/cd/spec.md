## ADDED Requirements

### Requirement: Store notes after the master submit
After each `eas submit` on master, the app job SHALL fill the store's "What's new" from the `store-en`/`store-ko` lines of every `CHANGELOG.md` section after the version live in that store, up to the released version, and SHALL use the default text for a language with no lines. A failure SHALL only warn.

#### Scenario: Play release with store lines
- **WHEN** Production submits 1.10.2 to the Play internal track, 1.10.0 is live on production, and 1.10.1 and 1.10.2 carry store lines
- **THEN** the internal release with the newest versionCode gets release notes for each listing language, Korean for `ko*` and English for the rest, with the lines of 1.10.1 and 1.10.2 as bullets

#### Scenario: No store lines
- **WHEN** no section in the range has store lines
- **THEN** the notes are "Bug fixes and improvements." and "버그 수정 및 개선 사항이 포함되어 있어요."

#### Scenario: First App Store release
- **WHEN** the app has no live App Store version
- **THEN** the iOS notes are skipped with a note, and the run stays green

#### Scenario: Another version being prepared
- **WHEN** App Store Connect has version 1.10.0 being prepared and Production submits 1.10.2
- **THEN** nothing is changed on App Store Connect and the summary says why

#### Scenario: Store API fails
- **WHEN** a store call fails
- **THEN** the step warns, the summary says to fill "What's new" by hand, and the platform does not fail
