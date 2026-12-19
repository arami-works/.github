# INF-2495: 100% coverage and Feature-Sliced Design in every app

## Why

No app enforces test coverage. starlog sits at 82% lines, 75% functions and 73% branches, and nothing stops it going down. The apps also use three different layouts (giveandtake is partly FSD; aramiclaw and starlog use `components/features/lib/screens`), so code is hard to find across repos and the template matches none of them exactly.

## What changes

- Every app (starlog, arami, aramiclaw, giveandtake) moves to strict Feature-Sliced Design: `src/{app,pages,widgets,features,entities,shared}`, Expo Router `app/` is routing only, each slice exposes `index.ts`, and imports only go down the layers. Steiger checks it inside `npm run lint`, so `ci / gate` enforces it.
- Every app reaches 100% lines and functions and at least 90% branches on app logic, enforced by Jest `coverageThreshold` in `npm run test`, so `ci / gate` fails below it.
- Coverage is reported through Codecov (`ci.yml`'s existing `codecov` input); `CODECOV_TOKEN` is added to the apps in `secrets.manifest.toml`.
- `conventions/mobile-app-default-stack.md` and `expo-app-template` adopt the FSD layout and the coverage gate first, so new apps start there.

## Impact

- Each app gets one large PR touching nearly every file; other work on that app conflicts while it is open.
- PR CI gets slower by the coverage run (about 20-40% of the test step).
- `.github`: manifest change only; `ci.yml` already supports the Codecov upload.
