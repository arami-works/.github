# Commit Hooks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Lint and format errors are fixed or stopped at commit time in every org repo, and the agent sees its own lint errors right after each edit.

**Architecture:** Templates in `arami-works/.github/templates/hooks/` are pushed whole to each org repo by `hooks-sync.yml`. npm repos run husky → lint-staged; Python/shell repos run a tracked `.githooks/pre-commit` through the global `_chain`. dotfiles hardens the agent side (`git-guard.py`, `lint.py`) and the trust list. GitHub guards `main` (admin bypass `pull_request`).

**Tech Stack:** husky 9.1.7, lint-staged 17.7.0, POSIX sh, Python 3.12 (`unittest`), ruff, shellcheck, GitHub Actions.

**Spec:** `openspec/changes/inf-2373-commit-hooks/design.md` (decisions D1-D10).

## Global Constraints

- Block only what CI blocks: eslint errors, prettier, ruff check, ruff format, `shellcheck -S warning`. Never `--max-warnings`. Never typecheck or tests in a commit hook (D2).
- Success prints nothing. Failure prints the tool's error output only (lint-staged `--quiet`).
- Hooks only touch staged files; fixed files are re-staged.
- `.husky/pre-push` and `.husky/commit-msg` must `exec ~/.git-hooks/<hook> "$@"` when that file is executable, else exit 0 (D1).
- The sync never edits `package.json` or any file it does not own (D5).
- Every PR: Conventional Commit `type(scope): [INF-2373] ...`, a changeset in repos with `.changeset/config.json` (empty for CI/tooling), draft first, test before ready.
- Pins: `husky@^9.1.7`, `lint-staged@^17.7.0` as devDependencies; `"prepare": "husky"`.

## Review Focus

- Commit with nothing staged that matches a glob → hook exits 0, prints nothing. (Task 2 test `test_python_hook_no_matching_files`)
- File names with spaces in a Python repo → hook still checks and re-stages them. (Task 2 test `test_python_hook_path_with_space`)
- Partially staged file (unstaged hunks) → only the staged content is linted and unstaged hunks survive. lint-staged handles this for npm; the Python hook must refuse to auto-fix a partially staged file and only report. (Task 2 test `test_python_hook_partial_stage_reports_only`)
- `HUSKY=0 git commit` hidden behind `env`, `bash -c`, or a chain (`cd x && HUSKY=0 git commit`) → still blocked. (Task 5 tests)
- `lint.py` on a file whose errors pre-date the edit, in a repo with no ruff/eslint config → no report, exit 0. (Task 6 test `test_no_repo_config_is_silent`)

---

### Task 1: Ruleset admin bypass only through PRs (D3)

**Files:**
- Modify: `scripts/apply-rulesets.py:52-58` (`bypass_mode`), docstring line 8
- Test: `scripts/test_apply_rulesets.py:103-104`
- Modify: `CLAUDE.md` (Secrets and rulesets: "repository admins can bypass" → "repository admins can bypass only through a pull request")

- [x] **Step 1:** Change the expected payload in `test_apply_rulesets.py` to `"bypass_mode": "pull_request"`.
- [x] **Step 2:** Run `python3 -m unittest scripts/test_apply_rulesets.py -v`. Expected: FAIL on the bypass assertion.
- [x] **Step 3:** Set `"bypass_mode": "pull_request"` in `apply-rulesets.py`; update the docstring and `CLAUDE.md`.
- [x] **Step 4:** Re-run the test. Expected: PASS. Run `python3 scripts/apply-rulesets.py --all --dry-run`; expected: every repo shows `pull_request`.
- [x] **Step 5:** Commit `fix(rulesets): [INF-2373] let admins bypass only through a pull request`.

### Task 2: Hook templates (D1, D2, D5, D8)

**Files:**
- Create: `templates/hooks/npm/.husky/pre-commit`, `.husky/pre-push`, `.husky/commit-msg`, `.lintstagedrc.json`
- Create: `templates/hooks/npm-workspaces/` (same three husky files, `.lintstagedrc.mjs`)
- Create: `templates/hooks/python/.githooks/pre-commit`
- Test: `scripts/test_hook_templates.py`

**Interfaces:**
- Produces: the three template kinds `npm`, `npm-workspaces`, `python`; each is a directory whose tree is copied verbatim to the repo root. Task 3 relies on these names and paths.

