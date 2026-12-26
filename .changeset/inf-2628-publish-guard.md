---
".github": minor
---

A Release run whose publish fails only because npm already holds the version (E409, staged or published) now passes with a warning once npm shows it, and creates its git tag and GitHub release (INF-2628).
