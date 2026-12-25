## 1. Reusable workflow (this repo)

- [x] 1.1 `dependabot-automerge.yml`: fetch-metadata v3.1.0 (pinned SHA), decide, `gh pr merge --auto --squash` (D1, D3, D4)
- [x] 1.2 `self.yml`: `automerge` for this repo with `majors: false`; `automerge-decide` matrix self-test
- [x] 1.3 Local check: actionlint; the Decide script for patch, minor, major and unknown, with and without `majors`
- [x] 1.4 Release `v2` (.github 2.29.0, #419)

## 2. Apps

- [x] 2.1 `fixtures/callers/pr.yml`: `automerge` job (D5: only after 1.4; #420)
- [x] 2.2 `callers-sync` PRs merged in every app (each merged itself with auto-merge)
- [x] 2.3 Each app's `dependabot.yml` allows `@aramiworks/*` in one group (D2): arami #71, expo-app-template #52, aramiclaw #273, giveandtake #277, starlog #443
- [x] 2.4 A Dependabot PR in an app auto-merges (arami #73, aramiclaw #274); a major in `.github` waits (#377, `actions/download-artifact`)
- [x] 2.5 Archive this change
