## Why

INF-2553: three gaps the shared PR checks don't cover. An Expo app can merge dependencies off its SDK's expected versions; a public table with row level security off is open through the anon key, and `supabase db lint` does not flag it; and the squash-merge commit on `main` is the PR title, which nothing checks.

## What Changes

- `ci.yml`: on a pull request that changes `package.json` or `package-lock.json` in an Expo app (node preset, `expo` in `dependencies`), an `expo-deps` slot runs `npx expo install --check`.
- `db.yml`: a `Row level security` step fails on any public table with RLS off. No exemption.
- New reusable `pr-title.yml` (`title / check`) and synced caller `fixtures/callers/title.yml`, which also runs on title edits. `callers-sync` copies it to every app and the template; rulesets require it.
- expo-app-template's ruleset requires the same checks as the apps (`e2e / check`, `db / supabase`, `stories / vitest` were missing).

Considered and dropped: a web export on PRs (no web build failed in ~60 failed Develop runs), i18n parity (already enforced by each app's `Translations<typeof en>` type and `i18n.test.ts`).

## Impact

`ci.yml`, `db.yml`, new `pr-title.yml`, `fixtures/callers/title.yml`, `scripts/sync_callers.py`, `callers-sync.yml`, `self.yml`, `secrets.manifest.toml`, CLAUDE.md. Apps get `title.yml` through callers-sync and the new required check through `apply-rulesets.py`.
