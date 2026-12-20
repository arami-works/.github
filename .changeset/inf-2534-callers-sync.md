---
".github": minor
---

Every app runs the same PR checks: `stories.yml` runs `npm run stories:check` and `db.yml` checks `src/shared/api/supabase/database.types.ts` by default, the `pr.yml` template takes no per-app inputs, and `callers-sync.yml` keeps every app's `pr.yml` and `e2e-check.yml` equal to the templates.
