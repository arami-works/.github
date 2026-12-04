## Why

CI/CD was spread over per-repo workflows with an autofix loop, Node-only shared CI, no release tags for callers, and no shared deploy ([INF-1983](https://linear.app/jaemincheun/issue/INF-1983)).

## What Changes

- Remove `ci-autofix.yml`.
- Replace `ci-node.yml` with stack-agnostic `ci.yml` (presets, slot overrides, one `gate` job, fixtures and `self.yml` dogfooding).
- Version this repo with changesets: `vX.Y.Z` tags on Version PR merge and a floating major tag; callers pin `@v1`, later `@v2`.
- Secrets manifest and ruleset scripts; openwiki on its own Studio runner.
- Shared CD (`cd.yml`) behind develop and production buttons, `studio-lock` and `release-gate` actions, installed-app mode for e2e.
- v2: remove deprecated workflows and inputs.
- Original plan (with per-stage implementation tasks) kept as `plan.md` in this change.

## Capabilities

### New Capabilities

- `release-versioning`: changeset check, Version PR, release and major tags.
- `cd`: shared develop and production deploy.

### Modified Capabilities

- `ci-gate`: stack-agnostic presets and slot overrides in one job.
- `e2e-maestro`: Studio runners, Studio lock, installed builds and test accounts.

## Impact

Every caller repo; v2.0.0 released 2026-12-04.
