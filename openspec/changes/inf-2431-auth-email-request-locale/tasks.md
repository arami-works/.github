## 1. Shared templates (.github)

- [ ] 1.1 `BRANCH` prefers the request's `?locale=`, then `user_metadata.locale`, then English; tests; Go `html/template` check of every case
- [ ] 1.2 `CLAUDE.md`, changeset; merge; Jace merges the Version PR; `v2` moves

## 2. Apps

- [ ] 2.1 Doppler `EXPO_PUBLIC_AUTH_SITE_URL` for starlog and giveandtake, develop and master
- [ ] 2.2 starlog `requestEmailCode` sends `emailRedirectTo: <site_url>?locale=<lang>`
- [ ] 2.3 giveandtake `requestEmailCode` the same

## 3. Rollout

- [ ] 3.1 "Auth email" button on develop for all 4; develop app deploy for starlog and giveandtake
- [ ] 3.2 Jace: Korean phone, existing account, signed out: first email is Korean
- [ ] 3.3 Jace runs the "Auth email" button on master for all 4 (production write); close INF-2431, archive this change
