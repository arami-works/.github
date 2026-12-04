---
".github": patch
---

`cd.yml`, `ci.yml` and `e2e-maestro.yml` restore setup-node's npm cache only on GitHub-hosted runners: on the Studio, which keeps its own `~/.npm`, the restore cost about 10 minutes per job.
