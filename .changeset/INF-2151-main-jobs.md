---
".github": minor
---

`decision-dispatch.yml` also dispatches merged `feat/` and `fix/` branches without the label; `notify-merge.yml` skips wiki and Version PR merges; `openwiki-update.yml` skips when nothing but the wiki, changesets, the changelog or Version merges landed since its last update; the Version PR job is named `bump`.
