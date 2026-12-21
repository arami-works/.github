# Design: INF-2540 e2e on phones only, cheap CD failures

## Context

On 2026-12-20, failures across the four apps:

| Where | What failed | Cost |
|---|---|---|
| giveandtake `Develop` (6 runs) | `cd / e2e / ios`: `extendedWaitUntil` `tab-index` timeout, then `Element not found: settings-sign-out`; retry on the same iPhone fails the same way | build + suite + suite, each run |
| starlog #383, giveandtake INF-2520 | `e2e / check`: app changed without `.maestro/` and `e2e/web/` changes | a waiver line or busywork flow edits |
| giveandtake run 50537516062 | iOS failed; web and Android passed | — |

Correction (2026-12-21): the giveandtake run did run on the iPhone (`E2E_REAL_DEVICE: 1`); the "using a simulator" text first quoted here was the script's own source, not its output. arami, aramiclaw and giveandtake's latest Develop e2e all ran on real phones, so removing the fallback (D3) changes no current run.

## Decisions

### D1 Goal: CD e2e fails cheaply
- **Problem:** native e2e is expensive (Studio slots, one phone per platform). Either catch every break before CD, or make each CD failure cheap.
- **Options:** (A) never fail at CD: run phone e2e on PRs; (B) fail cheaply: some breaks reach CD, but each costs minutes and none repeats silently.
- **Choice:** B. **Proposed by:** ai. **Chosen by:** human. **Impact:** high.
- **Rationale:** phone e2e on every PR spends the scarce Studio on many PRs to save it on a few deploys.

### D2 No self-fixing loop
- **Problem:** an agent could diagnose a CD e2e failure, fix it and start the run over.
- **Options:** (A) flows-only auto-fix; (B) diagnose and open a PR either way; (C) none.
- **Choice:** C. **Proposed by:** human. **Chosen by:** human. **Impact:** med.
- **Rationale:** a fixer allowed to edit flows can make any failure pass by rewriting the flow to match broken behavior.

### D3 Simulators and emulators are never used
- **Problem:** the iOS job falls back to a simulator and the Android job to an emulator when no phone is usable. A Linux `android-runner` uses a KVM emulator.
- **Choice:** remove every simulator and emulator path. Native e2e runs on a plugged-in phone or fails. Web keeps headless Chrome, which is a real browser. **Proposed by:** human. **Chosen by:** human. **Impact:** high.
- **Rationale:** a result from a simulator is not the device the user holds, and the fallback hides a phone problem behind a slower, different run. `android-prefer-real-device` and `ios-prefer-real-device` stay as inputs so `@v2` callers keep working; they are ignored, with a warning.

### D4 No usable phone: wait only when it is busy
- **Problem:** with no fallback, a job needs a rule for a phone it cannot use.
- **Options:** (A) wait up to a limit, then fail; (B) wait only while another run holds the phone, and fail at once otherwise; (C) skip e2e and publish.
- **Choice:** B. **Proposed by:** ai. **Chosen by:** human. **Impact:** med.
- **Rationale:** a phone that is unplugged, unauthorized, locked, out of Developer Mode or not in the IPA's profile will not fix itself while a job waits. The error names the reason. (C) would break INF-2455: nothing publishes before its own e2e passes.

### D5 Retry once, on infra errors only
- **Problem:** any failure reruns the suite once, so a deterministic break costs twice.
- **Options:** (A) retry every failure; (B) retry only infra errors; (C) never retry.
- **Choice:** B. **Proposed by:** ai. **Chosen by:** human. **Impact:** med.
- **Rationale:** infra errors (driver start, install, phone disconnect, adb or maestro-runner errors) are worth one more try. Assertions (`Element not found`, `Assertion is false`, `extendedWaitUntil` timeouts) are deterministic. A wait timeout counts as an assertion, since the wait already absorbs slowness. The classifier reads the suite's output: an assertion line wins over an infra line, so mixed failures don't retry.

### D6 Smoke flows first
- **Problem:** `maestro test` runs every flow even after sign-in broke, so every later flow fails too.
- **Options:** (A) `smoke`-tagged flows first, the rest only after they pass; (B) stop at the first failing flow; (C) run everything.
- **Choice:** A. **Proposed by:** ai. **Chosen by:** human. **Impact:** med.
- **Rationale:** a broken core path costs about a minute. Stage 2 runs the remaining flows with `--exclude-tags smoke`. An app with no `smoke` flows runs a single stage, with a warning. With `include-tags` set (master passes `smoke`), only that stage runs.

