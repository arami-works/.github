---
".github": patch
---

e2e-maestro.yml: Maestro installs per runner and version under `$RUNNER_TOOL_CACHE`, is reused when already present, and the step fails when the pinned version is not installed, so parallel Android and iOS jobs on one host no longer race the installer in `~/.maestro`.
