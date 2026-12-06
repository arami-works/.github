---
".github": patch
---

cd.yml: e2e reads the `e2e-<env>` build profile only when it builds the test app, so a run that builds its own APK or downloads a test build no longer fails without one.
