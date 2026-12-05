---
".github": patch
---

cd.yml: on develop, the pending-migrations check and the backend's history check fail when `supabase migration list` targets a `production` project, so a develop deploy whose `SUPABASE_PROJECT_REF` holds the main database's ref stops before `db push` (`cd_plan.py migrations --forbid-environment`).
