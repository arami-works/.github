---
".github": minor
---

`e2e-maestro.yml` runs native e2e only on real phones: the simulator and emulator paths are gone, the `*-prefer-real-device` and emulator/simulator inputs are ignored with a warning, the ios job needs `app-artifact`, and a job with no usable phone fails at once naming the reason (it waits only while another job holds the phone).
