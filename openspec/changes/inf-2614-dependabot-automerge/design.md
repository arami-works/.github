## Context

Dependabot-triggered `pull_request` runs get a read-only `GITHUB_TOKEN` unless the workflow raises it with `permissions`, and they can read only Dependabot secrets, not Actions secrets (GitHub docs, "Dependabot on GitHub Actions"). A push made with `GITHUB_TOKEN` starts no workflows.

## Decisions

### D1: Which updates auto-merge: all in the apps, majors wait in `.github`
- **Options:** A) patch and minor everywhere; B) patch only; C) everything everywhere; A′) everything in the apps, majors wait in `.github`.
- **Choice:** A′. The gate is the required checks whatever the size. In the apps, typecheck, tests, stories and `ota / fingerprint` run against the new version, and a breaking major fails them and waits anyway. In `.github`, `self.yml` only dry-runs `cd.yml` and never drives a phone, so an action major can pass CI and break a real deploy for every app at once.
- No check covers how screens look: a design-app bump that changes visuals passes either way (screenshot tests are separate work).
- Proposed by: human (A′ after asking "why not for major too?") · Chosen by: human · Impact: med

### D2: The apps allow every `@aramiworks/*` package
- **Options:** A) keep `design-app` (and `expo-config`); B) every `@aramiworks/*`, grouped.
- **Choice:** B. One group opens one PR per app for each foundation release, and auto-merge lands it, so packages like `i18n` and `monitoring` stop being bumped by hand.
- Proposed by: ai · Chosen by: human · Impact: low

### D3: A job in the synced `pr.yml` with `GITHUB_TOKEN`
- **Options:** A) a job in each app's `pr.yml` using `GITHUB_TOKEN` raised to write; B) the same with the arami-bot App token copied into Dependabot secrets; C) an hourly sweep in `.github` with the arami-bot token.
- **Choice:** A. It runs as the PR opens, it is GitHub's documented pattern, and it rolls out through `callers-sync`. The job only reads metadata and calls `gh pr merge --auto`; it never checks out the PR. The cost: the merge starts no workflows, so the Version PR refreshes at the next push, which changes nothing, since a Dependabot PR adds no changeset.
- Proposed by: ai · Chosen by: human · Impact: med

### D4: The reusable workflow declares no permissions
- **Choice:** a called job cannot be granted more than its caller's job, so a `permissions:` block asking for write would fail the read-only self-tests at startup. The caller's `automerge` job grants `contents: write` and `pull-requests: write`.
- Proposed by: ai · Chosen by: ai · Impact: low

### D5: Two `.github` PRs, caller after the release
- **Choice:** the reusable workflow ships in a `v2` release first; the `pr.yml` template changes in a second PR. `callers-sync` opens the app PRs as soon as the template merges, and an app `pr.yml` naming a workflow `@v2` does not have yet fails to start, blocking every PR there.
- Proposed by: ai · Chosen by: ai · Impact: med

### D6: Each run revokes first, then decides for its own head
- **Problem:** Dependabot can rewrite an open PR (a grouped PR grows a major). Auto-merge turned on for the earlier head would merge the new one on the old decision, and a run that fails or is cancelled before deciding would leave it on (security review of #418).
- **Choice:** every run on a real PR first turns auto-merge off if it is on (the step fails if it cannot read or change it), then turns it back on only for a `merge` decision, tied to the judged head with `--match-head-commit`. One run per PR at a time, newest wins.
- **Not done:** making `automerge / merge` a required check. It would close the seconds-long window between a push and the revoke, but the required checks take minutes to report on the new head, and adding a check to every ruleset is a wider change. Revisit if a Dependabot PR ever merges on a stale decision.
- Proposed by: ai · Chosen by: ai · Impact: med · revisit
