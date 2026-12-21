## Context

Every app runs the same callers (INF-2534). These checks fit into existing jobs except the title check, which needs the `edited` trigger.

## Decisions

### D1: `expo install --check` only on PRs that change dependencies
- Problem: the check fails on patch drift, and Expo publishes SDK patches often, so a check on every PR turns every open PR red with no change of its own.
- Options: A) only when the PR changes `package.json`/`package-lock.json`, any mismatch fails; B) every PR, fail only on major.minor; C) every PR, any mismatch.
- Choice: A. Proposed by ai, chosen by human. Impact: low.
- Rationale: whoever touches dependencies aligns them then; no PR goes red from an upstream release.

### D2: PR title check in its own synced caller
- Problem: `pr.yml` does not trigger on `edited`, so a fixed title would not re-check.
- Options: A) new caller `title.yml` (`title / check`) that triggers on edits; B) a step in `changeset / check`; C) add `edited` to `pr.yml`.
- Choice: A. Proposed by ai, chosen by human. Impact: low.
- Rationale: B leaves a fixed title red until the next push; C reruns the whole suite on every edit, and a skipped rerun could mask a failure.

### D3: RLS on every public table, no exemption
- Problem: a table with RLS off is open through the anon key; `supabase db lint` does not catch it.
- Choice: fail on any public table (`relkind` r or p, not a partition) with `relrowsecurity` false. Proposed by ai, chosen by human. Impact: low.
- Rationale: every table in every app already has RLS (starlog 7, aramiclaw 4, giveandtake 4, arami 0), so strict is free; add an exemption only when a real case appears.

### D4: no web export, no i18n parity check
- Proposed by ai, chosen by human. Impact: low.
- Rationale: no web build failed in the last ~60 failed Develop runs, so a ~1 minute export per PR guards nothing seen; i18n parity is already enforced by type and test in every app that has translations.
