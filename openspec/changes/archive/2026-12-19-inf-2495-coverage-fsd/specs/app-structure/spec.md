## ADDED Requirements

### Requirement: Feature-Sliced layout
Each app SHALL keep its code in `src/{app,pages,widgets,features,entities,shared}`, with Expo Router's `app/` holding only route files that re-export pages.

#### Scenario: Route file
- **WHEN** a route file under `app/` contains logic beyond re-exporting a page
- **THEN** review asks for it to move into `src/pages`

### Requirement: Layer import rules
`npm run lint` SHALL run Steiger and fail on an import that goes up a layer, sideways between slices of one layer, or into a slice's internals instead of its `index.ts`.

#### Scenario: Shared imports a feature
- **WHEN** `src/shared/` imports from `src/features/`
- **THEN** `ci / gate` fails at the lint slot
