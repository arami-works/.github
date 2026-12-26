## Context

`changesets/action` v2.2.0 runs `publish-script` with `CHANGESETS_OUTPUT` set and reads `git-tag`
events from that file to push tags and create releases; a non-zero exit fails the step.
`changeset publish` only tags the packages it published.

## Decisions

### D1: Wrap the publish command in a script

- **Problem:** where to catch the conflict.
- **Options:** A, a wrapper script run as `publish-script`; B, a step after the action that re-checks
  npm.
- **Choice:** A. Only the wrapper can change the exit code the action sees and add tag events
  before the action pushes tags and creates releases.
- **Proposed by:** ai. **Chosen by:** human (option B of CI idea #7). **Impact:** med.

### D2: npm decides, and only conflicts are waited for

- **Problem:** when a failed publish may count as done.
- **Choice:** only when every failed package's reason is a conflict (E409, "previously staged",
  "previously published"), and then only once `npm view <name>@<version> --prefer-online` shows the
  version. Anything else (E403, E404, ENEEDAUTH, output the guard cannot read) keeps the exit code
  at once, so a real failure is never delayed or hidden.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** med.

### D3: Wait up to 10 minutes, checking every 15 s

- **Problem:** npm made the staged version live 80 s after the failure.
- **Choice:** `--wait 600 --interval 15`, script defaults with no workflow input. The wait only
  happens on a conflict.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low. `revisit` if npm's delay grows.

### D4: Tag through CHANGESETS_OUTPUT

- **Problem:** the skipped package has no git tag or GitHub release.
- **Choice:** create the annotated tag `changeset publish` would (`name@version` in a workspace,
  else `vX.Y.Z`) unless it exists, and append a `git-tag` event to `CHANGESETS_OUTPUT`, so the
  action pushes it and creates the release like any other.
- **Proposed by:** ai. **Chosen by:** ai. **Impact:** low.
