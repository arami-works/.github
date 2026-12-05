## Figma and Storybook

Figma is the source of truth for every screen and component. Storybook mirrors Figma, and code follows both.

- **Figma first.** A new screen, state or component is drafted in Figma from design-system instances, shown to Jace as a screenshot and approved before any story or code is written. Changing a screen changes its Figma first. In Claude Code, run the `story-figma-sync` skill (`aramiworks` plugin); it does the Figma side and the story links.
- **Every Figma file** starts with a `Cover` page, which is also the file thumbnail.
- **Design systems** (`arami-works/design`): label pages `Atoms`, `Molecules`, `Organisms`, `Templates`, each followed by `↳ <Name>` pages holding the component or component set. Storybook titles are `<Layer>/<Name>`.
- **Product apps and landings:** a label page per Flow (`Restaurants`), a label page per Subflow (`-Browse-`), then a `↳<Screen>` page holding one component set `<Screen>`. A Flow, its Subflows and their Screens never share a name (`Site` / `-Discover-` / `Landing`, not `Home` / `-Home-` / `Home`). Storybook titles are `<Flow>/<Subflow>/<Screen>` in `<Screen>.story.tsx`. Pages that are not screens (`Brand`) go last. `docs/screens.md` maps each route to its Flow, Subflow and Screen; routes keep their paths.
- **App variants:** `State × Theme (light, dark) × Platform (ios, android)`, every combination drawn. Stories: one per State × Theme (`Default`, `DefaultDark`), each linking its `Platform=ios` variant; Android variants live only in Figma.
- **Landing variants:** `State × Theme × Breakpoint (desktop, mobile)`. Stories: one per variant (`Default`, `DefaultDark`, `DefaultMobile`, `DefaultMobileDark`), each rendered at its viewport and linking its own variant.
- **Links:** every story export sets `parameters.design.url` (`https://www.figma.com/design/<fileKey>?node-id=<id>`) to the variant it renders, or to the component set when it shows several variants. There are no `Stories` frames. `story-figma-parity.test.ts` checks that every story has a link and the title depth in CI.
