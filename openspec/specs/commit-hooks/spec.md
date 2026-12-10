# commit-hooks Specification

## Purpose

Commit hooks in every org repo (templates in `templates/hooks/`) fix and check staged files at commit time, so lint and format errors are caught in seconds instead of in CI, without blocking on errors a commit did not add (INF-2373).

## Requirements

### Requirement: Commit hooks block only what CI blocks
The templates in `templates/hooks/` SHALL check staged files with the tools `ci / gate` runs (eslint, prettier, ruff check, ruff format, `shellcheck -S warning`) and SHALL NOT block on lint warnings, typecheck or tests.

#### Scenario: Unfixable lint error
- **WHEN** a staged Python file has an undefined name (ruff F821)
- **THEN** the Python hook exits 1 and prints the ruff error

#### Scenario: Shellcheck info finding
- **WHEN** a staged shell file has only an info-level finding (SC2086)
- **THEN** the commit is not blocked

### Requirement: Silent fixes
A hook SHALL fix what its tools can fix in a file that is new or clean on HEAD, re-stage the fixed file and print nothing when no error is left.

#### Scenario: Unformatted Python file
- **WHEN** `x=1` is staged in `a.py`
- **THEN** the hook exits 0 with no output and the index holds `x = 1`

#### Scenario: No matching files
- **WHEN** only `README.md` is staged
- **THEN** the Python hook exits 0 with no output

### Requirement: Files may not get worse than HEAD
The Python hook SHALL never rewrite a file that already had ruff or shellcheck issues (or was unformatted) on HEAD, and SHALL block it only when the staged version has more issues than HEAD. zsh and fish scripts SHALL NOT be shellchecked. File names SHALL be read with `-z` and passed to other tools as data.

#### Scenario: Edit next to old errors
- **WHEN** `old.py` had an undefined name on HEAD and the commit only adds a clean line
- **THEN** the hook exits 0 silently and the file is not reformatted

#### Scenario: New error in an old file
- **WHEN** the commit adds a second undefined name to `old.py`
- **THEN** the hook exits 1 and prints the ruff errors

#### Scenario: zsh script
- **WHEN** an extensionless `#!/bin/zsh` script is staged
- **THEN** it is not shellchecked

### Requirement: Partially staged files are never rewritten
The Python hook SHALL check a file with unstaged changes as it is staged and SHALL NOT modify it.

#### Scenario: Unformatted staged hunk with an unstaged hunk
- **WHEN** `a.py` has an unformatted staged line and a separate unstaged line
- **THEN** the hook exits 1 and both the working tree and the index are unchanged

### Requirement: Husky hands off to the global hooks
`.husky/pre-push` and `.husky/commit-msg` SHALL exec `$HOME/.git-hooks/<hook>` with the same arguments and stdin when it is executable, and exit 0 otherwise. `.husky/pre-commit` SHALL fail with `pre-commit: run npm install first` when `node_modules/.bin/lint-staged` is missing.

#### Scenario: Global pre-push present
- **WHEN** `.husky/pre-push origin url` runs with stdin `refs` and `~/.git-hooks/pre-push` exists
- **THEN** the global hook receives `origin url` and `refs`

#### Scenario: No global hooks
- **WHEN** `~/.git-hooks` does not exist
- **THEN** `.husky/pre-push` and `.husky/commit-msg` exit 0 silently

### Requirement: Workspace repos lint inside each package
The `npm-workspaces` lint-staged config SHALL run eslint once per `packages/*` or `apps/*` package that has staged `*.ts`/`*.tsx` files, through `npm exec --workspace <dir>`, and SHALL run no eslint for files outside a package.

#### Scenario: Files in two packages and the root
- **WHEN** `packages/a/x.ts`, `packages/b/y.tsx` and `scripts/z.ts` are staged
- **THEN** two eslint commands run, one per package, and none for `scripts/z.ts`

### Requirement: Hooks are synced to org repos
`hooks-sync.yml` SHALL, on a push to `main` that changes `templates/hooks/**` or on dispatch, overwrite each org repo's hook files with its template kind via `scripts/sync_hooks.py`, add an empty changeset, open or update a PR on `chore/hooks-sync` and turn on auto-merge. `sync_hooks.py` SHALL copy whole files with their exec bit, print each changed path, print nothing when in sync, and never touch files the template does not have.

#### Scenario: Drifted lint-staged config
- **WHEN** a repo's `.lintstagedrc.json` differs from the template
- **THEN** the sync PR restores it and `sync_hooks.py` prints `.lintstagedrc.json`

#### Scenario: Repo already in sync
- **WHEN** every hook file matches its template
- **THEN** no PR is opened

#### Scenario: package.json untouched
- **WHEN** a repo is synced
- **THEN** its `package.json` is unchanged
