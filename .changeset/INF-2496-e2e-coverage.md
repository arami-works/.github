---
".github": minor
---

e2e coverage (INF-2496): `e2e / check` also fails when a `testID` in `app/` or `src/` is reached by neither the Maestro flows nor the Playwright specs and is not listed, with a reason, in `e2e/uncovered.json`, or when that list names a `testID` that no longer exists.
