---
name: story-figma-sync
description: Keeps Figma and Storybook in step in arami-works repos (design, aramiclaw, starlog, giveandtake), Figma first. Use when adding or changing a screen, state, story or design-system component; when drafting a screen in Figma; when backfilling existing screens into Figma; when auditing a repo's stories against its Figma file; or when setting a repo up for the convention (parity test, docs/screens.md, rules section).
---

# story-figma-sync

The convention is in `../../rules/figma-storybook.md` (read it first). Figma is the source of truth: Figma changes first and is approved by Jace, then stories and code follow.

Figma work goes through the Figma MCP. Before any `use_figma` call, load the `figma-use` skill (and `figma-generate-design` for visible changes) and follow it: `create_session` first, one page switch per call, return node IDs.

## Repo facts

Read these before anything else; never guess them.

| Fact | Where |
|---|---|
| Figma file key | `FIGMA_FILE_KEY` in the repo's `story-figma-parity.test.ts` (apps: `scripts/` or `src/`; landings: `landing/scripts/`); else the Figma section of `CLAUDE.md` |
| Title depth | `TITLE_DEPTH` in the same test: 2 in `arami-works/design`, 3 in product apps and landings |
| Flow tree | `docs/screens.md` (product repos): route → Flow / Subflow / Screen |
| Kind | `landing/` or `packages/landing` → landing (State × Breakpoint variants); otherwise app (State variants only) |
| Snapshots (design systems) | `figma-variants.json` and `figma-layering.json` next to `package.json`, with `story-figma-parity.baseline.json` and `figma-layering.baseline.json` beside them |

## Modes

### 1. New or changed screen (product repos)

1. Find its place in `docs/screens.md`. A new route needs a row; a new Flow or Subflow needs Jace's OK on the name.
2. Draft in Figma: on page `↳<Screen>` (create it after its `-<Subflow>-` page, or after the `<Flow>` page for a new Subflow), build or extend the component set `<Screen>` from design-system instances (search the design library; never hand-draw what an organism draws). Variants: app `State` only, landing `State × Breakpoint`, every combination, drawn once in light mode. No Theme or Platform variants: check dark by switching the frame's variable mode to `dark` in the Appearance panel, and include a dark screenshot when showing Jace.
3. Update the `Flowchart: <name>` frame on the screen's Subflow page and its Flow page (instances of the new or changed variants, labeled arrows, per `screen-organization.md` in `arami-works/conventions`). A new Flow or Subflow gets its own chart.
   When Jace asks for options (on a whole screen or on one part of it, such as a row or a header), or questions the UI itself, draw them as a section `Options · <topic> · <date>` on this same `↳<Screen>` page beside the component set, never on a page of their own (no `Explorations`, `↳<Screen> options` or `(review)` page); delete the section once one is chosen.
4. Screenshot the component set and show Jace. **Stop until Jace approves.** Apply requested changes in Figma, re-screenshot, ask again.
5. Write or update `<Screen>.story.tsx`: title `<Flow>/<Subflow>/<Screen>`; app stories one per State (`Default`, `Empty`), each export named exactly like its PascalCase `State` value (`State=Error` → `ErrorState` with `name: "Error"`, so the global `Error` is not shadowed); landing stories one per variant (`Default`, `DefaultMobile`) with the matching viewport. No `*Dark` stories: dark is the `Mode` toolbar toggle. Each sets `parameters.design.url` to its variant's node, and each variant gets `documentationLinks = [{ uri: "<master Storybook>/?path=/story/<story-id>" }]` (the id from the Storybook's `index.json`).
6. Build the code to match the approved variants, then run the parity test and Storybook.

### 2. Design-system component (`arami-works/design`)

The same Figma-first loop, with design's layout: the component on its `↳ <Name>` page under its layer label page, each story linking the variant it renders, no `Stories` frames, titles `<Layer>/<Name>`, and the component's node in its `.meta.ts` `figmaNodeId`. design's `CLAUDE.md` rules (D17, D25, D54) still apply, plus:

