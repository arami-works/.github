## 1. Shared pipeline (INF-2475)

- [x] 1.1 `fingerprint.js` and `ota_guard.py` (level, base-tag, compare) with tests
- [x] 1.2 `ota-check.yml` (`ota / fingerprint`)
- [x] 1.3 `cd.yml` `plan`: OTA guard on patch releases, store-release notice on master X.Y.0
- [x] 1.4 Self-test: `fingerprint_stub`, `fixtures/expo-patch`, `cd-ota-guard` and `cd-ota-guard-unchanged`
- [x] 1.5 Caller template `pr.yml`, starlog `extra_checks`, `CLAUDE.md`
- [ ] 1.6 Move the `v2` tag after merge

## 2. Apps

- [ ] 2.1 starlog: `ota` job in `pr.yml`, then `apply-rulesets.py --repo starlog`
- [ ] 2.2 aramiclaw, giveandtake, arami (INF-2477)
