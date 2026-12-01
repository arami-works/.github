---
".github": minor
---

`cd.yml`: `plan` runs the develop checks the release button's `cut` job ran and fails when nothing is ticked; production with no `tag` deploys the newest stable `vX.Y.Z`; `e2e_platforms` defaults to `platforms`; the checklist shows platforms; the `develop-status` and `e2e-status` jobs are gone. The release gate accepts `develop.yml` and proves deploys from the target jobs, still accepting the old proof.
