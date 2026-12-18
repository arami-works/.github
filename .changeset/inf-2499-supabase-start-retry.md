---
".github": patch
---

The DB workflow retries `supabase start` up to 3 times, so a port taken by an outgoing connection no longer fails `db / supabase`.
