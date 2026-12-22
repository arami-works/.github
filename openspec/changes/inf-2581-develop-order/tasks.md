## 1. Build

- [x] 1.1 `gate.py --develop` with tests (older, same, newer, failed newer deploy, own run, diverged, API error)
- [x] 1.2 `cd.yml` `Release gate` on develop, `fixtures/callers/develop.yml` `actions: read`, `CLAUDE.md`, changeset

## 2. Roll out

- [ ] 2.1 PR CI green, merged, released (`v2` moves)
- [ ] 2.2 `actions: read` in `develop.yml` of arami, aramiclaw, giveandtake, starlog, expo-app-template
- [ ] 2.3 The next real Develop run shows `develop ok: …` in `plan`, not the warning

## 3. Close

- [ ] 3.1 Archive this change and close INF-2581