Content pinned by the spec:
- `.husky/pre-commit`: `npx --no-install lint-staged --quiet`. If `node_modules/.bin/lint-staged` is missing, print `pre-commit: run npm install first` to stderr and exit 1.
- `.husky/pre-push`, `.husky/commit-msg`: `[ -x "$HOME/.git-hooks/<name>" ] && exec "$HOME/.git-hooks/<name>" "$@"`, then `exit 0`. pre-push must pass stdin through (exec does).
- `.lintstagedrc.json` (npm): `"*.{ts,tsx,js,jsx,mjs,cjs}": ["eslint --fix", "prettier --write"]`, `"*.{md,json,yml,yaml,css}": "prettier --write"`.
- `.lintstagedrc.mjs` (npm-workspaces): prettier on the same globs from the root; for `*.{ts,tsx}`, group files by workspace (`packages/<name>/` or `apps/<name>/`) and emit one `npm exec --workspace <dir> -- eslint --fix <files>` per group; files outside a workspace get no eslint.
- `.githooks/pre-commit` (python): staged files from `git diff --cached --name-only -z --diff-filter=ACMR`; `*.py` → `ruff format` then `ruff check --fix`, then `ruff check` must pass; `*.sh` and shebang shell files → `shellcheck -S warning`; fully staged fixed files are `git add`-ed again; a partially staged file (also in `git diff --name-only`) is checked with `--diff`/`--no-fix` only and never rewritten. Missing `ruff`/`shellcheck` → skip that tool with one stderr line. Silent on success.

- [x] **Step 1: Write failing tests** in `scripts/test_hook_templates.py` (each builds a temp git repo, copies the template, stages files, runs the hook with `subprocess.run`):
  - `test_python_hook_fixes_and_restages`: staged `a.py` with `x=1` → exit 0, empty stdout/stderr, `git show :a.py` is `x = 1\n`.
  - `test_python_hook_blocks_unfixable`: staged `a.py` containing `print(y)` (F821) → exit 1, stderr contains `F821`.
  - `test_python_hook_no_matching_files`: only `README.md` staged → exit 0, no output.
  - `test_python_hook_path_with_space`: `my file.py` badly formatted → fixed in the index.
  - `test_python_hook_partial_stage_reports_only`: `a.py` with a formatting issue staged, plus an unstaged hunk → exit 1, working-tree unstaged hunk still present.
  - `test_shell_hook_blocks_shellcheck_warning`: staged `s.sh` with `echo $1` (SC2086) → exit 1.
  - `test_husky_forward_runs_global_hook`: `HOME` set to a temp dir whose `.git-hooks/pre-push` writes its args and stdin to a file → `.husky/pre-push origin url` with stdin `refs` produces that file with both.
  - `test_husky_forward_without_global_hook`: empty temp `HOME` → exit 0.
  - `test_lintstaged_workspace_grouping`: run `node -e` importing `.lintstagedrc.mjs` and calling the `*.{ts,tsx}` function with `["packages/a/x.ts","packages/b/y.tsx","scripts/z.ts"]` → exactly two commands, one per workspace, none for `scripts/z.ts`. Skip if `node` missing.
- [x] **Step 2:** Run `python3 -m unittest scripts/test_hook_templates.py -v`. Expected: FAIL (files missing).
- [x] **Step 3:** Write the templates; mark the hook files executable (`git update-index --chmod=+x`).
- [x] **Step 4:** Re-run. Expected: PASS. Run `shellcheck -S warning templates/hooks/*/.husky/* templates/hooks/python/.githooks/pre-commit`; expected: clean.
- [x] **Step 5:** Commit `feat(hooks): [INF-2373] add commit hook templates`.

### Task 3: Sync script and workflow (D4, D5, D9)

**Files:**
- Create: `scripts/sync_hooks.py`, `scripts/test_sync_hooks.py`
- Create: `.github/workflows/hooks-sync.yml`
- Modify: `CLAUDE.md` (a paragraph after `agent-rules-sync.yml`)

**Interfaces:**
- Consumes: template kinds from Task 2.
- Produces: `python3 scripts/sync_hooks.py --templates <dir> --kind <npm|npm-workspaces|python> --repo <path>`: copies every file of `<templates>/<kind>` into `<repo>` byte for byte, keeping the exec bit; prints one changed path per line, nothing when identical; exit 0. Never deletes files.

