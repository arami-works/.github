## Context

Today the only hard gate is CI (`ci / gate`) plus the `default-branch` rulesets. The global `~/.git-hooks` (dotfiles, `core.hooksPath`) runs a repo's tracked `.githooks/<hook>` through `_chain`, but no repo has one, and `hooks.trustedOwners` lists `aramiworks` instead of `arami-works`, so org repos would be skipped anyway. `~/.claude/hooks/lint.py` lints after every Edit/Write but prints to stdout and exits 0, which Claude Code does not show the model.

Repos: aramiclaw, starlog, giveandtake (Expo; prettier, `expo lint`), design (npm workspaces; prettier at the root, eslint per package), foundation (lint, typecheck, format:check); `.github`, `cheunjm/dotfiles`, `cheunjm/dotclaw` are Python and shell. conventions and engineering-log have no code.

## Goals / Non-Goals

**Goals**
- A commit that CI would fail on lint or format is fixed or stopped at commit time, on any machine that ran `npm install`.
- The agent sees its own lint errors right after the edit and fixes them, with no human step.
- Silent on success; a failure prints the error and nothing else.
- Hook files cannot drift between org repos.

**Non-Goals**
- Typecheck and tests at commit time (too slow; CI keeps them).
- Stricter rules than CI (warnings do not block).
- Syncing `cheunjm/*` repos.

**Anti-goals**
- Any setup where a local hook can stop `~/.git-hooks` (main push guard, commit-msg) from running on Jace's Macs.
- A hook that blocks on errors the commit did not touch.

## Decisions

Each was put to Jace in a grilling session on 2026-12-10/11; proposed by ai, chosen by human unless noted.

- **D1 Husky + lint-staged for npm repos** (impact high). Options: tracked `.githooks` via `_chain` (works only where dotfiles are installed), husky (self-installs on `npm install`), lefthook (overridden by the global `core.hooksPath`). Chose husky so cloud sessions and other machines get the hook. Husky sets a repo-local `core.hooksPath`, which bypasses `~/.git-hooks`; `.husky/pre-push` and `.husky/commit-msg` hand off to `~/.git-hooks/<hook>` when it exists, so the global guards keep running.
- **D2 Block only what CI blocks** (impact med). eslint errors and prettier; `--max-warnings` is not set. Making warnings block is a separate decision for CI and the hook together.
- **D3 GitHub guards `main`** (impact high). Husky's `.husky/_` exists only after `npm install`; a fresh worktree runs no hooks at all, including the forwarded pre-push guard, and the ruleset's admin bypass was `always`. The bypass becomes `pull_request` in `apply-rulesets.py`, so no one pushes to `main` directly. Worktree setup also runs `npm install` where that is cheap.
- **D4 A sync workflow, not hand copies** (impact med). Jace: always pick the safe measure. `hooks-sync.yml` opens a PR per org repo when `templates/hooks/**` changes on `main`, modelled on `agent-rules-sync.yml`.
- **D5 The sync owns whole files only** (impact med). `.husky/pre-commit`, `.husky/pre-push`, `.husky/commit-msg`, `.lintstagedrc.json` (npm), `.githooks/pre-commit` (Python/shell). It never edits `package.json`; devDependencies and `"prepare": "husky"` are added once per repo by hand and bumped by dependabot. design gets a variant with a config per workspace package.
- **D6 git-guard blocks hook bypasses** (impact med). Deny `git commit --no-verify` / `-n`, `HUSKY=0`, and `core.hooksPath` overrides in Bash commands, with a test per form. In dotfiles `agents/hooks/`, so Codex gets it too. Jace's own terminal is not affected.
- **D7 lint.py feeds errors back** (impact high). Unfixable errors go to stderr with exit 2, so Claude sees them after the edit. Only the edited file, only with the repo's own linter config (no config, no report), nothing printed when clean. Formatting fixes stay silent.
- **D8 Python and shell repos use `.githooks/pre-commit` via `_chain`** (impact med). `ruff check --fix`, `ruff format`, `shellcheck -S warning` on staged files, re-staged when fixed. Fix `hooks.trustedOwners` to `cheunjm arami-works`. The `pre-commit` framework was ruled out: it installs into `.git/hooks`, which the global `core.hooksPath` overrides.
- **D9 Sync PRs auto-merge** (impact low). The bot arms auto-merge; GitHub merges when `ci / gate` and `changeset / check` pass. Each sync PR carries an empty changeset.
- **D10 Personal repos get a one-time copy** (impact low). `cheunjm/dotfiles` and `cheunjm/dotclaw` are outside the org app's reach and get the Python hook by hand, not synced.

## Risks / Trade-offs

- A repo where lint is already red would block every commit. Mitigation: each repo's setup PR runs `npm run lint` and `format:check` green first.
- `npx --no-install lint-staged` with no `node_modules` fails the commit with "npm install first". Acceptable: it only happens after `npm install` set up husky.
- Cloud sessions without dotfiles skip the forwarded global hooks; D3 keeps `main` safe there.
- The `_chain` hook in Python repos runs only on Jace's Macs; CI covers the rest.

## Open for the builder

- Exact lint-staged globs per repo (match each repo's `format`/`lint` scripts).
- How design's per-package configs are laid out (lint-staged picks the closest config).
- Which worktree-creation path gets the `npm install` step (D3).
