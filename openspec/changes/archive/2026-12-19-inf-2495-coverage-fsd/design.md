# Design: INF-2495

## Decisions

| # | Decision | Chosen by |
|---|---|---|
| D1 | "100%" means 100% lines and functions, at least 90% branches, on app logic. Excluded: generated code, `app/` route files that only re-export pages, native-only modules, `*.states.*`, stories, `src/storybook/`, type-only files. | Jace |
| D2 | Codecov shows the report; Jest `coverageThreshold` is the gate, inside the required `ci / gate`. A Codecov status is not required by rulesets. | Jace |
| D3 | One branch and PR per app: FSD move first (files moved, existing tests green), then the missing tests, then the threshold at its final value in the same PR. | Jace (order: ai) |
| D4 | Strict FSD with an import linter in CI. | Jace |
| D5 | All four apps run at the same time, one agent team per app. | Jace |
| D6 | Linter is Steiger (`@feature-sliced/steiger-plugin`), run from each app's `lint` script. | ai |
| D7 | conventions and `expo-app-template` change before the app branches start, so every app migrates to one written target. | ai |
| D8 (superseded by D9) | Each app's `test` script stays `jest`; coverage is turned on in `jest.config.js` (`collectCoverage`, `coverageReporters: ["text-summary","lcov","json-summary"]`, `coverageDirectory: "coverage"`), so `ci.yml`'s default test command and local runs both enforce it. | ai |
| D9 | Supersedes D8: tool config lives in `@aramiworks/expo-config` (conventions: change config in the package, not per app). `createJestConfig(__dirname, { coverage: true, coverageExclude })` adds the gate and reporters; it is opt-in, so an app turns it on in its own big PR. `@aramiworks/expo-config/steiger` exports `createSteigerConfig(fsd, { ignores })`. Apps keep only a one-line `jest.config.js` and `steiger.config.mjs`. | ai |

## Layer mapping (Expo Router)

```
app/                    routes only: export { default } from "@/pages/<page>"
src/app/                providers, root layout logic, bootstrap
src/pages/<page>/       one per screen; composes widgets and features
src/widgets/<name>/     large self-contained blocks
src/features/<name>/    user actions (sign-in, create-entry)
src/entities/<name>/    domain models: types, api, store
src/shared/{ui,lib,api,config,i18n}/
```

Imports go `app → pages → widgets → features → entities → shared`, never up or sideways between slices of one layer; cross-slice access goes through the slice's `index.ts`.

## Risks

- Large PRs conflict with any other work on the app: announce a freeze per app while its branch is open, and rebase daily.
- Four parallel test suites plus agents load the Studio (load was ~190 on 2026-12-17): agents run Jest with `--maxWorkers=2`.
- Tests written only to hit lines lock in implementation detail: tests assert behaviour through the slice's public API; branches that cannot be reached are removed rather than tested.
