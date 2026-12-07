---
".github": patch
---

Studio jobs in cd.yml and e2e-maestro.yml use an npm cache per runner, so concurrent jobs cannot corrupt a shared ~/.npm.
