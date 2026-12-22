---
".github": patch
---

cd.yml: `build / ios` and `build / android` are separate jobs, not a matrix, so each platform's e2e starts as soon as its own build finishes instead of waiting for the other platform's build (INF-2559).
