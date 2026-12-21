---
".github": minor
---

Native e2e runs smoke flows first and retries once only after an infra error; iOS e2e at CD always gets a device IPA (or fails naming the missing profile) and no simulator build (INF-2540).
