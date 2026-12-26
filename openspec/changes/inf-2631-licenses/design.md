## Decisions

### D1: An allow-list of today's licences

- **Problem:** what the check enforces.
- **Options:** A, deny strong copyleft only; B, an allow-list of every licence shipped today; C, B as a
  warning.
- **Choice:** B. It catches any new licence type, including custom or commercial ones, and passes
  today. The LGPL (`sharp`), MPL (`lightningcss`) and FSL (`@sentry/cli`) entries are build tools;
  the one shipped asset, Pretendard, is OFL.
- **Proposed by:** ai. **Chosen by:** human. **Impact:** med.

### D2: Read the lockfile, not a licence tool

- **Problem:** where licences come from.
- **Choice:** `package-lock.json` records each package's `license`; production means not `dev`
  (`devOptional` counts, since those can install in production). An entry without one (`exit@0.1.2`
  declares the old `licenses` list) is read from `node_modules` after the install. No new tool, no
  network, under a second.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.

### D3: A slot in `ci / gate`, only when the lockfile changes

- **Problem:** where it runs.
- **Choice:** a `licenses` slot, like `expo-deps`, on PRs that change `package-lock.json` in
  `working_directory`, so it needs no new required check and skips PRs that cannot change licences.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.

### D4: SPDX expressions

- **Choice:** `OR` passes when one side is allowed, `AND` when every side is, `AND` binding tighter;
  `X WITH exception` counts as X. An expression the parser cannot read fails, naming it.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.

### D5: Fail closed (commit security review)

- **Problem:** the review found three ways to pass without a real check: an unknown lockfile format
  read as an empty tree, lockfile metadata trusted over what is installed (an npm alias
  `@aramiworks/x` -> `npm:gpl-pkg` looked exempt), and `npm-shrinkwrap.json`, which npm installs
  from ahead of `package-lock.json`, was never read.
- **Choice:** only `lockfileVersion` 2 or 3 with a root `packages` entry is read, else the slot
  fails; the installed `package.json` wins over the lockfile entry; the exemption needs the path,
  the lockfile `name` and the installed `name` all under `@aramiworks/`; the slot triggers on and
  reads `npm-shrinkwrap.json` when it exists. A PR that deletes the lockfile already fails, since
  `npm ci` refuses to install.
- **Proposed by:** ai (security review). **Chosen by:** ai. **Impact:** low.
