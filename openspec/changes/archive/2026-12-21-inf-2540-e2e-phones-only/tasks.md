## 1. Spec and PR side (layer 1)

- [x] 1.1 This change (proposal, design D1-D8, tasks, deltas for e2e-check, e2e-maestro, cd); `openspec validate --all --strict`
- [x] 1.2 `e2e-check.yml`: remove the diff rule and the waiver; `source_paths`/`ignore_paths` kept and ignored; coverage check unchanged
- [x] 1.3 `scripts/test_e2e_check.py`: drop the diff-rule tests, assert the step is gone and the coverage tests still pass
- [x] 1.4 `fixtures/callers/e2e-check.yml` without `edited`; PR template drops the waiver hint; CLAUDE.md row

## 2. Phones only (layer 2)

- [x] 2.1 `e2e-maestro.yml` iOS: remove the simulator boot, the retry on a fresh simulator and the build-on-simulator path; `ios-prefer-real-device` ignored with a warning
- [x] 2.2 `e2e-maestro.yml` Android: remove the macOS AVD and the Linux `android-emulator-runner` paths; `android-prefer-real-device` ignored with a warning
- [x] 2.3 No usable phone: wait only for a held lock; otherwise fail naming the reason (missing, unauthorized, locked, not in Developer Mode, not in the profile)
- [x] 2.4 Self-test and spec updated; CLAUDE.md row

## 3. Fail fast (layer 3)

- [x] 3.1 Classifier: assertion vs infra from the suite's output, inline in both jobs (D12), with tests (`scripts/test_e2e_maestro_suite.py`)
- [x] 3.2 Retry once per job, only on `infra` (D13)
- [x] 3.3 Smoke stage (`--include-tags smoke`), then the rest (`--exclude-tags smoke`); single stage with a warning when no flow is tagged `smoke`
- [x] 3.4 `cd_app.py build`: always upload `e2e-app-ios-device` when e2e covers iOS, or fail naming the missing profile; no iOS simulator build (D14); tests

## 4. Rollout

- [x] 4.1 Release `v2` (v2.22.0)
- [x] 4.2 Apps: tag sign-in, tabs and sign-out flows `smoke` (every app already has an iPhone-installable profile); arami, aramiclaw, giveandtake and starlog already tag their sign-in and core flows `smoke`
- [x] 4.3 Archive this change
