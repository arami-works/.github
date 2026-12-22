## 1. Gap files in the apps (merge before the gate)

- [x] 1.1 arami: no file needed (its migration creates nothing in `public`)
- [x] 1.2 aramiclaw: `conversations`, `messages`, `set_conversation_session_key` (aramiclaw#239)
- [x] 1.3 giveandtake: no file needed (every object tested; `set_updated_at` through its table)
- [x] 1.4 starlog: 5 tables and 5 functions (starlog#395)
- [x] 1.5 expo-app-template: no file needed (no migrations; a missing file means no exemptions)

Each list is generated from the catalog by running the new script locally, not by hand.

## 2. Gate in `.github`

- [x] 2.1 `scripts/db_coverage.py`: catalog query, test-file scan, uncovered.json checks, job summary
- [x] 2.2 `scripts/test_db_coverage.py`: the spec's scenarios against fixture catalogs and test files
- [x] 2.3 `db.yml` step after `supabase test db`; `CLAUDE.md` `db.yml` row
- [x] 2.4 Changeset (`".github": minor`), PR, then the Version PR to move `v2`

## 3. Verify

- [x] 3.1 Run the script against each app's local stack before 2.4: all pass with their files
- [x] 3.2 After `v2` moves: `db / supabase` green on a fresh PR in each app (callers-sync PRs on 2.25: arami#53, aramiclaw#244, starlog#404, giveandtake#247, expo-app-template#33, each with Schema coverage passing)
- [x] 3.3 Archive this change
