## Why

The private repos on GitHub Team have no push protection: GitHub's version of it for private repos is part of the paid Advanced Security add-on. A key committed in a PR reaches `main` and every clone unnoticed. The apps hold Supabase, Mixpanel, Firebase and store credentials.

## What Changes

- `ci.yml` gets a `Gitleaks` step on pull requests. It scans the commits the PR adds (merge base to head) with gitleaks 8.30.1 (pinned, checksum-verified binary). A finding fails `ci / gate`. The step runs on docs-only PRs too, since `paths_ignore` skips only the slots. Input `gitleaks` (default true).
- `templates/gitleaks.toml`: shared config, fetched at `scripts_ref`. It extends gitleaks' default rules and allowlists three values that are public by design: Figma file keys, Supabase CLI's local demo keys, and Firebase client config files.
- A repo silences one false positive with its fingerprint in `.gitleaksignore`.

## Impact

- Every repo calling `ci.yml@v2` (apps, template, design, foundation, .github) gets the scan with no caller change. No new required check.
- About 5 s per PR (download plus scan of the PR's commits).
- Measured on every repo's full history: 23 findings before the allowlists, all public values; 0 after.