- [x] **Step 1: Failing tests** in `scripts/test_sync_hooks.py`: `test_copies_new_files_with_mode` (exec bit kept), `test_identical_prints_nothing`, `test_overwrites_drifted_file` (prints that path), `test_leaves_other_files_alone` (`package.json` untouched), `test_unknown_kind_exits_2`.
- [x] **Step 2:** Run `python3 -m unittest scripts/test_sync_hooks.py -v`. Expected: FAIL.
- [x] **Step 3:** Implement `sync_hooks.py` (stdlib only: `pathlib`, `shutil.copy2`, `filecmp.cmp(shallow=False)`).
- [x] **Step 4:** Re-run. Expected: PASS.
- [x] **Step 5:** Write `hooks-sync.yml`, modelled on `agent-rules-sync.yml`: triggers push to `main` on `templates/hooks/**`, `scripts/sync_hooks.py`, the workflow itself, plus `workflow_dispatch`; matrix `include` of `{repo, kind}`: aramiclaw/npm, starlog/npm, giveandtake/npm, foundation/npm, design/npm-workspaces, .github/python; empty changeset `hooks-sync-<sha7>.md` when anything changed; `peter-evans/create-pull-request` (same pin) on branch `chore/hooks-sync`, title `chore(hooks): sync commit hooks from arami-works/.github`; then `gh pr merge <url> --auto --squash` with the bot token (step skipped when no PR). `fail-fast: false`, concurrency group `hooks-sync`.
- [x] **Step 6:** `actionlint .github/workflows/hooks-sync.yml`. Expected: clean.
- [x] **Step 7:** Commit `feat(hooks): [INF-2373] sync commit hooks to org repos`.

### Task 4: `.github` adopts its own hook, spec, PR

**Files:**
- Create: `.githooks/pre-commit` (copy of `templates/hooks/python/.githooks/pre-commit`)
- Create: `openspec/changes/inf-2373-commit-hooks/specs/commit-hooks/spec.md` (ADDED requirements, one per Global Constraint plus sync behavior, with scenarios)
- Create: `.changeset/inf-2373-commit-hooks.md` (empty)

- [x] **Step 1:** Copy the hook; run `python3 scripts/sync_hooks.py --templates templates/hooks --kind python --repo .`; expected: no output.
- [x] **Step 2:** Write the spec delta; run `openspec validate inf-2373-commit-hooks --strict`. Expected: valid.
- [x] **Step 3:** Run every test: `python3 -m unittest discover -s scripts -p "test_*.py"`. Expected: OK.
- [x] **Step 4:** Commit `docs(openspec): [INF-2373] commit-hooks spec`; push; open draft PR; after Task 7 is live locally, make a bad commit in the worktree to prove the hook runs; mark ready; watch CI; merge.

### Task 5: git-guard blocks hook bypasses (D6) — dotfiles

**Files:**
- Modify: `agents/hooks/git-guard.py` (new `check_hook_bypass(tokens: list[str]) -> str | None`, called in `check_segment` before `_strip_prefix`)
- Test: `agents/tests/test_git_guard.py`

Blocks: `git commit` with `--no-verify` or a short-flag cluster containing `n` (`-n`, `-an`); any `HUSKY=0` assignment before a command (including after `env`); `git -c core.hooksPath=...` and `--config-env` setting `core.hooksPath`; `git config core.hooksPath` writes and `GIT_CONFIG_PARAMETERS` containing `core.hooksPath`. Reason text: `Skipping git hooks is blocked. Fix what the hook reported, then commit again.` `git push --no-verify` is blocked too (it skips the pre-push guard). Not blocked: `git commit -m "x -n"` (the `-n` is the message), `git config --get core.hooksPath`.

- [x] **Step 1: Failing tests:** `test_blocks_commit_no_verify`, `test_blocks_commit_n_cluster` (`git commit -an -m x`), `test_blocks_husky_zero` (`HUSKY=0 git commit -m x`), `test_blocks_husky_zero_env` (`env HUSKY=0 git commit -m x`), `test_blocks_husky_zero_in_chain` (`cd a && HUSKY=0 git commit -m x`), `test_blocks_husky_zero_bash_c`, `test_blocks_hookspath_override` (`git -c core.hooksPath=/dev/null commit -m x`), `test_blocks_config_hookspath_write`, `test_blocks_push_no_verify`, `test_allows_message_with_dash_n`, `test_allows_config_get_hookspath`, `test_allows_plain_commit`.
- [x] **Step 2:** `python3 -m unittest agents/tests/test_git_guard.py -v`. Expected: new tests FAIL.
- [x] **Step 3:** Implement. `-m`/`-F`/`-C`/`-c` values in `git commit` args are skipped when scanning flags.
- [x] **Step 4:** Re-run. Expected: PASS.
- [x] **Step 5:** Commit `feat(hooks): [INF-2373] block skipping git hooks in git-guard`.

### Task 6: lint.py feeds errors back (D7) — dotfiles

**Files:**
- Modify: `agents/hooks/lint.py` (docstring; `main` exit path; `lint_python`, `lint_js`)
- Test: create `agents/tests/test_lint_hook.py`

