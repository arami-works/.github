---
".github": minor
---

cd: every deploy passes its platform's e2e before it publishes (build, e2e, publish jobs; web staged then promoted); the e2e box is deprecated and ignored, the production gate always requires e2e (INF-2455).
