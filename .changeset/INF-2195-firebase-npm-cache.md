---
".github": patch
---

The Firebase upload runs `npx firebase-tools` with a private npm cache per platform and run, so truncated files in the shared `~/.npm/_npx` can no longer break it. The cache is left out of the `cd-app` artifact.
