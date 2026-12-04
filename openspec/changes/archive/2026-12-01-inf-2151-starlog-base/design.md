## Context

Migrated from `docs/specs/2026-12-01-INF-2151-starlog-base/decisions.md`. Decision numbers and tags are unchanged.


Numbers are never reused, renumbered or deleted. Reverse a decision by adding a new entry that supersedes it.

Decided one by one with Jace on 2026-11-30 and 2026-12-01, reviewing starlog's workflows first and the shared workflows second. Builds on INF-1983 (`openspec/changes/archive/2026-11-24-inf-1983-cicd-unification/`), whose four-workflow caller layout (#197, #198) stays.

### D1: Keep the four-workflow caller layout
- **Problem:** the review started from starlog's eleven separate caller files and proposed eight one-word files with shared files renamed to match in a v2. Meanwhile #197/#198 had already merged a layout of four callers (`Pull request`, `Main`, `Release develop`, `Release production`).
- **Options:** A: keep the four callers and apply this review's decisions inside them; B: eight separate callers and a v2 rename of the shared files.
- **Choice:** A. The shared files keep their names; no v2 rename. Removals of shared files wait for v2 so `@v1` callers never break.
- **Rationale:** both aim at fewer, clearer workflows, and four entries is fewer than eight. The four-workflow layout already shipped in v1.6.0.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** high

### D2: One-word workflow names, no repeated words
- **Problem:** names like `Release notes`, `Release candidate` and lines like `Migrations / migrations / scan` read poorly.
- **Options:** A: every workflow name is one word and no word repeats in a `Workflow / job / step` line; B: keep the current names.
- **Choice:** A. Callers: `PR` (`pr.yml`), `Main` (`main.yml`), `Develop` (`develop.yml`), `Production` (`production.yml`). Job ids that checks or the gate read stay: `ci`, `changeset`, `cd`.
- **Rationale:** Jace's rule. `PR` was picked by the AI as the one-word form of `Pull request`.
- **Proposed by:** human (rule), ai (names)
- **Chosen by:** human
- **Impact:** med

### D3: Migrations run inside `ci / gate`
- **Problem:** the migration scan was its own job and check, and the minor-changeset rule for contract migrations lived in the changeset check, so callers passed the same globs twice.
- **Options:** A: a `migrations` slot in `ci.yml` that runs the risk report, the destructive-change check and the minor-changeset rule; B: a second job in the PR workflow; C: keep the separate workflow.
- **Choice:** A, turned on by `migration_paths`. The report goes to the job summary instead of a PR comment. `changeset-check.yml` keeps `migration_paths` for v1 callers; new callers leave it unset.
- **Rationale:** one gate, no extra billed job, one place for every migration rule.
- **Proposed by:** human (inside Checks), ai (slot)
- **Chosen by:** human
- **Impact:** med

### D4: Labels fold into Decisions; fix the engineering log
- **Problem:** `auto-label` only adds the label `decision-dispatch` reads, and `engineering-log`'s `receive-entry` had failed (`source_repo is not a cheunjm repository`) or queued on every run since 2026-11-28.
- **Options:** A: dispatch by branch prefix (`feat/`, `fix/`) at merge and fix `engineering-log`; B: drop both; C: only fix `engineering-log`.
- **Choice:** A. `decision-dispatch.yml` also dispatches when the head branch starts with `feat/` or `fix/`; the label keeps working. `auto-label.yml` is removed in v2.
- **Rationale:** Jace reads the decision log.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** low

