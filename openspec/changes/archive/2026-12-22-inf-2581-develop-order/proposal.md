## Why

On 2026-12-22 a giveandtake Develop run on ebf4963 sat queued behind a run on 10568e8, two commits newer. When the newer run finished deploying 0.9.2 (51), the queued run started and would have built and published the older code over it, undoing the i18n fix (INF-2577). It was cancelled by hand before its app jobs ran. Nothing in CD stops a queued run from deploying older code.

## What Changes

- `gate.py --develop --sha SHA`: exit 2 when the newest develop deploy (this run excluded) is of a commit ahead of SHA.
- `cd.yml`: the `Master gate` step becomes `Release gate` and also runs on develop. Exit 2 skips every target with a green run and a `Nothing deployed` warning and summary, as the master gate does (INF-2263). A dry run only warns.
- An API error, including a missing `actions: read`, only warns: develop still deploys.
- `fixtures/callers/develop.yml` grants `actions: read` to the `cd` job; each app's `develop.yml` gets the same line.

## Impact

- `.github/actions/release-gate/gate.py`, `scripts/test_release_gate.py`, `.github/workflows/cd.yml`, `fixtures/callers/develop.yml`, `CLAUDE.md`.
- App repos (arami, aramiclaw, giveandtake, starlog, expo-app-template): one permission line in `develop.yml`. Until it lands, the check warns and deploys.
