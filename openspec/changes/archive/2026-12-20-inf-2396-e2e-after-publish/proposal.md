## Why

e2e only runs when someone ticks its box, and never on web: the `web` job in `e2e-maestro.yml` has no test account, no app id and no URL, and `cd.yml` never lists `web`. A release can ship to testers or users with no e2e at all, and the web app is never tested end to end (INF-2395).

## What Changes

- `cd.yml` runs e2e after every publish: a ticked `app` runs the Android and iOS suites on the env's test builds, a ticked `web` runs the web suite against the URL it just deployed. A new `skip_e2e` box turns it off for an emergency release.
- The `e2e` box keeps working as "run e2e without publishing" (a re-test), so existing callers stay valid on `v2`.
- The `web` job in `e2e-maestro.yml` runs in the GitHub Environment, exports the `web` entry of `E2E_TEST_ACCOUNTS`, and sets `MAESTRO_APP_ID` to the site URL so flows written as `appId: ${MAESTRO_APP_ID}` run on web.
- Master keeps running only `smoke` flows, now on web, Android and iOS.

## Capabilities

### Modified Capabilities

- `cd`: e2e follows what was published; `skip_e2e`.
- `e2e-maestro`: web job with environment, test account and app id.

## Impact

- `.github/workflows/cd.yml`, `.github/workflows/e2e-maestro.yml`, `scripts/cd_plan.py` (checklist), caller templates (`fixtures/callers/`).
- Callers (giveandtake, starlog, aramiclaw, arami) need a `web` entry in `E2E_TEST_ACCOUNTS` before their next web publish, and web branches in their sign-in flows (INF-2397–INF-2400).
- Each publish now costs an e2e run. That is intended: it only runs when something ships.
