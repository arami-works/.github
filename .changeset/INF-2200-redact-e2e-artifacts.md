---
".github": patch
---

e2e-maestro.yml: failed jobs scrub the test account (`E2E_EMAIL`, `E2E_PASSWORD`) from the artifact files before uploading them, since Maestro's debug output records flow variables.