### D7 PR side: drop the diff rule and the waiver
- **Problem:** `e2e / check` fails app changes that don't touch both suites, unless a waiver gives a reason nothing verifies.
- **Options:** (A) no PR e2e run; drop the diff rule and the waiver; keep the `testID` coverage check; (B) keep the diff rule, drop the waiver; (C) web Playwright on PRs that touch UI.
- **Choice:** A. **Proposed by:** ai (C first proposed, then withdrawn). **Chosen by:** human. **Impact:** med.
- **Rationale:** the failures that cost were iOS-only (run 50537516062: web and Android passed), so web on PRs would not have caught them. Web e2e already runs at CD before promote. The coverage check stays: it is cheap and makes new UI reach the suites. Phone smoke behind an `e2e` label is possible later, if CD smoke failures keep happening.

### D8 Every iOS e2e run has a device IPA
- **Problem:** with D3 there is no simulator, so a run without `e2e-app-ios-device` cannot test iOS.
- **Choice:** when e2e covers iOS, `cd_app.py build` always produces and uploads an iPhone-installable IPA (`<env>` when it is not store-signed, else `<env>-internal`), and fails the build, naming the missing profile, when the app has neither. **Proposed by:** ai. **Chosen by:** ai. **Impact:** med.
- **Rationale:** the failure belongs at build, where it is cheap and names the fix, not at e2e.

### D9 The ios job requires app-artifact
- **Problem:** without a simulator, the iOS `setup-command`/`build-command` path has nothing to build for.
- **Choice:** the ios job fails at once when `app-artifact` is empty and installs only `<app-artifact>-ios-device`. Android keeps its build path, since an APK installs on the phone. **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
- **Rationale:** every caller passes `app-artifact` from `cd.yml`; a clear error beats a build that can never be installed.

### D10 Device check on every wait loop
- **Problem:** a job waiting for a held phone could hang until its timeout if the phone is unplugged meanwhile.
- **Choice:** both jobs re-check the phones on each poll and fail with the reason as soon as none is usable or held. **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
- **Rationale:** D4 asks for a fast failure on an unusable phone; that holds during the wait too.

### D11 iOS "locked" is not detected
- **Problem:** D4 lists a locked phone as a reason, but `devicectl` does not report lock state reliably.
- **Choice:** iOS reports not paired, unavailable, not booted, Developer Mode off and not in the profile; a locked iPhone surfaces as a maestro-runner launch error. Android reports `not booted` separately. **Proposed by:** ai. **Chosen by:** ai. **Impact:** low. `revisit`
- **Rationale:** a check that can't be trusted would fail good runs.

### D12 Suite logic inline in both jobs, not a fetched script
- **Problem:** tasks 3.1-3.3 planned `scripts/e2e_failure.py`, but `e2e-maestro.yml` fetches no scripts today; a fetch at `scripts_ref` adds a network step and a version to keep in step.
- **Options:** (A) a fetched `scripts/e2e_failure.py`; (B) a composite action carrying the script; (C) the classifier, smoke staging and retry as one shell block in each native job, kept identical by a test.
- **Choice:** C. The block sits between `# >>> suite lib` markers; `scripts/test_e2e_maestro_suite.py` runs both copies against a stub `maestro`/`maestro-runner` and fails when they differ. **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
- **Rationale:** no new moving part; the test catches drift between the copies. Revisit if a third consumer appears.

### D13 Retry and staging details
- **Problem:** D5 and D6 leave open how many retries a staged run gets, what an unrecognised failure is, and where each stage writes.
- **Choice:** one retry per job, across stages; a failure with neither an infra nor an assertion pattern is not retried (D5 retries only infra); infra is read from `suite.log` and `report.xml` only, assertions also from the debug output, and an assertion wins; the smoke stage writes to `<artifact-path>/smoke/`, the rest to `<artifact-path>/`; a `test-command` runs in one stage and is classified the same way. Flows count as `smoke` by the `tags:` header of the files `config.yaml`'s `flows:` globs pick (else the top-level files). **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
- **Rationale:** a single retry bounds a bad phone's cost; unknown failures are more often real bugs than infra, and D1 asks for cheap failures.

### D14 No iOS simulator build at CD
- **Problem:** `cd_app.py build` still built `e2e-<env>` (an iOS simulator build) and uploaded `e2e-app-ios`, which no job reads since D3.
- **Choice:** iOS e2e builds only the device IPA (D8) and the `e2e-app-ios` upload is gone; `e2e-app-ios-device` must hold a file (`if-no-files-found: error`). Android keeps `e2e-<env>` when the run built no APK. **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
- **Rationale:** a 10-minute build nobody uses; every app already has an installable iOS profile (arami, giveandtake and starlog `master-internal`; aramiclaw's `master` is internal).
