## Why

foundation's Release run 51753323275 went red with E409 "Cannot publish over previously staged
version 0.1.1" on `@aramiworks/monitoring`, though npm made 0.1.1 live at 08:15:31, 80 s after the
run failed at 08:14:11. The release happened, but the run failed, emailed Jace, and never created
the version's git tag or GitHub release (CI idea #7, option B).

## What Changes

- New `scripts/publish_guard.py` wraps the publish command in `changeset-version.yml`. When every
  package `changeset publish` lists as failed failed with a version npm already holds (E409,
  "previously staged" or "previously published"), it waits up to 10 minutes for npm
  (`--prefer-online`) to show each version built from the commit being released (its `gitHead`),
  creates the skipped git tag and records it in
  `CHANGESETS_OUTPUT`, so `changesets/action` pushes the tag and creates the release, and passes
  with a warning.
- Any other failure, a version npm never shows, or one npm built from another commit keeps the run
  red.

## Impact

- `changeset-version.yml` (every repo that passes `publish`: foundation, design).
- No caller change; the guard ships in the same `v2` release as the workflow.
