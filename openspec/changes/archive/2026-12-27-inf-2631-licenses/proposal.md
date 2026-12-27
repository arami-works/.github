## Why

Nothing checks the licences of the packages the apps ship (CI idea #5). A dependency under GPL,
AGPL, SSPL or a custom licence could reach a store build unnoticed.

## What Changes

- `ci.yml` gets a `licenses` slot (input `licenses`, default true): on a node-preset PR that changes
  `package-lock.json`, `scripts/licenses.py check` fails unless every production package carries a
  licence on its allow-list, the licences the seven node repos ship today.
- Adding a licence is a `.github` PR that edits `ALLOWED`.

## Impact

- Every repo that calls `ci.yml` with the node preset: the five apps, foundation and design. All
  seven pass today. Dependabot bumps are checked too, since they change the lockfile.
