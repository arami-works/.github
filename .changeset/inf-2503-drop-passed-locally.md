---
".github": patch
---

The `e2e / check` no longer requires `e2e: passed locally (ios, android, web)` in the body of a ready PR; it still requires updated Maestro and Playwright steps, or an `e2e: none` waiver, and the testID coverage check.
