---
".github": patch
---

The production button no longer fails when develop has not deployed the code yet: `plan` passes with a "Nothing released" warning naming the commit to press Develop on, and every target is skipped.