### D5: Drop Branches
- **Problem:** `auto-update-branches` merges main into every open PR on every push, including wiki and Version merges, re-running CI with no required up-to-date rule (rulesets aren't enforced on private repos without GitHub Pro).
- **Options:** A: drop; B: keep but skip wiki and Version merges; C: keep.
- **Choice:** A. Removed from the caller templates; the shared file is removed in v2.
- **Rationale:** squash merges and `gh stack sync` pick up main anyway; the bot's merge commits get in the way of stacks.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** low

### D6: Notify skips wiki and Version merges
- **Problem:** about half the merge posts were `docs: update OpenWiki` and `chore: version packages`.
- **Options:** A: skip them by commit subject; B: drop Notify; C: keep.
- **Choice:** A, in `notify-merge.yml` itself so every caller gets it. A path filter can't do it: Version merges also touch `package.json`.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** low

### D7: The wiki runs nightly
- **Problem:** every wiki merge is a push to main that starts the other main jobs again; Version merges also regenerate the wiki.
- **Options:** A: nightly, skipped when main is unchanged since the last wiki update; B: per push minus Version merges; C: drop; D: keep.
- **Choice:** A. The `Main` caller runs `wiki` on a schedule and by hand, not on push; `openwiki-update.yml` exits early when `openwiki/.last-update.json` already records the current HEAD.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** low

### D8: `version` is the job name of `changeset-version.yml`
- **Problem:** the Version PR job read `Release / changeset / version`, and `Release` was confused with the buttons.
- **Choice:** the `Main` caller's job id is `version` and the shared job's name is `bump`: `Main / version / bump`.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** low

### D9: The develop button drops `cut`
- **Problem:** `release-candidate.yml` no longer cuts anything (D46 of INF-1983); `cd.yml`'s `plan` already computes the version, and the button's own `ci` job already proves CI on the commit.
- **Options:** A: move the remaining guards (default branch, not in pre mode) into `plan` for develop and drop `cut`; B: keep `cut`.
- **Choice:** A. `release-candidate.yml` stays only for npm `-next` publishing until v2.
- **Proposed by:** human (question), ai (move the guards)
- **Chosen by:** human
- **Impact:** med

### D10: The gate reads target jobs, not status jobs
- **Problem:** `develop-status` and `e2e-status` each start a hosted runner to post commit statuses the gate never reads (INF-1983 D47); the gate only checks that those jobs succeeded.
- **Options:** A: drop both; the gate reads the targets' results from the run's jobs; B: keep.
- **Choice:** A. A develop deploy is a run of `develop.yml` or `release-candidate.yml` where `plan` succeeded, at least one of `backend`, `app`, `web` succeeded and none of them failed or was cancelled; tested is every `e2e / *` job that ran succeeded and at least one ran. The old `develop-status`/`e2e-status` proof is still accepted.
- **Rationale:** two fewer hosted jobs per press, no `statuses: write`, same trust boundary as D47 (only a merged workflow creates the jobs).
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** high

### D11: Button forms: five boxes, all off
- **Problem:** the boxes defaulted on, and `ignore_pending_migrations`, `dry_run` and Production's `tag` sat on every form.
- **Choice:** both buttons show only `backend`, `app`, `web`, `storybook`, `e2e`, all default off. `plan` fails when nothing is ticked. Production deploys the newest stable `vX.Y.Z` tag (`cd.yml` resolves it when `tag` is empty). `cd.yml` keeps `dry_run`, `tag` and `ignore_pending_migrations` as inputs for its self-test and v1 callers.
- **Proposed by:** human
- **Chosen by:** human
- **Impact:** med

### D12: starlog builds iOS
- **Problem:** starlog's buttons passed `platforms: android` although `eas.json`, the App Store Connect submit config and the `mac-studio-starlog-ios` runner are ready.
- **Choice:** `platforms: android,ios` on both buttons; `e2e_platforms` defaults to `platforms`; the checklist shows the platforms.
- **Proposed by:** human
- **Chosen by:** human
- **Impact:** med

### D13: design gets two workflows, PR and Main
- **Problem:** design had nine workflows, including `Prerelease` (changesets pre mode) while every PR already publishes a snapshot under the `snapshot` dist-tag.
- **Choice:** `PR` (`ci` with `api` and `stories`, `changeset`, `snapshot`, `decisions`) and `Main` (`version` publishing to npm, `notify`, `storybook` develop on push and master after a publish, nightly `wiki`). `Prerelease`, `Labels` and `Branches` go. No buttons: a library ships on publish.
- **Proposed by:** ai
- **Chosen by:** human
- **Impact:** med

### D14: Additive v1.7.0 first, removals in v2
- **Problem:** deleting shared files or changing defaults breaks `@v1` callers that haven't moved.
- **Choice:** v1.7.0 only adds (new inputs, new accepted proof, new skips); callers move one repo at a time; v2 then removes `auto-label`, `auto-update-branches`, `db-migration-check`, `ci-node`, `ci-matrix`, `changeset-prerelease`, `release-candidate`, and the deprecated inputs.
- **Proposed by:** ai
- **Chosen by:** ai
- **Impact:** med
