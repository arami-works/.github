# app-structure Specification

## Purpose

Every Expo app uses Feature-Sliced Design, checked by Steiger in `npm run lint`, with Expo Router routes pinned to the root `app/` folder (INF-2495).

## Requirements

### Requirement: Feature-Sliced layout
Each app SHALL keep its code in `src/{app,pages,widgets,features,entities,shared}`, with Expo Router's `app/` holding only route files that re-export pages or `src/app` layouts.

#### Scenario: Route file
- **WHEN** a route file under `app/` contains logic beyond re-exporting a page
- **THEN** review asks for it to move into `src/pages`

### Requirement: Routes pinned to the root folder
Each app SHALL set `["expo-router", { "root": "./app" }]` in its config plugins, because Expo Router takes `src/app` as its routes folder whenever that folder exists.

#### Scenario: App layer present
- **WHEN** an app has both `src/app` (the FSD app layer) and `app/` (routes)
- **THEN** the router serves the routes in `app/` and `src/app` holds no routes

### Requirement: Layer import rules
`npm run lint` SHALL run Steiger and fail on an import that goes up a layer, sideways between slices of one layer, or into a slice's internals instead of its `index.ts`.

#### Scenario: Shared imports a feature
- **WHEN** `src/shared/` imports from `src/features/`
- **THEN** `ci / gate` fails at the lint slot
