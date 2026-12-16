# Tasks: INF-2444

## 1. Runners (no code change)
- [x] 1.1 Create org runner group `studio`, open to arami, aramiclaw, giveandtake, starlog
- [x] 1.2 Register `studio-build-ios` (labels `mac-studio-build-ios`, `mac-studio`), `studio-build-android` (`mac-studio-build-android`, `mac-studio`), `studio-e2e-ios` (`mac-studio-e2e-ios`, `mac-studio-ios`), `studio-e2e-android` (`mac-studio-e2e-android`, `mac-studio-android`), `studio-wiki` (`mac-studio-openwiki`); LaunchAgents without `SessionCreate`
- [x] 1.3 One Develop run lands on the org runners
- [x] 1.4 Remove the 15 per-app runners (GitHub, LaunchAgents; folders moved to `~/.Trash/actions-runners-per-app-INF-2444`)

## 2. `.github` release (one PR, minor changeset)
- [x] 2.1 `gate.py`: accept `app / ios`, `app / android` and old `app`; tests in `test_release_gate.py` (red first)
- [x] 2.2 `cd.yml`: split `app` into `app / ios` and `app / android` (OTA, builds, Firebase, submit, version floor, artifacts, `Deployed`); `e2e` per platform waits on its own job; inputs `build_runner_ios`, `build_runner_android`, `eas_runner` fallback
- [x] 2.6 Boxes: each ticked target runs its own e2e; the e2e box means test-only (D7)
- [x] 2.3 Defaults: `e2e-maestro.yml` → `mac-studio-e2e-ios` / `-android`; docs, caller templates, `CLAUDE.md`, specs
- [x] 2.4 `self.yml` dry runs green (`cd-develop`, `cd-master-gate`, …); `scripts/test_*.py` green
- [x] 2.5 Release, move `v2`; real Develop on starlog with android, ios and e2e; Production run deferred to the next starlog release (newest tag predates the split)

## 3. Cleanup
- [x] 3.1 Grep the 4 app repos and repo variables for `runner:`, `eas_runner:`, `CI_RUNNER`; update
- [x] 3.2 Drop old labels from the org runners once nothing queued uses them
- [x] 3.3 dotfiles `new-repo-bootstrap` skill: new apps need group access, no runners; runner plists without `SessionCreate`
