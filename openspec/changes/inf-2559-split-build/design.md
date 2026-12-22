## Context

Measured on 12 recent Develop runs (arami, aramiclaw, giveandtake, starlog): queueing only once (starlog 50738364252, two apps deploying at once); `e2e / android` is the longest job (24 to 34 min); each platform's e2e waits for both builds.

## Decisions

### D1: Split the build matrix before cutting e2e or adding runners

- **Problem:** Develop runs are slow, and the issue proposed a second Android e2e runner or smoke-only e2e on patch develops.
- **Options:** A, split `build` into one job per platform so each e2e waits only on its own build; B, smoke-only e2e on patch develops; C, a second Android e2e runner.
- **Choice:** A.
- **Rationale:** the only option that saves time without testing less. B weakens coverage and needs a release-gate decision; C helps only when two apps deploy at once (1 run in 12). Profile Android e2e before revisiting B.
- **Proposed by:** ai. **Chosen by:** human. **Impact:** med.

### D2: Share the steps through a YAML anchor

- **Problem:** two jobs need the same 350 lines of steps.
- **Options:** a YAML anchor; a composite action; a reusable workflow.
- **Choice:** anchor, with the platform in job-level `env.PLATFORM`.
- **Rationale:** `cd.yml` already shares `app_*` steps this way; a composite action or a reusable workflow would change the check names and the artifact context.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
