---
".github": patch
---

CD: the publish job downloads the build into cd-out, so Firebase and store upload find the binary again (develop.apk was landing one folder too deep).
