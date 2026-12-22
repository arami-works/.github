---
".github": minor
---

`changeset / check` now fails a Version PR when a package it would publish to npmjs.org has never been published there (npm trusted publishing cannot create a package).
