---
".github": patch
---

cd, e2e-maestro, ota-check and stories install the npm the app pins (packageManager) before npm ci, as ci.yml does, so a lockfile written by npm 11 installs on Node 20.
