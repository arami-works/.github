## Why

`db / supabase` runs each app's pgTAP tests, but nothing checks that those tests cover the schema. A name check on 2026-12-21 found large gaps:
- giveandtake: 4/4 tables and 5/6 functions.
- aramiclaw: 2/4 tables and 1/2 functions.
- starlog: 2/7 tables and 2/8 functions. The untested ones include `claim_places_*_quota` and the `custom_access_token_hook` auth hook.
- arami: no tests at all.

RLS is the apps' main privacy control, so an untested table is an untested access rule.

## What Changes

- `db.yml` gains a coverage step after `supabase test db`.
  - It reads the `public` tables and functions from the local database's catalog.
  - It fails when any of them is not tested and not listed in `supabase/tests/uncovered.json`.
- A table counts as tested when a test file names it and that file switches role (`set local role`).
- A function counts as tested when a test file calls it by name.
- A trigger function counts as tested when a table it is attached to is tested.
- `uncovered.json` maps each exempt table or function to a reason. An entry whose object no longer exists fails, so the list only shrinks.
- Each app and `expo-app-template` first add their `uncovered.json` (inert under today's `db.yml`). Then the gate releases on by default.

## Impact

- `db.yml`, a new `scripts/db_coverage.py` with tests, and `CLAUDE.md`'s `db.yml` row.
- arami, aramiclaw, giveandtake, starlog and expo-app-template each get one PR adding `supabase/tests/uncovered.json`.
- No new check name: the step runs inside `db / supabase`.
