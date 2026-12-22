## Why

Every Develop and Production run publishes an over-the-air (OTA) update, and it reaches every install of the same `major.minor` (INF-2473). Nothing undoes a bad one. The release runbook's "A bad OTA reached users" row says **Not tested yet**. The only way back today is to re-run a deploy on older code: that takes about 70 minutes, and Production's gate refuses older code.

## What Changes

- New reusable workflow `ota-rollback.yml` and a `Rollback` button for each app (`fixtures/callers/ota-rollback.yml`). Inputs: `environment` (develop or master), `platforms`, optional `group`, `dry_run`.
- New `scripts/ota_rollback.py`. Per platform it reads the channel's branch and its update list, then picks what to do:
  - It republishes the previous update of the same runtime version.
  - When there is none, it rolls that runtime back to the bundle built into the binary.
- A rollback's message starts `rollback:`. When the newest update already is one, the button stops, so a second press never re-promotes the bad update.
- EAS runs from a stripped copy of `app.json`, with no `npm ci` and no Doppler, on `ubuntu-latest`. A rollback takes about a minute.
- After the release that carries the workflow, `callers-sync` adds the caller to every app.
- The runbook row gets the tested procedure (`arami-works/conventions`).

## Impact

- `.github`: the new workflow, script, tests and caller template, plus rows in `CLAUDE.md`.
- `callers-sync` adds the caller to every app, in a second PR after the release.
- `conventions`: `deployment/app-release-runbook.md`.
- No change to `cd.yml` or to any existing check.
