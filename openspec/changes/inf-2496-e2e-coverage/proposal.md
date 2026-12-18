# INF-2496: e2e / check fails when a testID has no e2e flow

## Why

`e2e / check` only asks that a PR touching the app also touches the e2e suites. It cannot tell whether the suites reach what the app renders, so a screen can ship with no flow. INF-2491 added a coverage check as a Jest test in each app, but an app that drops the test file, or a new one that never adds it, is not checked. The shared check every app already calls is the one place that covers them all.

## What Changes

- `e2e-check.yml` gains the step `Every testID has an e2e flow`: every `testID` in `app/` and `src/` (not tests, stories, `*.states.*`, `__mocks__` or `src/storybook/`) must appear in `.maestro/` (iOS and Android) and in `e2e/web/` (web). Dynamic IDs (`row-${id}`) count by their fixed prefix.
- A `testID` a platform can't reach is listed in `e2e/uncovered.json` (`{"native": {"<id>": "<reason>"}, "web": {...}}`). An entry whose `testID` no longer exists fails, so the list only shrinks.
- The step runs on every PR (not only ones that change the app) and follows `native_paths`/`web_paths`: an empty one turns that platform's coverage off too.

## Capabilities

### Modified Capabilities

- `e2e-check`: also checks that the e2e suites reach every `testID`.

## Impact

- All app repos already pass: their `e2e/uncovered.json` lists today's gaps (INF-2487, INF-2488, INF-2489).
- Follow-up: the apps drop `scripts/e2e-coverage.test.ts` and `@aramiworks/expo-config` deprecates its `e2e-coverage` export, so the check has one copy.
