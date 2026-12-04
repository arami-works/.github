## Why

arami, stock-tracker and ui each ran Maestro e2e with their own setup and Maestro versions, and arami's Android suite rarely finished because pushes cancelled it ([INF-1908](https://linear.app/jaemincheun/issue/INF-1908)).

## What Changes

- Add `.github/workflows/e2e-maestro.yml` (`workflow_call`): one job per platform (`android`, `ios`, `web`), device boot owned by the workflow, caller command hooks, pinned Maestro, no cancel-in-progress, failure artifacts.
- arami calls it for `android,ios`.
- Original plan kept as `plan.md` in this change.

## Capabilities

### New Capabilities

- `e2e-maestro`: shared Maestro UI e2e for Android, iOS and web.

### Modified Capabilities

None.

## Impact

New reusable workflow; callers opt in. Runner defaults changed later (INF-1983 D33, D36).
