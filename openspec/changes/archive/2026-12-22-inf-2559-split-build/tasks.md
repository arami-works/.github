## 1. Build

- [x] 1.1 `cd.yml`: `build_ios` and `build_android` from the matrix, `&build_steps` anchor, `e2e_<p>` and `app_<p>` need their own build
- [x] 1.2 `CLAUDE.md` row, changeset, actionlint, unit tests

## 2. Verify

- [x] 2.1 PR CI green, merged, released (`v2` moves): #405, Version PR #406, 2.25.1
- [x] 2.2 The next real Develop run with both platforms shows `e2e / <p>` starting when `build / <p>` finishes (needs Jace's yes for a deploy): starlog run 50974269254, `build / android` 04:47-05:04, `e2e / android` started 05:04 while `build / ios` ran until 05:05

## 3. Close

- [x] 3.1 Archive this change and close INF-2559
