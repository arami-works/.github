---
".github": patch
---

e2e-maestro takes a `ref` input: the commit its flows are checked out at (empty: the triggering commit), so `cd.yml` can test a release build with that release's flows.
