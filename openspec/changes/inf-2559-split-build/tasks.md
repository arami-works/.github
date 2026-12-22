## 1. Build

- [x] 1.1 `cd.yml`: `build_ios` and `build_android` from the matrix, `&build_steps` anchor, `e2e_<p>` and `app_<p>` need their own build
- [x] 1.2 `CLAUDE.md` row, changeset, actionlint, unit tests

## 2. Verify

- [ ] 2.1 PR CI green, merged, released (`v2` moves)
- [ ] 2.2 The next real Develop run with both platforms shows `e2e / <p>` starting when `build / <p>` finishes (needs Jace's yes for a deploy)

## 3. Close

- [ ] 3.1 Archive this change and close INF-2559
