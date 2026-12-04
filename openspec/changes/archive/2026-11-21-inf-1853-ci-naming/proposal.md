## Why

Check names across repos were inconsistent and stuttered (`notify / notify`), Mergify required checks had drifted from real job names, and each repo wrote its own lint/test jobs ([INF-1853](https://linear.app/jaemincheun/issue/INF-1853)).

## What Changes

- Name every check from our own workflows `<area> / <action>`, lowercase; app checks (Mergify, Codecov, Chromatic) stay as they are.
- A reusable Node CI with a `ci / gate` aggregate that callers require alongside `changeset / check`.
- Rename shared-workflow jobs to the vocabulary; per-repo callers rename theirs.
- Original plan kept as `plan.md` in this change.

## Capabilities

### New Capabilities

- `check-naming`: how shared workflow jobs and caller jobs combine into check names.
- `ci-gate`: the single required CI check.

### Modified Capabilities

None.

## Impact

Shared workflows and every caller repo. The reusable `ci-node.yml` this change planned was replaced by the stack-agnostic `ci.yml` (INF-1983 D5) and removed in v2; the gate contract carried over.
