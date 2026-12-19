## 1. cd.yml: build, e2e, publish

- [x] 1.1 Split `app` into `build / <platform>` (builds, uploads binaries and e2e artifacts, no publish) and `app / <platform>` (downloads, OTA, Firebase, store submit, `Deployed`), `needs` its e2e; `scripts/cd_app.py` gains `build` and `publish` subcommands; tests in `scripts/test_cd_app.py`
- [x] 1.1a `build / <platform>` builds e2e artifacts for its own platform only (D7)
- [x] 1.1b `app / <platform>` on `publish_runner_<platform>` (defaults `mac-studio-publish-ios`, `mac-studio-publish-android`)
- [x] 1.1c Register runners `studio-publish-ios`, `studio-publish-android` in group `studio`
- [x] 1.2 e2e jobs need `build / <platform>`; run whenever the platform is ticked and `skip_e2e` is off; publish jobs run on e2e success or skipped-by-`skip_e2e`
- [x] 1.3 Web: `build / web` deploys a preview and outputs its URL, `e2e / web` tests it, `web` promotes it
- [x] 1.4 `e2e`/`e2e_platforms` inputs deprecated and ignored with a `plan` warning; master gate always `--require-e2e`
- [x] 1.5 Self-test `cd-develop` dry run and fixtures updated; `python3 -m unittest discover -s scripts -p 'test_*.py'` and actionlint green

## 2. e2e-check

- [x] 2.1 `scripts/e2e_check.py`: on non-draft PRs require `e2e: passed locally (<platforms>)` or a waiver; tests in `scripts/test_e2e_check.py`
- [x] 2.2 `fixtures/callers/e2e-check.yml` adds `ready_for_review` to its triggers; PR template gains the line
- Note: the `e2e: passed locally` line was dropped again by INF-2503 (.github #344): it was self-attested and proved nothing. `ready_for_review` stays.

## 3. Docs and release

- [x] 3.1 `CLAUDE.md` row for `cd.yml` (the `e2e-check.yml` row goes with 2.x); `fixtures/callers/develop.yml` and `production.yml` drop the e2e box
- [x] 3.2 Minor changeset; release; `v2` moves (v2.14.0)

## 4. Callers and rule (other repos)

- [x] 4.1 aramiclaw, starlog, giveandtake, arami: drop the `e2e` box from Develop and Production, add `ready_for_review` to the E2E check trigger, PR template line (empty changesets)
- [x] 4.2 dotfiles org rule `agents/org/rules/workflow/local-e2e-before-ready.md`: run the affected flows locally before `gh pr ready` and write the line
- [x] 4.3 Verify: starlog Develop with ios+android ticked publishes only after both e2e pass (run 50455249948, 2026-12-19: `app / ios` and `app / android` started after `e2e / ios` and `e2e / android` passed; `web` after `e2e / web`). The PR-line half lapsed with INF-2503.
