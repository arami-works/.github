## Why

A Develop run takes 55 to 75 minutes. `build` is a matrix over the app platforms, and a job that needs a matrix job starts only once every leg has finished, so `e2e / android` waits for `build / ios` and `e2e / ios` waits for `build / android`. In starlog run 50651441874 the Android build finished at minute 21 and its e2e started at minute 37. Runner queueing, which INF-2559 was opened for, showed up in only 1 of 12 recent Develop runs across the four apps.

## What Changes

- `cd.yml`: the `build` matrix becomes two jobs, `build_ios` and `build_android`, still named `build / ios` and `build / android`, sharing their steps through a `&build_steps` anchor (as `app_ios` and `app_android` already share `&publish_steps`).
- `e2e_<p>` and `app_<p>` need only `build_<p>`, and read `needs.build_<p>.outputs.built`.
- Job names, artifacts, runners and the release gate are unchanged.

## Impact

- `.github/workflows/cd.yml`, `CLAUDE.md` (`cd.yml` row). No app repo change: callers keep using `cd.yml@v2`.
- Saves up to the difference between the two build times on every Develop and Production run (about 15 min in starlog, 0 to 2 in giveandtake).
