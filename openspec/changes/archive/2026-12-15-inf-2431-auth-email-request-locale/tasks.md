## 1. Shared templates (.github)

- [x] 1.1 `BRANCH` prefers the request's `?locale=`, then `user_metadata.locale`, then English; tests; Go `html/template` check of every case
- [x] 1.2 `CLAUDE.md`, changeset; merge; Jace merges the Version PR; `v2` moves

## 2. Apps

- [x] 2.1 Doppler `EXPO_PUBLIC_AUTH_SITE_URL` for starlog and giveandtake, develop and master
- [x] 2.2 starlog `requestEmailCode` sends `emailRedirectTo: <site_url>?locale=<lang>`
- [x] 2.3 giveandtake `requestEmailCode` the same

## 3. Rollout

- [x] 3.1 "Auth email" button on develop for all 4; develop app deploy for starlog and giveandtake
- [x] 3.2 Jace: Korean phone, existing account, signed out: first email is Korean
- [x] 3.3 Jace runs the "Auth email" button on master for all 4 (production write); close INF-2431, archive this change
