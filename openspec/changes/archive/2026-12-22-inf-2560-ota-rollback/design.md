## Context

`cd_app.py` runs `eas update --channel <env> --platform <p>` on every app run. Each channel (`develop`, `master`) maps to one branch of the same name. The runtime version is the app version's `major.minor`. On 2026-12-21, `eas update:list --json` on starlog's develop branch listed one update group per platform, newest first, each with `runtimeVersion`, `isRollBackToEmbedded` and a decorated `message` (`"1.12.0+4d2f30b" (6 hours ago by …)`). None of the apps uses update code signing. `eas-cli` 27.11.0 can do both moves without prompts: `update:republish --group` and `update:roll-back-to-embedded --runtime-version`.

## Decisions

### D1 Republish the previous OTA, else roll back to the embedded bundle
- **Problem:** what the button puts back on phones.
- **Options:**
  - A: the previous update of the same platform and runtime; the embedded bundle when there is none.
  - B: always the embedded bundle.
  - C: no button; re-run a deploy on the previous tag.
- **Choice:** A.
- **Rationale:**
  - It keeps the good OTAs published since the store release.
  - B would bring back bugs those OTAs had fixed.
  - C takes about 70 minutes and rebuilds binaries, and Production's gate refuses older code.
- Proposed by: ai. Chosen by: human. Impact: med.

### D2 A separate Rollback button, like Update policy
- **Problem:** how it is pressed.
- **Options:**
  - A: its own workflow (`ota-rollback.yml`) and caller, with inputs `environment`, `platforms`, `group`, `dry_run`, on `ubuntu-latest`.
  - B: a checkbox on the Develop and Production buttons.
- **Choice:** A.
- **Rationale:**
  - It matches the one-purpose buttons the apps already have.
  - It starts in seconds.
  - B would queue behind the deploys' `cd-develop`/`cd-master` concurrency, possibly behind the bad deploy itself.
- Proposed by: ai. Chosen by: human. Impact: low.

### D3 Pick the target from EAS's update list, with a double-press guard
- **Problem:** how "the previous OTA" is found.
- **Options:**
  - A: the bad update is the newest update of that platform on the channel's branch. The target is the next older one with the same runtime version. A rollback publishes with a `rollback:` message, and the button stops when the newest update already is a rollback (or a roll-back-to-embedded). `group` overrides the pick.
  - B: parse `X.Y.Z+sha7` versions from the messages.
- **Choice:** A.
- **Rationale:**
  - It reads only what EAS stores.
  - Republishing creates a new group, so without the guard a second press would pick the bad update as "previous".
  - B depends on message formats, and develop publishes the same version many times.
- Proposed by: ai. Chosen by: human. Impact: med.

### D4 Run EAS from a stripped project
- **Problem:** `eas` must run inside a project. The apps' configs load plugins, which need `node_modules`.
- **Options:**
  - A: write a temporary `app.json` holding only `name`, `slug`, `owner` and `extra.eas.projectId` from the app's `app.json`, plus a bare `package.json`.
  - B: check out the app, run `npm ci` and the Doppler env, then run `eas` in it.
- **Choice:** A.
- **Rationale:**
  - Republish and roll-back-to-embedded need only the project ID.
  - All four apps keep these fields in `app.json`.
  - A rollback runs in about a minute with no Doppler token.
  - Tried locally against starlog's develop channel (read-only list and dry run).
- Proposed by: ai. Chosen by: ai. Impact: low.

### D5 All or nothing, and the caller defaults to a dry run
- **Problem:** a partial rollback, and a mis-press.
- **Choice:**
  - Every platform is planned before anything publishes, and a stop on one publishes nothing.
  - The app's button has `dry_run` ticked by default, so the first press shows the plan.
- **Rationale:** an incident is when mis-presses happen. Planning both platforms first means the two never end up on different code by accident.
- Proposed by: ai. Chosen by: ai. Impact: low.
