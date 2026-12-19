# Design: INF-2455 e2e gates every deploy

## Context

`cd.yml` today: `plan` → `backend` → `app / <platform>` (OTA, `eas build --local`, Firebase, store submit, `Deployed`, e2e artifacts) and `web` (Vercel `--prod`) → `e2e / <platform>` (`e2e-maestro.yml` with `app-artifact`). The `e2e` input turns the app and web jobs test-only (INF-2444). The release gate (`gate.py`) reads `… / plan`, `… / app / <platform>` with a successful `Deployed` step, `… / web`, `… / backend` and `… / e2e / <platform>`.

## Decisions

### D1 Split build from publish; keep the publish job's name
`build / <platform>` (Studio build runner) does what `app` does up to and including the builds, and uploads every binary: `cd-app-<env>-<platform>` (store build, installable build) and the e2e artifacts. `app / <platform>` (needs its e2e) downloads them and runs OTA, Firebase, store submit and `Deployed`. Keeping the name `app / <platform>` means `gate.py` needs no change to count a deploy.
- Rejected: one job that waits on e2e in the middle (a reusable workflow cannot be called from a step; e2e runs on other runners).
- Publish runs on its own Studio runner per platform, `publish_runner_ios` (default `mac-studio-publish-ios`) and `publish_runner_android` (default `mac-studio-publish-android`), so it never queues behind a 40-60 min build (Jace, 2026-12-16). A publish takes ~5-7 min (mostly setup; OTA ~1.5 min, Firebase ~1 min). The Studio then has seven runners: build-ios, build-android, e2e-ios, e2e-android, publish-ios, publish-android, wiki.

### D2 OTA after e2e too
The OTA update reaches installs of the same fingerprint, so a broken JS bundle is as harmful as a broken build. It moves to `app / <platform>` with the rest.

### D3 Web: preview, test, promote
`build / web` builds and `vercel deploy` without `--prod` (preview URL as output). `e2e / web` tests that URL. `web` runs `vercel promote <url>`. Vercel previews of a protected project need the bypass token: reuse `VERCEL_AUTOMATION_BYPASS_SECRET` if the project has protection; else none.

### D4 `skip_e2e` keeps its meaning, the gate always requires e2e
With `skip_e2e`, the e2e jobs are skipped and `app`/`web` run on `needs.*.result == 'skipped'`. On master `gate.py --require-e2e` always runs, so a develop deploy without a green e2e cannot be released.

### D5 `e2e` input deprecated for one release
`e2e` and `e2e_platforms` stay as inputs that are ignored (with a warning in `plan`) for the next minor, so callers can drop the box in any order; removed in the following major-line minor after the four callers merge.

### D6 Local e2e line checked only on ready PRs
`e2e-check.yml` already runs on `edited`; it adds `ready_for_review` to the caller's trigger list and reads `pull_request.draft`. The line format `e2e: passed locally (ios, android, web)` mirrors the existing waivers. It is self-attested: the deploy gate (D1) is the backstop.

### D7 Each build job builds only its own platform
Today `app / ios` also builds the Android e2e build and `app / android` the iOS one (~1.5 h of wasted Studio time per run, INF-2444 regression): `cd_app.py` passes `--e2e-platforms` instead of the job's own platform. `build / <platform>` builds only `<platform>`.

## Risks

- Longer time to testers: e2e (~20-40 min) runs before Firebase. Accepted (Jace, 2026-12-16).
- Artifact size: an IPA plus APK/AAB per run, retained 7 days (`retention-days: 7`).
