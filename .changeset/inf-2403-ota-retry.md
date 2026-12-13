---
".github": patch
---

cd: the OTA publish retries twice and, if it still fails, only warns, so a flaky api.expo.dev call no longer stops the build and Firebase release (INF-2403).
