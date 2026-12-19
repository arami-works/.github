---
".github": minor
---

`ci.yml` takes `coverage_directory`: when set, the totals from Jest's `coverage-summary.json` go to the `ci / gate` job summary as a table. The apps use it instead of Codecov.
