## Context

`eas submit` cannot set release notes. Android's submit profile takes only `track`, `releaseStatus`, `changesNotSentForReview` and `rollout`. iOS keeps `whatsNew` on the App Store version, not on the build. `eas metadata:push` could set it, but it pushes the whole store listing from a `store.config.json` the apps do not keep. So CD calls the two store APIs itself.

## Decisions

- **D1 Source: opt-in lines in changesets (Jace).** The summary stays developer-facing, and `store-en:` / `store-ko:` are the only text users see. They are reviewed in the PR, with nothing to write at release time.
- **D2 Both languages written by hand (Jace).** Starlog ships en and ko. There is no machine translation, so nothing unreviewed goes public.
- **D3 Read from `CHANGELOG.md`.** The Version PR deletes the changeset files, so CHANGELOG is the only place the lines survive. changelog-github indents them under the entry's bullet, and the parser accepts leading whitespace.
- **D4 Range from the store, not from git.** One store release can carry several CHANGELOG sections (1.10.1 and 1.10.2 waiting behind 1.10.0). The live version comes from the Play `production` track and from the newest App Store version that is `READY_FOR_SALE` or `READY_FOR_DISTRIBUTION`. Every section after it, up to this release, counts. When Play cannot say, only this version's section counts, with a warning.
- **D5 Non-fatal.** The binary is already submitted when the notes step runs. A notes failure warns and writes a summary line ("fill What's new by hand"), and the run stays green.
- **D6 Standard library plus `openssl`.** This matches the other CD scripts, which install nothing. ES256 needs the DER signature converted to raw `r||s`.
- **D7 App Store versions are touched only when it is safe.** The version being prepared under this number is used, or one is created when none is being prepared. Another number being prepared is left alone, since its build may not be this one. A first release is skipped, because Apple shows no "What's new" on version 1.
- **D8 Locales follow the listing.** Play fills every listing language and the App Store every localization: `ko*` gets Korean, the rest English, so no locale is left empty.

## Risks

- Play's 500-character cap: whole bullets are dropped to fit, with a warning. The lint keeps each line at 500 or fewer.
- Creating an App Store version is a write that Jace previously did by hand. It happens only on master with `store_submit`.
