---
".github": patch
---

`ota / fingerprint` no longer fails when only package.json `scripts` changed: npm scripts never ship in the app binary.
