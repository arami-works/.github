# starlog as the base for every repo's workflows

## Background and constraints
A review of starlog's workflows, then of the shared ones (decisions.md), found jobs nobody needs (Branches, Labels, the develop button's `cut`, two status jobs), noise on main (wiki and Version merges re-running everything), a decision log that had been broken for two days, and starlog never building iOS. starlog becomes the template every repo copies.

Constraints: `@v1` callers must keep working (D14); the check names `ci / gate` and `changeset / check` and the job id `cd` stay; the production gate must still accept develop deploys made before this change.

## Scope
**In scope**
- Shared (v1.7.0): `ci.yml` migrations slot; `cd.yml` plan guards, nothing-ticked failure, latest-tag resolution, no status jobs, `e2e_platforms` default; release gate proof from target jobs and `develop.yml`; decision dispatch by branch prefix; notify skips; wiki early exit; `bump` job name.
- Caller templates `fixtures/callers/{pr,main,develop,production}.yml`, `self.yml` cases, `CLAUDE.md`.
- `engineering-log`: the `receive-entry` owner check.
- starlog and design on the new callers.

**Out of scope** (will not do)
- v2 removals (D14), renaming shared files (D1).
- aramiclaw, giveandtake, agentmeter, conventions callers: later, one PR each.
- Rulesets: private repos need GitHub Pro.

## Stage goals
1. Shared v1.7.0. Done when: `self.yml` is green including new cases, unit tests pass, the release is tagged and `v1` moved.
2. engineering-log. Done when: a merged `feat/` PR produces a decision entry.
3. starlog. Done when: four workflows on `main`, `Develop` with nothing ticked fails in `plan`, and `Develop` with web only deploys.
4. design. Done when: two workflows on `main`, a PR publishes a snapshot, Storybook deploys develop on the merge.

## Verification
- `python3 -m unittest discover -s scripts -p "test_*.py"`; `actionlint`.
- `self.yml` dry-runs `cd.yml` for develop (guards, nothing ticked) and master (latest tag).
- After each repo merge: press or push and read the run's jobs.

## Assumptions
- The Studio runners for starlog (`mac-studio-starlog`, `-android`, `-ios`) stay online.
- starlog's iOS signing credentials exist in EAS; if the first iOS build fails, Android still finishes.

## Terms
- **Tested commit:** the newest commit in a release's first-parent history that a develop button run deployed.

## Later
- v2: remove the deprecated workflows and inputs.
- Move aramiclaw, giveandtake, agentmeter and conventions to the templates.
- starlog Storybook (INF-1988).
