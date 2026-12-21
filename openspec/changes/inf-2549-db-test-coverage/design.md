## Context

`db.yml` starts a local Supabase stack, then runs `db lint`, `supabase test db`, an optional `test:db` script and the types diff. App tests switch to `authenticated` with JWT claims and assert what each user can read or write. `e2e/uncovered.json` (INF-2496) is the existing pattern for listed coverage gaps.

## Decisions

### D1 Detect objects from the live catalog, not migration text
- **Problem:** how the gate decides that a table or function is tested.
- **Options:**
  - A: match `create table`/`create function` in migrations against test text.
  - B: read `public` tables and functions from the database catalog after `supabase start`. A table needs a test file that names it and switches role. A function needs a test file that calls it.
  - C: real PL/pgSQL line coverage (`plpgsql_check` profiler or `piggly`).
- **Choice:** B.
- **Rationale:**
  - The catalog is exact: it handles drops, renames and objects created outside a plain `create`.
  - The role-switch rule ties table coverage to an access check.
  - C needs extensions and setup and ignores table policies.
  - The gate still trusts that a test naming an object tests it.
- Proposed by: ai. Chosen by: human. Impact: med.

### D2 Existing gaps go in `supabase/tests/uncovered.json`, enforced from day one
- **Problem:** aramiclaw, starlog and arami already have gaps, and the gate must not block their PRs.
- **Options:**
  - A: a known-gaps file with a reason per object; a stale entry fails.
  - B: a `warn`/`enforce` input per app.
  - C: both.
- **Choice:** A.
- **Rationale:**
  - It blocks new gaps immediately and makes the old ones a visible list that only shrinks.
  - It is the same shape as `e2e/uncovered.json`.
  - B lets new untested tables pass while an app sits on `warn`.
- Proposed by: ai. Chosen by: human. Impact: med.

### D3 Trigger functions are covered through their table
- **Problem:** tests never call trigger functions (`set_updated_at`, `sync_visit_flag`, `visit_entries_lock_keys`) directly.
- **Options:**
  - A: a trigger function counts when a table it is attached to (`pg_trigger`) counts.
  - B: require a test to name it.
  - C: exempt every function that returns `trigger`.
- **Choice:** A.
- **Rationale:**
  - Trigger logic gets tested by the writes that set it off.
  - B pushes people toward meaningless mentions.
  - C would let `visit_entries_lock_keys` go untested forever.
- Proposed by: ai. Chosen by: human. Impact: low.

### D4 Apps add their gap files before the gate releases, on by default
- **Problem:** apps call `db.yml@v2`, so the gate reaches them all when `v2` moves.
- **Options:**
  - A: an opt-in input, default off, flipped on later.
  - B: merge each app's `uncovered.json` first (today's `db.yml` ignores it), then release the gate on by default.
  - C: release first.
- **Choice:** B.
- **Rationale:**
  - It takes one `.github` release and covers every app and new template apps.
  - Nothing breaks at any point.
  - A table merged between an app's file and the release fails its next PR. The fix is one line in the file.
- Proposed by: ai. Chosen by: human. Impact: med.

## Scope

- Out of scope: other schemas (`auth`, `storage`), views, edge functions (`supabase/functions`) and real line coverage. Edge-function tests are separate work.
- Functions owned by extensions are skipped (`pg_depend` deptype `e`).
