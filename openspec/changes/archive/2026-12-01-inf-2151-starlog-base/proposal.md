## Why

A review of starlog's and the shared workflows found unneeded jobs, noise on main, a broken decision log and no iOS build; starlog becomes the template every repo copies ([INF-2151](https://linear.app/jaemincheun/issue/INF-2151)).

## What Changes

- Shared v1.7.0: `ci.yml` migrations slot; `cd.yml` plan guards, nothing-ticked failure, latest-tag resolution; release gate proof from target jobs; decision dispatch by branch prefix; notify skips; wiki early exit; `bump` job name.
- Caller templates `fixtures/callers/{pr,main,develop,production}.yml` and `self.yml` cases.
- starlog and design adopt the templates.
- Original plan kept as `plan.md` in this change.

## Capabilities

### New Capabilities

- `decision-dispatch`: send merged decision PRs to engineering-log.
- `caller-templates`: the four caller workflows repos copy.

### Modified Capabilities

- `ci-gate`: migrations check.
- `cd`: develop guards and production tag resolution.

## Impact

`@v1` callers kept working (D14); starlog and design on the new callers.
