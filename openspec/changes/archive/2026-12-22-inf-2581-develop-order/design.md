## Decisions

### D1: Skip every target when the commit is older than the last develop deploy

- **Problem:** a Develop run queued behind a newer deploy publishes older code when it starts.
- **Options:** A, skip every target (green run, `Nothing deployed`, the INF-2263 pattern); B, skip only the targets the newer run deployed; C, warn only.
- **Choice:** A.
- **Rationale:** older code silently replacing newer code is worse than the rare wish to redeploy old code, which has a revert commit or the Rollback button. No new input, so no caller change for the behaviour itself.
- **Proposed by:** ai. **Chosen by:** human. **Impact:** med.

### D2: Fail open on develop

- **Problem:** the check reads Actions runs. The app repos are private and their develop callers grant only `contents: read`, so the API answers 403 until each caller adds `actions: read`.
- **Options:** fail closed (as the master gate does); warn and deploy.
- **Choice:** warn and deploy, on any API error.
- **Rationale:** develop is a test channel and this check is a safety net. Failing closed would stop every app's Develop button until five caller PRs merge, and on every GitHub API blip after that. The master gate stays fail-closed.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.

### D3: Compare with GitHub's compare API, not git history

- **Problem:** develop's plan has no full-history checkout.
- **Choice:** `repos/{repo}/compare/{sha}...{last}`; `ahead` means the last deploy is newer. `behind`, `diverged` and `identical` deploy.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
