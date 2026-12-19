---
".github": patch
---

Shared CI installs the npm version a repo pins in `packageManager` before `npm ci`, so an npm 11 lockfile no longer fails with "Missing: typescript from lock file" on Node 20; `changeset / check` skips `openwiki/*` PRs.
