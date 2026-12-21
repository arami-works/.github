## 1. Shared pipeline (arami-works/.github)

- [x] 1.1 `scripts/store_notes.py`: `lint`, `preview`, `android` and `ios` (with `--read-only`); tests in `scripts/test_store_notes.py`
- [x] 1.2 `cd_app.py`: a non-fatal `store notes` step after each master `submit`; tests in `test_cd_app.py`
- [x] 1.3 `changeset-check.yml`: the `Check store notes` step and the `scripts_ref` input
- [x] 1.4 `CLAUDE.md`; the unit suite and actionlint pass
- [x] 1.5 Local checks: `preview` on starlog's CHANGELOG (defaults); read-only `android` against Play (token, edit, tracks, listings: live none, `ko-KR`); read-only `ios` against App Store Connect (token accepted, skipped: no live version yet); the lint step's shell logic on a scratch repo (a pair passes, a lone `store-en` fails, an empty changeset is skipped)

## 2. Conventions

- [x] 2.1 `arami-works/conventions` `versioning.md` § Store notes, and runbook § 4
- [x] 2.2 dotfiles `changeset-every-pr.md`: app changesets add a store pair when users should hear about the change

## 3. Rollout

- [x] 3.1 Merge, move `v2` (2.19.0)
- [x] 3.2 The next starlog Production run with Jace's OK: Play internal release notes set (ko-KR), App Store skipped until 1.x is live (run https://github.com/arami-works/starlog/actions/runs/50745471477: Play 1.11.0 (1011003) ko-KR default text read back; iOS 1.11.0 (13) skipped, no live version)
- [x] 3.3 Close INF-2538
