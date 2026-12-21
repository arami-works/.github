---
".github": minor
---

`db.yml` fails `db / supabase` when a `public` table or function has no pgTAP test, unless it is listed with a reason in `supabase/tests/uncovered.json` (INF-2549).
