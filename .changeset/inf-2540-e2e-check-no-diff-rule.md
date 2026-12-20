---
".github": minor
---

`e2e-check.yml` no longer requires an app change to touch the Maestro flows and Playwright specs, and no longer reads an `e2e: none` waiver from the PR body; the `testID` coverage check stays (INF-2540).
