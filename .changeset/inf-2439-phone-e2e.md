---
".github": minor
---

e2e runs on a plugged-in phone first: the iOS job installs the run's Firebase IPA on an iPhone and runs maestro-runner, both native jobs wait for a phone another job holds, and a simulator or emulator boots only when no usable phone is plugged in (INF-2439).