- **One story per variant** (D208, D217): every variant has exactly one story linking it; no two stories link the same node. A story that is not a real state becomes a new variant, or a `play` check on the original story. Only a set in `MATRIX_SETS` is linked as a whole, by one gallery story (D209).
- **Layering** (D213): an organism variant holds only atom and molecule instances and bare layout frames (auto-layout, no fill, stroke, radius or effect); a template variant only organism instances, bare layout frames and `TEMPLATE_ATOMS`. Raw text and shapes become atom instances; add the atom first if none fits.
- **Same PR** (D219): after adding, removing or renaming a variant, or changing what an organism or template is built from, run mode 6 and commit both snapshots with the stories. A fix removes its baseline entries; never add one by hand.
- **Publish the library yourself** once the Figma work is done, before reporting: the plugin API cannot publish, so use Claude in Chrome on the file. Alt+3 opens Manage libraries; click Publish…, clear any "Invalid assets" first (usually unused properties left after a layer was replaced: delete them with `deleteComponentProperty`), add a one-line description and publish. Done when the file's row reads "No changes". Never hand publishing to Jace.

### 3. Audit

Report, then fix only what Jace approves.

- **Code side:** run the repo's parity test.
- **Figma side** (read-only `use_figma`, one call for pages, then one per page in parallel):
  - `Cover` is the first page.
  - Every Flow and Subflow label page holds one `Flowchart: <name>` frame whose nodes are instances (not screenshots) of existing variants.
  - Page order matches the convention; every Flow and Subflow in `docs/screens.md` has its label page; no screen page outside a Subflow.
  - Each `↳` page holds exactly one component set, named like the page, with the variant properties for its kind and every combination present. A leftover `Theme` or `Platform` property is a mismatch.
  - Every story's `design.url` node exists and is the variant it renders (with the story's State, and Breakpoint) or, for a story that shows several variants, the component set.
  - No `Stories` frames left on any page.
  - Every variant property name and value is PascalCase (except pass-through code identifiers such as Ionicons names), and every story-linked variant's documentation link opens that story.
- List mismatches as `story → expected → found`.

### 4. Backfill an existing screen

For a screen with stories but no component set: render each story in Storybook, rebuild it in Figma as variants from design-system instances (mode 1 steps 2–3, approval included), then point the stories' `design.url` at the new variants. Old frames are deleted only after approval.

### 5. Set a repo up

1. Copy `assets/story-figma-parity.test.ts` into the repo (`scripts/` for apps and design packages, `landing/scripts/` for landings), set `FIGMA_FILE_KEY` and `TITLE_DEPTH`, and make the repo's test runner pick it up. Design systems also copy `assets/figma-layering.test.ts`, fill `MATRIX_SETS`, `UNSTORIED_SETS` (each with a reason), `FRAME_STORY_FILES` and `TEMPLATE_ATOMS`, then run mode 6 and write the baselines once with `FIGMA_BASELINE=write`.
2. Draft `docs/screens.md` from the route tree (expo-router `app/`, or `landing/src/pages/`), renaming groups into user-journey Flows and Subflows. **Jace approves the tree** before any page is created. Format:

   ```markdown
   | Route | Flow | Subflow | Screen |
   |---|---|---|---|
   | `app/(tabs)/index.tsx` | Restaurants | Browse | RestaurantList |
   ```

3. Enable the plugin in the repo's committed `.claude/settings.json`:

   ```json
   {
     "extraKnownMarketplaces": {
       "arami-works": { "source": { "source": "github", "repo": "arami-works/.github" } }
     },
     "enabledPlugins": { "aramiworks@arami-works": true }
   }
   ```

4. The "Figma and Storybook" rules section in `AGENTS.md`/`CLAUDE.md` is synced by `arami-works/.github`; never edit it in the repo.

### 6. Regenerate the snapshots (design systems)

1. Run `assets/figma-variants.snippet.js` and `assets/figma-layering.snippet.js` with `use_figma` (read-only) in the package's Figma file; each returns the whole file's JSON in one call.
2. Save the results as `figma-variants.json` and `figma-layering.json` next to `package.json`, formatted with the repo's prettier. A layout-only Figma edit leaves both unchanged (D212).
3. Run both tests. A new failure is fixed (Figma or story), never baselined; a "fixed" failure means removing its baseline entry.

## Never

- Write a story or screen code before its Figma variant is approved.
- Draw a frame per story; link the variant or the component set instead.
- Rename routes to match Flow names (`docs/screens.md` maps them).
- Edit the parity or layering test beyond its constants block; change it upstream in `arami-works/.github`.
- Add a baseline entry by hand, or write the baseline to hide a new failure.
