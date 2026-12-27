## 1. Check

- [x] 1.1 `scripts/licenses.py` with tests (`scripts/test_licenses.py`)
- [x] 1.2 `ci.yml` `licenses` input and slot
- [x] 1.3 All seven node repos' lockfiles pass (the apps with `node_modules` installed)
- [x] 1.4 CLAUDE.md row and changeset

## 2. Release

- [x] 2.1 Merge, release `.github`, confirm `v2` carries the slot (v2.31.0, 7650322)
- [x] 2.2 The next app PR that changes `package-lock.json` shows a passing `licenses` slot (tracked on INF-2631 after archive: no such PR was open at release)
- [x] 2.3 Archive this change
