---
".github": minor
---

Add `e2e-check.yml`: fails an app PR that changes `app/` or `src/` without updating its Maestro flows (iOS and Android) and Playwright specs (web), unless the PR body waives it with `e2e: none — <reason>`.
