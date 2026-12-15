# INF-2444: shared Studio runners by role, app build split per platform

## Why

Every app repo registers its own Studio runners (`mac-studio-<app>`, `-ios`, `-android`, `-openwiki`): 15 runners for 4 apps, named after the app, not the work. A new app (arami) had no e2e runners, so its e2e jobs would queue forever. The repos used to live under a personal account, which cannot share runners; they are all in the `arami-works` org now, which can.

## What changes

- Five org runners on the Studio, in a runner group `studio` open to the app repos, named and labelled by role: `mac-studio-build-ios`, `mac-studio-build-android`, `mac-studio-e2e-ios`, `mac-studio-e2e-android`, `mac-studio-openwiki`.
- `cd.yml` splits the `app` job into `app / ios` and `app / android`, on develop and master: each runs its platform's OTA, build, Firebase upload, store submit, `Deployed` step and e2e artifact, and each platform's e2e waits only on its own build.
- The production release gate counts `app / ios` and `app / android` as app deploys and still counts older runs' single `app` job.
- Default runner labels in `cd.yml`, `e2e-maestro.yml` and `openwiki-update.yml` move to the role labels.
- The 15 per-app runners are removed; a new app needs no runner of its own.

## Impact

- All four app repos' Develop and Production runs (through `@v2`); callers need no edits unless they override `eas_runner`, `runner` or `CI_RUNNER`.
- iOS and Android build at the same time, so a Develop run gets faster; two apps building the same platform now queue.
