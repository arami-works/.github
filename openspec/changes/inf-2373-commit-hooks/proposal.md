## Why

Lint and format errors reach CI minutes after they are made, and the agent never sees the errors its own edits cause: `~/.claude/hooks/lint.py` prints them and exits 0. No repo has a commit hook. Pillar 2 of harness engineering: the checks enforce themselves, fixes are silent, failures are loud ([INF-2373](https://linear.app/jaemincheun/issue/INF-2373)).

## What Changes

- Templates in `templates/hooks/`: husky hooks and `.lintstagedrc.json` for npm repos, a `.githooks/pre-commit` (ruff, shellcheck on staged files) for Python and shell repos.
- `hooks-sync.yml`: on a push to `main` that changes `templates/hooks/**`, opens one PR per org repo that overwrites the hook files, with auto-merge armed.
- `apply-rulesets.py`: admin bypass becomes `pull_request`, so nobody pushes to `main` directly.
- Org repos (aramiclaw, starlog, giveandtake, design, foundation; `.github` itself) adopt the hooks. Personal repos (`cheunjm/dotfiles`, `cheunjm/dotclaw`) get a one-time copy.
- dotfiles (outside this repo): `git-guard.py` denies hook bypasses, `lint.py` feeds errors back to the agent, `hooks.trustedOwners` lists `arami-works`.

## Capabilities

### New Capabilities

- `commit-hooks`: the hook templates, what they check, and how they reach each repo.

### Modified Capabilities

- None in shipped specs. Ruleset behavior lives in `scripts/apply-rulesets.py` and `CLAUDE.md`.

## Impact

Every commit in an org repo runs lint-staged or ruff on staged files. Admins can no longer push to `main` directly. CI is unchanged and stays the backstop.