Behavior: when `error` is set, write `Lint issues in <basename>:\n<error>` to stderr and `sys.exit(2)`. The missing-tool warning keeps stdout + exit 0. Python reports only if `find_up` finds `pyproject.toml` with `[tool.ruff]`, `ruff.toml` or `.ruff.toml`. JS reports eslint only if an `eslint.config.*` exists up the tree, and keeps only `tsc` lines that start with the edited file's path relative to the tsconfig dir. Shell and JSON unchanged in what they report. Formatting fixes stay silent.

- [x] **Step 1: Failing tests** (run the hook as a subprocess with a JSON event on stdin, temp dirs): `test_python_error_exits_2_on_stderr` (ruff.toml present, `print(y)`), `test_clean_file_is_silent` (exit 0, no output), `test_no_repo_config_is_silent` (no ruff config, `print(y)` → exit 0, no output), `test_format_only_is_silent` (`x=1` → rewritten, exit 0), `test_shell_error_exits_2`. Skip when `ruff`/`shellcheck` missing.
- [x] **Step 2:** `python3 -m unittest agents/tests/test_lint_hook.py -v`. Expected: FAIL.
- [x] **Step 3:** Implement.
- [x] **Step 4:** Re-run. Expected: PASS. Then live (Sync applies the hook only after merge, so test the worktree copy) by piping a synthetic event: `echo '{"tool_name":"Edit","tool_input":{"file_path":"<tmp>/a.py"}}' | python3 agents/hooks/lint.py; echo $?` → `2`.
- [x] **Step 5:** Commit `fix(hooks): [INF-2373] show lint errors to the agent`.

### Task 7: Trust list, dotfiles' own hook, worktree npm install (D3, D8, D10) — dotfiles

**Files:**
- Modify: `dot_gitconfig:8` → `trustedOwners = cheunjm arami-works`
- Modify: `agents/tests/test_git_chain_hook.py:19` and add `test_trusts_arami_works_origin`
- Create: `.githooks/pre-commit` (copy of the python template)
- Modify: `agents/rules/workflow/no-edits-on-main.md` (after `git worktree add`: "If the repo has `package.json`, run `npm install` in the worktree before the first commit, so its hooks are installed.")

- [x] **Step 1:** Add the failing chain test (origin `https://github.com/arami-works/x.git`, hook identical to origin → hook runs). Run `python3 -m unittest agents/tests/test_git_chain_hook.py -v`; expected: FAIL.
- [x] **Step 2:** Change both trust lists. Re-run; expected: PASS.
- [x] **Step 3:** Copy the hook; run the full suite `python3 -m unittest discover -s agents/tests`; expected: OK.
- [x] **Step 4:** Commit `fix(git): [INF-2373] trust arami-works hooks and add dotfiles pre-commit`. Push Tasks 5-7 as one dotfiles PR (or a 3-layer stack if review prefers), draft → test → ready → CI → merge → watch the Sync run.

### Task 8: dotclaw one-time copy (D10)

- [x] Copy `templates/hooks/python/.githooks/pre-commit` into `cheunjm/dotclaw` (`~/.openclaw` worktree), commit `chore(hooks): [INF-2373] add pre-commit hook`, PR, merge. Verify: a staged badly formatted `.py` is fixed silently on commit.

### Task 9: Adoption PRs in the npm repos

For each of aramiclaw, starlog, giveandtake, foundation (`npm`) and design (`npm-workspaces`), in a worktree:

- [x] **Step 1:** `npm install -D husky@^9.1.7 lint-staged@^17.7.0`; add `"prepare": "husky"` to scripts.
- [x] **Step 2:** `python3 <.github>/scripts/sync_hooks.py --templates <.github>/templates/hooks --kind <kind> --repo .` (so the first sync later is a no-op).
- [x] **Step 3:** `npm run lint` and `npm run format:check` must pass before the hook goes in; fix any red first in the same PR.
- [x] **Step 4:** Verify: (a) stage a badly formatted `.ts` → commit succeeds, file fixed, no output; (b) stage a `.ts` with an eslint error → commit fails with the error; (c) `git push origin HEAD:main` from the worktree is refused by the forwarded global hook.
- [x] **Step 5:** Commit `chore(hooks): [INF-2373] add husky and lint-staged`, changeset (patch, or empty for design if no release note), PR, CI, merge.

### Task 10: Roll out and close

- [x] After Task 1 merges: `python3 scripts/apply-rulesets.py --all`; check one repo with `gh api repos/arami-works/starlog/rulesets` → `bypass_mode: pull_request`.
- [x] After Tasks 3 and 9 merge: dispatch `hooks-sync.yml`; expected: every matrix job ends with no PR (already in sync). Then edit a comment in a template in a small PR; expected after merge: one PR per repo, auto-merge armed, merged when green.
- [x] Archive the OpenSpec change, close [INF-2373](https://linear.app/jaemincheun/issue/INF-2373), save the outcome to Mem0.
