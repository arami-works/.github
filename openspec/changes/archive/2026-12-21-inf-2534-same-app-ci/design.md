# Design: INF-2534 same CI for every app

## Context

Every app's `PR` workflow calls `ci.yml`, `db.yml`, `stories.yml`, `ota-check.yml`, `changeset-check.yml` and `decision-dispatch.yml` at `@v2`, plus `e2e-check.yml` from its own `E2E check` workflow. The differences on 2026-12-20:

| | arami | aramiclaw | giveandtake | starlog |
|---|---|---|---|---|
| typecheck | `check-types` | `check-types` | `check-types && check-openspec` | `check-types && check-openspec` |
| `stories:check` | — | — | yes | yes |
| `build` slot | — | Storybook + Figma parity + openspec | — | — |
| `db` generated types | — | — | yes (CLI 3.1.0) | — |
| extra job | — | `bridge` | — | — |

No app sets `node_version`, so `ci / gate` runs on Node 20.

## Decisions

### D1 Script contract and identical callers
- **Problem:** the checks an app runs depend on inputs in its own `pr.yml`, which drift.
- **Options:** (A) shared workflows call standard script names, `pr.yml`/`e2e-check.yml` identical to the template, kept in step by `callers-sync.yml`; (B) same checks, inputs kept per app; (C) copy the most complete app once.
- **Choice:** A. **Proposed by:** ai. **Chosen by:** human. **Impact:** high.
- **Rationale:** one place to change; app-specific work stays in the app's scripts, where a local `npm run` runs it the same way CI does. `callers-sync.yml` follows `hooks-sync.yml` (INF-2373).

### D2 Every check is required in every app
- **Problem:** arami has no OpenSpec, arami and aramiclaw hand-write stories, three apps have no generated types.
- **Options:** (A) typecheck+openspec required, generator and types optional; (B) everything required; (C) everything optional (skip when the script is missing).
- **Choice:** B. **Proposed by:** ai (A recommended). **Chosen by:** human. **Impact:** high.
- **Rationale:** "same CI" means the same guarantees in every app. The shared workflows therefore call the scripts without `--if-present`: a missing script fails the check. The one optional hook is `test:db`, which holds an app's own database-backed tests (aramiclaw's bridge poller), not a check other apps lack.

### D3 The stories generator lives in @aramiworks/expo-config
- **Problem:** `scripts/stories-gen.mjs` is copied in giveandtake and starlog; two more copies would drift.
- **Options:** (A) a bin in `@aramiworks/expo-config`; (B) copy it into arami and aramiclaw; (C) fetch it from this repo in `stories.yml`.
- **Choice:** A. **Proposed by:** ai. **Chosen by:** human. **Impact:** med.
- **Rationale:** one versioned, tested copy, run the same way locally and in CI; apps get fixes with a dependency bump, as with the ESLint preset (INF-2523).

### D4 Node 24 for CI
- **Problem:** `ci.yml` installs on Node 20 and `changeset-version.yml` on Node 22; current dependencies (`@firebase/*` and others) require Node >= 24, so `npm ci` prints dozens of `EBADENGINE` warnings and CI tests a Node the apps don't support.
- **Choice:** default `node_version` 24 in `ci.yml` and Node 24 in `changeset-version.yml`, matching `stories.yml` and `ota-check.yml`. The "Use the npm the repo pins" step stays. **Proposed by:** ai. **Chosen by:** human. **Impact:** med.
- **Rationale:** callers that need another version still set `node_version`. CD (`cd.yml`) stays on its own version (out of scope).

## Risks

- A missing script fails a required check (D2): each app's PR that adopts the contract must land before the `v2` release that changes the defaults, or the next PR in that app goes red. Order: app PRs (which still pass explicit inputs) → shared defaults release → `callers-sync` PRs that drop the inputs.
- Node 24 may surface new failures in design or foundation; their PRs are checked against the branch before the release.
