## Context

`cd.yml` runs `plan → backend → app, web → e2e, storybook`. e2e runs only when its box is ticked, on `inputs.e2e_platforms || inputs.platforms` (app platforms, never web). `e2e-maestro.yml` already has a `web` job (headless Chrome on `ubuntu-latest`), but it reads no test account, runs outside the GitHub Environment and exports no `MAESTRO_APP_ID`; its URL defaults to `http://localhost:8080`.

## Decisions (Jace, 2026-12-12)

- **D1. e2e follows what was published.** `app` → the app platforms, `web` → `web`, on both develop and master. The run is post-publish: it cannot block a release on develop, and master is protected by the release gate, which requires a green develop e2e of the same code. `skip_e2e` turns it off for one run. The `e2e` box alone still runs e2e without publishing (a re-test on the current test builds and live site).
- **D2. One set of flows per app (native).** *Superseded for web by D6.* The web job sets `MAESTRO_APP_ID` to the site URL; Maestro treats the URL as the app's identifier on web, so `appId: ${MAESTRO_APP_ID}` works unchanged. Flows branch on `platform: Web` where web differs (the sign-in link is `${MAESTRO_APP_ID}/login?...` instead of `${MAESTRO_APP_ID}://login?...`). Fallback if Maestro rejects a URL appId: the job rewrites `appId:` to `url:` in a copy of the flows.
- **D3. Web has its own test account.** `E2E_TEST_ACCOUNTS` gains a `web` entry per environment; jobs run in parallel and data-writing flows sweep their own test data, so platforms must not share an account.
- **D4. Compatible `v2`.** No input is removed; the `v2` tag moves forward.

## Design

- `plan` computes `e2e` (`(e2e || app || web) && !skip_e2e && !dry_run`) and `e2e_platforms`: `e2e_platforms` input when set, else the app platforms when `app` (or `e2e` alone) plus `web` when `web` (or `e2e` alone and the env has a web URL var). Both are job outputs; the checklist, the release gate's `--require-e2e` and the `e2e` job read them instead of `inputs.e2e`.
- The deployed web URL: the `web` job outputs the production alias it deployed to. For an `e2e`-alone run, `vars.WEB_URL` (per GitHub Environment) is used. `vars.WEB_URL` is also the stable alias, so the job prefers it over the per-deploy Vercel URL, which can sit behind deployment protection.
- `e2e-maestro.yml` `web` job: `environment: ${{ inputs.environment }}`, the same account-export step as the native jobs (reading the `web` entry), and `MAESTRO_APP_ID=E2E_APP_ID=<web-url>` exported before Maestro runs.

## Risks

- A URL `appId` is unverified until the first web run (fallback in D2).
- Vercel deployment protection on the alias would block headless Chrome; the develop and master aliases are public today.
- Master web smoke runs against production; `smoke` flows must stay read-only (already the rule).

- **D6. Web runs Playwright (INF-2405).** The first web runs showed Maestro's web driver (beta) cannot drive React Native Web forms: typing stays in the autofocused field whatever is tapped, accessibility labels replace testIDs as ids, and each run spends ~5 min starting Chrome. The `web` job runs the app's Playwright tests instead (`e2e/web/*.spec.ts`, `playwright.config.ts`), selecting by the `data-testid` React Native Web renders; Maestro stays for Android and iOS. Master's `smoke` tag maps to Playwright's `@smoke` title tag.
