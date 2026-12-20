---
".github": patch
---

cd: retry `eas env:set` in the Doppler sync, so two platform builds creating a new `EXPO_PUBLIC_*` at once no longer fail one of them.
