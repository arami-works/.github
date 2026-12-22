## 1. Build

- [x] 1.1 `gate.py --develop` with tests (older, same, newer, failed newer deploy, own run, diverged, API error)
- [x] 1.2 `cd.yml` `Release gate` on develop, `fixtures/callers/develop.yml` `actions: read`, `CLAUDE.md`, changeset

## 2. Roll out

- [x] 2.1 PR CI green, merged, released (`v2` moves): #407, Version PR #408, 2.26.0
- [x] 2.2 `actions: read` in `develop.yml` of arami, aramiclaw, giveandtake, starlog, expo-app-template (arami#56, aramiclaw#255, giveandtake#259, starlog#412, expo-app-template#38)
- [x] 2.3 The next real Develop run shows `develop ok: …` in `plan`, not the warning: starlog run 50974269254, `develop ok: the last develop deploy 4d2f30b is not ahead of 49a4b48 (behind)`

## 3. Close

- [x] 3.1 Archive this change and close INF-2581
