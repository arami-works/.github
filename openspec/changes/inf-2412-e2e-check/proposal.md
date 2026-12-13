## Why

The e2e suites run after every publish (INF-2396), but nothing makes a PR keep them current. A screen can change while its Maestro flows and Playwright specs stay as they were, so the suites go on passing without covering what shipped, or fail on the next deploy for a reason the PR never showed (INF-2412).

## What Changes

- New reusable workflow `e2e-check.yml`: an app PR that changes `app/` or `src/` must also change `.maestro/` (iOS and Android) and `e2e/web/` (web).
- The PR body can waive it with a reason: `e2e: none — <reason>`, `e2e-native: none — <reason>` or `e2e-web: none — <reason>`.
- Caller template `fixtures/callers/e2e-check.yml`, its own workflow so a body edit re-runs it.

## Capabilities

### New Capabilities

- `e2e-check`: every app PR updates its e2e tests on all three platforms, or says why not.

## Impact

- `.github/workflows/e2e-check.yml`, `fixtures/callers/e2e-check.yml`, `scripts/test_e2e_check.py`, `.github/workflows/self.yml`, `CLAUDE.md`.
- Callers: giveandtake, starlog, aramiclaw and arami add `.github/workflows/e2e-check.yml`. arami passes `native_paths: ""` until it has Maestro flows (INF-2400).
- The check is not a required one until the rulesets list `e2e / check`.
