## Why

Dependabot PRs sit green and unmerged. On 2026-12-25 arami #68, aramiclaw #269 and .github #377 had every check passing, and each app's `@aramiworks/design-app` bump from 5.4.0 had been closed and reopened 3-5 times as newer releases replaced it. Our own packages (`monitoring`, `i18n`, `analytics`, ...) are not in the apps' Dependabot allow lists at all, so they are bumped by hand.

## What Changes

- New reusable `dependabot-automerge.yml`: on a Dependabot PR it turns on GitHub auto-merge (squash). The ruleset's required checks still gate the merge. Input `majors` (default true).
- `.github` runs it from `self.yml` with `majors: false`: its major action updates wait for a person.
- After the release that carries it: `fixtures/callers/pr.yml` gets an `automerge` job, synced to every app by `callers-sync.yml`.
- Each app's `.github/dependabot.yml` allows every `@aramiworks/*` package, in one group, instead of only `design-app` (and `expo-config`).

## Impact

- Apps: every Dependabot PR merges by itself once CI passes, majors included. Merging to `main` deploys nothing; Develop's e2e still runs before Production.
- `.github`: patch and minor action updates merge by themselves; majors wait.
- One short job per Dependabot PR on a hosted runner. No new secret, and no new required check.
- A merge made with `GITHUB_TOKEN` starts no workflows, so the Version PR refreshes at the next push.
