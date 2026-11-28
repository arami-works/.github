---
".github": patch
---

cd retries `eas upload` and the Firebase distribute twice after a failure, so a network blip no longer throws away a finished native build.
