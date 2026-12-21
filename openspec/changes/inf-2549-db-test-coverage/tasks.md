## 1. Gap files in the apps (merge before the gate)

- [ ] 1.1 arami: `supabase/tests/uncovered.json` listing every current table and function
- [ ] 1.2 aramiclaw: `conversations`, `messages`, `set_conversation_session_key` with reasons
- [ ] 1.3 giveandtake: confirm `set_updated_at` is covered through its table, else list it
- [ ] 1.4 starlog: the five tables and non-trigger functions found untested
- [ ] 1.5 expo-app-template: `{"tables": {}, "functions": {}}`

Each list is generated from the catalog by running the new script locally, not by hand.

## 2. Gate in `.github`

- [ ] 2.1 `scripts/db_coverage.py`: catalog query, test-file scan, uncovered.json checks, job summary
- [ ] 2.2 `scripts/test_db_coverage.py`: the spec's scenarios against fixture catalogs and test files
- [ ] 2.3 `db.yml` step after `supabase test db`; `CLAUDE.md` `db.yml` row
- [ ] 2.4 Changeset (`".github": minor`), PR, then the Version PR to move `v2`

## 3. Verify

- [ ] 3.1 Run the script against each app's local stack before 2.4: all pass with their files
- [ ] 3.2 After `v2` moves: `db / supabase` green on a fresh PR in each app
- [ ] 3.3 Archive this change
