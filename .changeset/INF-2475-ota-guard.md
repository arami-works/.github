---
".github": minor
---

OTA guard (INF-2475): the `ota-check.yml` PR check (`ota / fingerprint`) fails a native change without a minor changeset, `cd.yml` refuses a patch release whose native fingerprint differs from the last release of its major.minor, and a master X.Y.0 app release reminds you to press Update policy.
