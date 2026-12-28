# .github

## 2.31.2

### Patch Changes

- [#434](https://github.com/arami-works/.github/pull/434) [`c28efc5`](https://github.com/arami-works/.github/commit/c28efc5b2954f0e3a54809714ca3885a6f22b5bd) Thanks [@cheunjm](https://github.com/cheunjm)! - story-figma-sync: the layering snippet cites the slot-parts rule as INF-2524 D249, its new number after a collision.

- [#432](https://github.com/arami-works/.github/pull/432) [`3388e8f`](https://github.com/arami-works/.github/commit/3388e8f061b2ba0c2fc7a00e966bfea49768ebef) Thanks [@cheunjm](https://github.com/cheunjm)! - story-figma-sync: the layering snippet no longer counts content a template puts into an organism's slot, such as ListSection rows, as the template's own (INF-2524 D248).

- [#435](https://github.com/arami-works/.github/pull/435) [`1323f0b`](https://github.com/arami-works/.github/commit/1323f0bfd68d0a2c7fc7a14ac70a4a70ec218b7a) Thanks [@cheunjm](https://github.com/cheunjm)! - Cap the build step of `cd / build / ios` and `cd / build / android` at 60 minutes, so a hung build frees its Mac Studio slot.

## 2.31.1

### Patch Changes

- [#430](https://github.com/arami-works/.github/pull/430) [`1a5b6e7`](https://github.com/arami-works/.github/commit/1a5b6e72cef9bbeced04a2bf9af6f926825ab20a) Thanks [@cheunjm](https://github.com/cheunjm)! - The app PR caller cancels superseded `db`, `stories` and `ota` runs when a newer push lands, like `ci` already does.

## 2.31.0

### Minor Changes

- [#427](https://github.com/arami-works/.github/pull/427) [`0ac31a6`](https://github.com/arami-works/.github/commit/0ac31a6bc531e86cb934ef958d751699947283ad) Thanks [@cheunjm](https://github.com/cheunjm)! - ci.yml fails a node PR that changes package-lock.json when a production package carries a licence outside the allow-list in scripts/licenses.py (input `licenses`, default true, INF-2631).

## 2.30.0

### Minor Changes

- [#424](https://github.com/arami-works/.github/pull/424) [`4b432f3`](https://github.com/arami-works/.github/commit/4b432f3927140f81c5d90c8d33f3fd4c4bd242fc) Thanks [@cheunjm](https://github.com/cheunjm)! - A Release run whose publish fails only because npm already holds the version (E409, staged or published) now passes with a warning once npm shows it, and creates its git tag and GitHub release (INF-2628).

## 2.29.1

### Patch Changes

- [#420](https://github.com/arami-works/.github/pull/420) [`e3685e4`](https://github.com/arami-works/.github/commit/e3685e463f67f68661bfd61fa9218738384c1c52) Thanks [@cheunjm](https://github.com/cheunjm)! - The `PR` caller template runs `dependabot-automerge.yml` as job `automerge`, so every app's Dependabot PRs merge once the required checks pass (INF-2614).

- [#423](https://github.com/arami-works/.github/pull/423) [`6429899`](https://github.com/arami-works/.github/commit/6429899720e10ece3a8b0f56191d271ad4dfacb6) Thanks [@cheunjm](https://github.com/cheunjm)! - Set `SENTRY_URL` for the source map upload after an over-the-air update: without it the upload tool stopped in every app, so Sentry errors from updates stayed minified (INF-2626).

## 2.29.0

### Minor Changes

- [#418](https://github.com/arami-works/.github/pull/418) [`2344552`](https://github.com/arami-works/.github/commit/2344552d0934e90c1af31b2e91d12e565c491043) Thanks [@cheunjm](https://github.com/cheunjm)! - Add `dependabot-automerge.yml`: turns on auto-merge for Dependabot PRs, so they merge once the required checks pass; `majors: false` makes major updates wait (INF-2614).

## 2.28.0

### Minor Changes

- [#414](https://github.com/arami-works/.github/pull/414) [`8b8819c`](https://github.com/arami-works/.github/commit/8b8819cd0bc7f8c44a954ac73a1b067820fb0e4e) Thanks [@cheunjm](https://github.com/cheunjm)! - `changeset / check` now fails a Version PR when a package it would publish to npmjs.org has never been published there (npm trusted publishing cannot create a package).

## 2.27.1

### Patch Changes

- [#410](https://github.com/arami-works/.github/pull/410) [`d9e0888`](https://github.com/arami-works/.github/commit/d9e088814c0753e7c4e982833d909f4cc969c540) Thanks [@cheunjm](https://github.com/cheunjm)! - `ota / fingerprint` no longer fails on a change to `@aramiworks/expo-config`'s compiled code alone; the resolved Expo config and its plugins still count.

## 2.27.0

### Minor Changes

- [#407](https://github.com/arami-works/.github/pull/407) [`41e2045`](https://github.com/arami-works/.github/commit/41e2045c4172541d5b7d34151a5c6e4712931bdc) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: a Develop run whose commit is older than the last develop deploy deploys nothing (a green run with a "Nothing deployed" warning), so a run queued behind a newer deploy can no longer put older code on develop. Develop callers should grant `actions: read`; without it the check only warns (INF-2581).

## 2.26.1

### Patch Changes

- [#405](https://github.com/arami-works/.github/pull/405) [`0875052`](https://github.com/arami-works/.github/commit/08750526cb3741d271726ddb8a9f04054a8fcbd6) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: `build / ios` and `build / android` are separate jobs, not a matrix, so each platform's e2e starts as soon as its own build finishes instead of waiting for the other platform's build (INF-2559).

## 2.26.0

### Minor Changes

- [#400](https://github.com/arami-works/.github/pull/400) [`10e8c6c`](https://github.com/arami-works/.github/commit/10e8c6c2c42e246d640b9cb4ab1a8548bdffbcd2) Thanks [@cheunjm](https://github.com/cheunjm)! - ci.yml scans the commits each PR adds with gitleaks (shared templates/gitleaks.toml; `.gitleaksignore` for single false positives) and fails ci / gate on a finding.

### Patch Changes

- [#398](https://github.com/arami-works/.github/pull/398) [`6c660e9`](https://github.com/arami-works/.github/commit/6c660e92381f642450443a9db618c2dd7f3bcc92) Thanks [@cheunjm](https://github.com/cheunjm)! - `callers-sync` adds the Rollback button (`ota-rollback.yml`) to every app (INF-2560).

- [#401](https://github.com/arami-works/.github/pull/401) [`7dbf5af`](https://github.com/arami-works/.github/commit/7dbf5afc4600036fdaaf9d90de33e26b4e41e21a) Thanks [@cheunjm](https://github.com/cheunjm)! - `expo-deps` passes a PR whose dependencies are unchanged (Version PRs) and only warns on patch drift from the Expo SDK; major or minor drift still fails (INF-2571).

## 2.25.0

### Minor Changes

- [#396](https://github.com/arami-works/.github/pull/396) [`d58d9ed`](https://github.com/arami-works/.github/commit/d58d9ed5c6ebf00710a3c2b02ccd8285392ff811) Thanks [@cheunjm](https://github.com/cheunjm)! - Add the `ota-rollback.yml` Rollback button: republish the previous OTA of the same runtime, or roll back to the embedded bundle (INF-2560).

## 2.24.0

### Minor Changes

- [#392](https://github.com/arami-works/.github/pull/392) [`929d133`](https://github.com/arami-works/.github/commit/929d1339640d836ab94f2bb0e29b9ed3fc3fae80) Thanks [@cheunjm](https://github.com/cheunjm)! - New shared PR checks (INF-2553): `title / check` (Conventional Commit PR titles, synced caller `title.yml`), `expo install --check` in `ci / gate` on Expo PRs that change dependencies, and a row level security check in `db / supabase`.

- [#393](https://github.com/arami-works/.github/pull/393) [`dd0ba45`](https://github.com/arami-works/.github/commit/dd0ba4586c1d7497fa982112bad0858f2fb75593) Thanks [@cheunjm](https://github.com/cheunjm)! - `e2e-maestro.yml` writes each flow's result and time to the job summary on every run and uploads the redacted JUnit reports as `e2e-<platform>-reports` (INF-2558).

### Patch Changes

- [#391](https://github.com/arami-works/.github/pull/391) [`043c190`](https://github.com/arami-works/.github/commit/043c190bffb65c3e469b40bc190c88f03bd6d706) Thanks [@cheunjm](https://github.com/cheunjm)! - The Figma layering snippet counts a template frame with only a 1px side border and the screen background as a bare layout frame (D227).

- [#389](https://github.com/arami-works/.github/pull/389) [`c6b419d`](https://github.com/arami-works/.github/commit/c6b419d293e90378659f2bf87092d0c872d04988) Thanks [@cheunjm](https://github.com/cheunjm)! - story-figma-sync tells agents to publish the Figma library themselves through the browser after design-system work, clearing invalid assets first.

## 2.23.0

### Minor Changes

- [#387](https://github.com/arami-works/.github/pull/387) [`f287772`](https://github.com/arami-works/.github/commit/f287772f05aa6d4e9cfadefc428171ab78332f98) Thanks [@cheunjm](https://github.com/cheunjm)! - `db.yml` fails `db / supabase` when a `public` table or function has no pgTAP test, unless it is listed with a reason in `supabase/tests/uncovered.json` (INF-2549).

## 2.22.1

### Patch Changes

- [#383](https://github.com/arami-works/.github/pull/383) [`0199853`](https://github.com/arami-works/.github/commit/0199853e38fa70afd5764c3f7d17715192629596) Thanks [@cheunjm](https://github.com/cheunjm)! - The story-figma-sync layering snippet also scans content an organism puts into the slots of an instance it holds, so raw text or styled frames moved into a slot are no longer hidden from the check.

- [#382](https://github.com/arami-works/.github/pull/382) [`26b92a2`](https://github.com/arami-works/.github/commit/26b92a28951adb757bf0624fc926b104c8768a9d) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e checks its flows out at the deployed commit (on Production the release tag's), not the commit the button ran on, so a newer `main`'s flows no longer test an older release build.

## 2.22.0

### Minor Changes

- [#378](https://github.com/arami-works/.github/pull/378) [`4d1d456`](https://github.com/arami-works/.github/commit/4d1d456eb7a4de76eb84f75fd2550dcc42b42250) Thanks [@cheunjm](https://github.com/cheunjm)! - Native e2e runs smoke flows first and retries once only after an infra error; iOS e2e at CD always gets a device IPA (or fails naming the missing profile) and no simulator build (INF-2540).

### Patch Changes

- [#381](https://github.com/arami-works/.github/pull/381) [`2cace68`](https://github.com/arami-works/.github/commit/2cace68b1dfbcfd94884f3f5a0da5b4116113e14) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro takes a `ref` input: the commit its flows are checked out at (empty: the triggering commit), so `cd.yml` can test a release build with that release's flows.

## 2.21.0

### Minor Changes

- [#374](https://github.com/arami-works/.github/pull/374) [`51db278`](https://github.com/arami-works/.github/commit/51db278f1420806faac9e47260062b41560b3922) Thanks [@cheunjm](https://github.com/cheunjm)! - Every app runs the same PR checks: `stories.yml` runs `npm run stories:check` and `db.yml` checks `src/shared/api/supabase/database.types.ts` by default, the `pr.yml` template takes no per-app inputs, and `callers-sync.yml` keeps every app's `pr.yml` and `e2e-check.yml` equal to the templates.

- [#373](https://github.com/arami-works/.github/pull/373) [`289882b`](https://github.com/arami-works/.github/commit/289882b932f18de2f77af3686277e9dee7ede245) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro: export the run id (`E2E_RUN_ID`, `MAESTRO_E2E_RUN_ID`) and, with `MIXPANEL_E2E_SERVICE_ACCOUNT` and `MIXPANEL_PROJECT_ID`, a Mixpanel reader, so flows can check the run's analytics events (INF-2536).

- [#375](https://github.com/arami-works/.github/pull/375) [`0cfb853`](https://github.com/arami-works/.github/commit/0cfb853c66747cc6d558a883521f80aa16e765c2) Thanks [@cheunjm](https://github.com/cheunjm)! - `e2e-maestro.yml` runs native e2e only on real phones: the simulator and emulator paths are gone, the `*-prefer-real-device` and emulator/simulator inputs are ignored with a warning, the ios job needs `app-artifact`, and a job with no usable phone fails at once naming the reason (it waits only while another job holds the phone).

### Patch Changes

- [#371](https://github.com/arami-works/.github/pull/371) [`bdbf3a4`](https://github.com/arami-works/.github/commit/bdbf3a456a96e0392651206e3291cfc7c4b0b307) Thanks [@cheunjm](https://github.com/cheunjm)! - The story-figma-parity test fails when the Figma snapshot lists a set name or node ID twice.

## 2.20.0

### Minor Changes

- [#368](https://github.com/arami-works/.github/pull/368) [`0bd1a96`](https://github.com/arami-works/.github/commit/0bd1a965e16221cee6141f3ab78a66c6cefc0fff) Thanks [@cheunjm](https://github.com/cheunjm)! - Node 24 by default in `ci.yml` and `changeset-version.yml`; `db.yml` runs an app's `test:db` script against its local Supabase, with Realtime on.

## 2.19.0

### Minor Changes

- [#365](https://github.com/arami-works/.github/pull/365) [`b7afb88`](https://github.com/arami-works/.github/commit/b7afb8841fb09552d27599aadba557e16304f9fe) Thanks [@cheunjm](https://github.com/cheunjm)! - CD fills the stores' "What's new" after each master submit from the changesets' `store-en`/`store-ko` lines, gathered from `CHANGELOG.md` since the version live in each store (a default when there are none), and `changeset / check` lints those lines.

- [#366](https://github.com/arami-works/.github/pull/366) [`5e0f4fd`](https://github.com/arami-works/.github/commit/5e0f4fd7c83fa024520d1a2b5f092adfb7e7c149) Thanks [@cheunjm](https://github.com/cheunjm)! - `e2e-check.yml` no longer requires an app change to touch the Maestro flows and Playwright specs, and no longer reads an `e2e: none` waiver from the PR body; the `testID` coverage check stays (INF-2540).

### Patch Changes

- [#362](https://github.com/arami-works/.github/pull/362) [`5d887f3`](https://github.com/arami-works/.github/commit/5d887f3e9ddb0819a597ea3b1a43aa4c027c3272) Thanks [@cheunjm](https://github.com/cheunjm)! - `ota / fingerprint` no longer fails when only package.json `scripts` changed: npm scripts never ship in the app binary.

- [#363](https://github.com/arami-works/.github/pull/363) [`9778491`](https://github.com/arami-works/.github/commit/977849116287936d1a34bc86721af2c62ae801f4) Thanks [@cheunjm](https://github.com/cheunjm)! - The aramiworks Figma rule lets agents publish library updates themselves.

## 2.18.0

### Minor Changes

- [#359](https://github.com/arami-works/.github/pull/359) [`7c895f0`](https://github.com/arami-works/.github/commit/7c895f0d990e1d065971ef920b174a6aeca550cd) Thanks [@cheunjm](https://github.com/cheunjm)! - aramiworks plugin 0.4.0: the canonical parity test checks one story per Figma variant against a committed snapshot and shrinking baseline, and a new canonical layering test checks organisms and templates are built from lower layers.

### Patch Changes

- [#358](https://github.com/arami-works/.github/pull/358) [`855c282`](https://github.com/arami-works/.github/commit/855c2827d0586942acbfc58508fd349649d98e4d) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: retry `eas env:set` in the Doppler sync, so two platform builds creating a new `EXPO_PUBLIC_*` at once no longer fail one of them.

## 2.17.1

### Patch Changes

- [#357](https://github.com/arami-works/.github/pull/357) [`5a2c318`](https://github.com/arami-works/.github/commit/5a2c318fc258b97eb12b5d23e5ae78b1f3b0fbc2) Thanks [@cheunjm](https://github.com/cheunjm)! - cd, e2e-maestro, ota-check and stories install the npm the app pins (packageManager) before npm ci, as ci.yml does, so a lockfile written by npm 11 installs on Node 20.

- [#355](https://github.com/arami-works/.github/pull/355) [`8420bda`](https://github.com/arami-works/.github/commit/8420bdaec0059f344dc08e2b7ade8c1c11d9ccfb) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml runs on Node 24 by default, so `npm ci` accepts lockfiles written by npm 11.

## 2.17.0

### Minor Changes

- [#348](https://github.com/arami-works/.github/pull/348) [`1beb648`](https://github.com/arami-works/.github/commit/1beb648d63024144085e42eff740873df5e63193) Thanks [@cheunjm](https://github.com/cheunjm)! - `ci.yml` takes `coverage_directory`: when set, the totals from Jest's `coverage-summary.json` go to the `ci / gate` job summary as a table. The apps use it instead of Codecov.

### Patch Changes

- [#342](https://github.com/arami-works/.github/pull/342) [`21f61ca`](https://github.com/arami-works/.github/commit/21f61cad587f66bb8d9dfd9a40d801d0260a1c45) Thanks [@cheunjm](https://github.com/cheunjm)! - The DB workflow retries `supabase start` up to 3 times, so a port taken by an outgoing connection no longer fails `db / supabase`.

- [#344](https://github.com/arami-works/.github/pull/344) [`a7b285d`](https://github.com/arami-works/.github/commit/a7b285d1797c677a169d169e79ecfd52f9184456) Thanks [@cheunjm](https://github.com/cheunjm)! - The `e2e / check` no longer requires `e2e: passed locally (ios, android, web)` in the body of a ready PR; it still requires updated Maestro and Playwright steps, or an `e2e: none` waiver, and the testID coverage check.

- [#347](https://github.com/arami-works/.github/pull/347) [`6ba8f74`](https://github.com/arami-works/.github/commit/6ba8f74dd95a24e6501281f43512ecf5c2087012) Thanks [@cheunjm](https://github.com/cheunjm)! - Shared CI installs the npm version a repo pins in `packageManager` before `npm ci`, so an npm 11 lockfile no longer fails with "Missing: typescript from lock file" on Node 20; `changeset / check` skips `openwiki/*` PRs.

## 2.16.0

### Minor Changes

- [#340](https://github.com/arami-works/.github/pull/340) [`909a6d6`](https://github.com/arami-works/.github/commit/909a6d64bb27460e8c522b8ae759e48256b26994) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e coverage (INF-2496): `e2e / check` also fails when a `testID` in `app/` or `src/` is reached by neither the Maestro flows nor the Playwright specs and is not listed, with a reason, in `e2e/uncovered.json`, or when that list names a `testID` that no longer exists.

## 2.15.0

### Minor Changes

- [#336](https://github.com/arami-works/.github/pull/336) [`45ce7a9`](https://github.com/arami-works/.github/commit/45ce7a99024b7c72a09b60ec43657f7ac0ec7ac2) Thanks [@cheunjm](https://github.com/cheunjm)! - OTA guard (INF-2475): the `ota-check.yml` PR check (`ota / fingerprint`) fails a native change without a minor changeset, `cd.yml` refuses a patch release whose native fingerprint differs from the last release of its major.minor, and a master X.Y.0 app release reminds you to press Update policy.

## 2.14.2

### Patch Changes

- [#334](https://github.com/arami-works/.github/pull/334) [`d6ce801`](https://github.com/arami-works/.github/commit/d6ce801e5a1440b41ff580dbfa286e5c13910ed7) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro web: reach a protected *.vercel.app deployment through the Vercel project's automation bypass cookie (E2E_STORAGE_STATE).

## 2.14.1

### Patch Changes

- [#331](https://github.com/arami-works/.github/pull/331) [`71f8bfd`](https://github.com/arami-works/.github/commit/71f8bfde44c7d4c9aea604bd5766df70de595078) Thanks [@cheunjm](https://github.com/cheunjm)! - CD: the publish job downloads the build into cd-out, so Firebase and store upload find the binary again (develop.apk was landing one folder too deep).

## 2.14.0

### Minor Changes

- [#327](https://github.com/arami-works/.github/pull/327) [`5aafa0b`](https://github.com/arami-works/.github/commit/5aafa0b083fe4c71ad166f576f818505b9caeec0) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: every deploy passes its platform's e2e before it publishes (build, e2e, publish jobs; web staged then promoted); the e2e box is deprecated and ignored, the production gate always requires e2e (INF-2455).

- [#329](https://github.com/arami-works/.github/pull/329) [`32aca13`](https://github.com/arami-works/.github/commit/32aca132fa8df3aba08e13490a584ce9bef7fec0) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-check: a ready PR that changes app source needs `e2e: passed locally (<platforms>)` in its body (INF-2455).

### Patch Changes

- [#326](https://github.com/arami-works/.github/pull/326) [`8137a95`](https://github.com/arami-works/.github/commit/8137a95f9baa6e77da89c527ebd819510bd8f6a4) Thanks [@cheunjm](https://github.com/cheunjm)! - Local iOS CD builds delete the Xcode archive they made, so archives no longer pile up and fill the build Mac's disk.

- [#324](https://github.com/arami-works/.github/pull/324) [`0adaad6`](https://github.com/arami-works/.github/commit/0adaad681b5b46c916909922df41039c55dfdaff) Thanks [@cheunjm](https://github.com/cheunjm)! - CD installs eas-cli with --prefer-online, so a stale runner npm cache can no longer fail the build with ETARGET.

- [#328](https://github.com/arami-works/.github/pull/328) [`465372c`](https://github.com/arami-works/.github/commit/465372cb71920a9024c51b79719d1a013d482d6b) Thanks [@cheunjm](https://github.com/cheunjm)! - Figma design options for part of a screen (a row, a header) also go in an `Options` section on the screen's own page, never on a separate review page.

## 2.13.0

### Minor Changes

- [#319](https://github.com/arami-works/.github/pull/319) [`e4d23c4`](https://github.com/arami-works/.github/commit/e4d23c4dd1a7e19c0a46ed7dbf936eb63b5a88b9) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: each ticked target (android, ios, web) runs only its own e2e; the e2e box now means test-only (build and test, publish nothing).

## 2.12.0

### Minor Changes

- [#317](https://github.com/arami-works/.github/pull/317) [`ebc086c`](https://github.com/arami-works/.github/commit/ebc086c142ee5de7f50a9bfcf62314a3390f82d9) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e runs on a plugged-in phone first: the iOS job installs the run's Firebase IPA on an iPhone and runs maestro-runner, both native jobs wait for a phone another job holds, and a simulator or emulator boots only when no usable phone is plugged in (INF-2439).

## 2.11.0

### Minor Changes

- [#313](https://github.com/arami-works/.github/pull/313) [`3a23a58`](https://github.com/arami-works/.github/commit/3a23a5819c68d6ce6f8892753f94d78f3cca8dce) Thanks [@cheunjm](https://github.com/cheunjm)! - CD uploads source maps to Sentry (OTA, native and web) for apps that use @sentry/react-native, and deletes web maps before deploy. Needs the optional SENTRY_AUTH_TOKEN org secret.

## 2.10.3

### Patch Changes

- [#312](https://github.com/arami-works/.github/pull/312) [`a58c2b4`](https://github.com/arami-works/.github/commit/a58c2b47c6daed21c500607caed0980d547396f2) Thanks [@cheunjm](https://github.com/cheunjm)! - Auth emails take their language from the request first (`emailRedirectTo` `<site_url>?locale=ko|en`), then the saved `user_metadata.locale`, so a Korean phone gets a Korean email before the account has a saved language (INF-2431).

## 2.10.2

### Patch Changes

- [#309](https://github.com/arami-works/.github/pull/309) [`293de34`](https://github.com/arami-works/.github/commit/293de34dadc2d01fdcceb85e3f01a93b08733628) Thanks [@cheunjm](https://github.com/cheunjm)! - Auth emails show the app's icon to the left of its name, and the four apps' icons are hosted in `templates/email/logos/` (INF-2422).

## 2.10.1

### Patch Changes

- [#307](https://github.com/arami-works/.github/pull/307) [`89a28bf`](https://github.com/arami-works/.github/commit/89a28bf79bf40472ddb97876f02b68cf29f35459) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro: restart System UI when its "isn't responding" dialog covers the app on a macOS emulator.

## 2.10.0

### Minor Changes

- [#305](https://github.com/arami-works/.github/pull/305) [`ae94854`](https://github.com/arami-works/.github/commit/ae94854ec02a4fa4d44b435ac22c988ae1c5e18d) Thanks [@cheunjm](https://github.com/cheunjm)! - Add a shared auth email sync: every app's Supabase auth emails are sent through Resend from no-reply@arami.so under the app's name, carry a 6-digit code, and follow the user's language (INF-2422).

- [#304](https://github.com/arami-works/.github/pull/304) [`c017ca2`](https://github.com/arami-works/.github/commit/c017ca2c61c700afffd3ed0e4cfb3dd5fdda2635) Thanks [@cheunjm](https://github.com/cheunjm)! - The reusable e2e-maestro Android job uses a free real phone attached to the Studio and falls back to the emulator; `android-prefer-real-device: false` opts out.

### Patch Changes

- [#302](https://github.com/arami-works/.github/pull/302) [`b3c4d43`](https://github.com/arami-works/.github/commit/b3c4d432548ed16aa0a888d46fd6c174005708cb) Thanks [@cheunjm](https://github.com/cheunjm)! - apply-rulesets.py also turns on "Automatically delete head branches".

## 2.9.0

### Minor Changes

- [#300](https://github.com/arami-works/.github/pull/300) [`20c46a9`](https://github.com/arami-works/.github/commit/20c46a99b691cbe609e12a24af10797adb03fa3e) Thanks [@cheunjm](https://github.com/cheunjm)! - Add `db.yml` (check `db / supabase`: migrations, schema lint, pgTAP tests, generated types) and `stories.yml` (check `stories / vitest`: every Storybook story in headless Chromium), so every app runs the same database and story checks.

### Patch Changes

- [#298](https://github.com/arami-works/.github/pull/298) [`a105363`](https://github.com/arami-works/.github/commit/a105363aed08e824e90bc558ebf061de153ad487) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: the Android versionCode floor sets the floor on a new app whose remote counter does not exist yet, instead of failing (INF-2366).

## 2.8.2

### Patch Changes

- [#295](https://github.com/arami-works/.github/pull/295) [`5ebd220`](https://github.com/arami-works/.github/commit/5ebd22056b015731f73c92919f3c30b082932457) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: iOS store submit now uses the run's App Store Connect key, written into the submit profile before `eas submit`.

## 2.8.1

### Patch Changes

- [#292](https://github.com/arami-works/.github/pull/292) [`97726a2`](https://github.com/arami-works/.github/commit/97726a2d3383a390b8af6d03ad8adc7f4809bdb6) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: the OTA publish retries twice and, if it still fails, only warns, so a flaky api.expo.dev call no longer stops the build and Firebase release (INF-2403).

## 2.8.0

### Minor Changes

- [#288](https://github.com/arami-works/.github/pull/288) [`b3d052b`](https://github.com/arami-works/.github/commit/b3d052b0291f0d762c0321061b241d4b8c7e54de) Thanks [@cheunjm](https://github.com/cheunjm)! - Add `e2e-check.yml`: fails an app PR that changes `app/` or `src/` without updating its Maestro flows (iOS and Android) and Playwright specs (web), unless the PR body waives it with `e2e: none — <reason>`.

## 2.7.0

### Minor Changes

- [#284](https://github.com/arami-works/.github/pull/284) [`5ade949`](https://github.com/arami-works/.github/commit/5ade949f4c783f63aa97fab202b5f9f14787e1e9) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: every app run publishes the OTA update first; no build is uploaded to EAS and no build lookup runs. `eas_upload` is deprecated and ignored (INF-2403).

## 2.6.0

### Minor Changes

- [#278](https://github.com/arami-works/.github/pull/278) [`f50146c`](https://github.com/arami-works/.github/commit/f50146c892a738536e469cb8fde11fddf7ad8c23) Thanks [@cheunjm](https://github.com/cheunjm)! - cd runs e2e after every app or web deploy (skip_e2e to opt out), and the web e2e job signs in with its own test account against the deployed site (vars.WEB_URL).

- [#282](https://github.com/arami-works/.github/pull/282) [`d4026eb`](https://github.com/arami-works/.github/commit/d4026ebf6d4373c68ed3ba45442096a010828e8a) Thanks [@cheunjm](https://github.com/cheunjm)! - cd sends a store-signed iOS release to Firebase through the ad hoc `<env>-internal` profile when eas.json has one (the store IPA still goes to TestFlight).

- [#285](https://github.com/arami-works/.github/pull/285) [`69810aa`](https://github.com/arami-works/.github/commit/69810aad9474169b2148fbfdea134daf0e8f609f) Thanks [@cheunjm](https://github.com/cheunjm)! - The web e2e job runs the app's Playwright tests (`npx playwright test`, `E2E_BASE_URL` = the site) instead of Maestro; `include-tags: smoke` runs tests tagged `@smoke`.

### Patch Changes

- [#269](https://github.com/arami-works/.github/pull/269) [`eb2533e`](https://github.com/arami-works/.github/commit/eb2533e00d9a8742bd9a71289af8387863942731) Thanks [@cheunjm](https://github.com/cheunjm)! - Figma design options go on the screen's own `↳<Screen>` page as an `Options` section, not on an `Explorations` page.

- [#281](https://github.com/arami-works/.github/pull/281) [`a07b9a7`](https://github.com/arami-works/.github/commit/a07b9a787a8dfaabf412dd80e2622850bbcba933) Thanks [@cheunjm](https://github.com/cheunjm)! - Figma design options never get a page of their own (no `↳<Screen> options` page); they stay a section on the screen's `↳<Screen>` page.

## 2.5.2

### Patch Changes

- [#268](https://github.com/arami-works/.github/pull/268) [`a52d08a`](https://github.com/arami-works/.github/commit/a52d08ad65a106079664fba7e7bf5286117ac3c8) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: the Android versionCode floor call to the Expo API now sends a named User-Agent; Cloudflare rejected the default Python agent with HTTP 403, so the floor step failed before the Android build.

- [#266](https://github.com/arami-works/.github/pull/266) [`4975049`](https://github.com/arami-works/.github/commit/49750497631c29e80708d4251ae7cb2e343dd423) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: the app and web jobs fail when DOPPLER_TOKEN reads a Doppler config other than the deploy environment.

## 2.5.1

### Patch Changes

- [#263](https://github.com/arami-works/.github/pull/263) [`a268b63`](https://github.com/arami-works/.github/commit/a268b63f11a965adf2f8b3574a2d30d2458f88bb) Thanks [@cheunjm](https://github.com/cheunjm)! - Retry a failed iOS e2e suite once on a fresh simulator, since the iOS 26.4 simulator sometimes kills the app at launch.

## 2.5.0

### Minor Changes

- [#257](https://github.com/arami-works/.github/pull/257) [`b8d4d64`](https://github.com/arami-works/.github/commit/b8d4d640867c66a6b300f73e16b1353486eda632) Thanks [@cheunjm](https://github.com/cheunjm)! - update-policy: add the reusable "Update policy" workflow, which sets an app's Remote Config min_version or recommended_version after checking the stores serve it.

## 2.4.2

### Patch Changes

- [#258](https://github.com/arami-works/.github/pull/258) [`97b20e6`](https://github.com/arami-works/.github/commit/97b20e6d3c18e927969bfff672e43dd1da87da88) Thanks [@cheunjm](https://github.com/cheunjm)! - Studio jobs in cd.yml and e2e-maestro.yml use an npm cache per runner, so concurrent jobs cannot corrupt a shared ~/.npm.

## 2.4.1

### Patch Changes

- [#255](https://github.com/arami-works/.github/pull/255) [`e7582cf`](https://github.com/arami-works/.github/commit/e7582cfca145f2b9fcfc608c2f4750b93f259295) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: retry the e2e test build upload once, and let a failed build-archive upload no longer fail the app job.

## 2.4.0

### Minor Changes

- [#253](https://github.com/arami-works/.github/pull/253) [`bc63194`](https://github.com/arami-works/.github/commit/bc63194a5f0f4f1957a22a09ca3ea9f5075a8bd5) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: new `android_version_floor` input raises the remote Android versionCode counter to `major*1000000 + minor*1000` before the first Android build.

## 2.3.2

### Patch Changes

- [#249](https://github.com/arami-works/.github/pull/249) [`40c78a0`](https://github.com/arami-works/.github/commit/40c78a06814ea84c847e6fb3875bc6155d928fad) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: e2e reads the `e2e-<env>` build profile only when it builds the test app, so a run that builds its own APK or downloads a test build no longer fails without one.

## 2.3.1

### Patch Changes

- [#247](https://github.com/arami-works/.github/pull/247) [`c510708`](https://github.com/arami-works/.github/commit/c51070858de3b5d3ff1afb7b47418eae6a0acdd1) Thanks [@cheunjm](https://github.com/cheunjm)! - The production button no longer fails when develop has not deployed the code yet: `plan` passes with a "Nothing released" warning naming the commit to press Develop on, and every target is skipped.

## 2.3.0

### Minor Changes

- [#239](https://github.com/arami-works/.github/pull/239) [`fb6a6c1`](https://github.com/arami-works/.github/commit/fb6a6c1728d4d213c12be46c3ccbb1f33f758934) Thanks [@cheunjm](https://github.com/cheunjm)! - Remove Slack notifications: `notify-merge.yml` is gone, and `cd.yml` drops the `notify` job, the `slack_channel` input and the `SLACK_BOT_TOKEN` input. Callers must stop passing `slack_channel` first.

### Patch Changes

- [#243](https://github.com/arami-works/.github/pull/243) [`cea631a`](https://github.com/arami-works/.github/commit/cea631aafee9241c98613ca9470b66796e51c492) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: each local app build gets its own empty TMPDIR, so a master build no longer reuses the develop bundle from the shared Metro cache (INF-2236).

## 2.2.0

### Minor Changes

- [#236](https://github.com/arami-works/.github/pull/236) [`0effd1f`](https://github.com/arami-works/.github/commit/0effd1f317c12681290bab46bae167578f232559) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: new `eas_upload` input (default `true`); `false` skips every `eas upload`, so builds reach testers through Firebase only.

## 2.1.2

### Patch Changes

- [#234](https://github.com/arami-works/.github/pull/234) [`227d008`](https://github.com/arami-works/.github/commit/227d008690b7c3a15192e9cb461effc617a62d29) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: a failed EAS upload of the e2e test build only warns, like the release uploads, so an exhausted EAS local-build quota no longer fails the app job.

## 2.1.1

### Patch Changes

- [#230](https://github.com/arami-works/.github/pull/230) [`4e12ea1`](https://github.com/arami-works/.github/commit/4e12ea17e83c52f541ae91d30831d77086febda1) Thanks [@cheunjm](https://github.com/cheunjm)! - aramiworks Figma and Storybook rule: a Flow, its Subflows and their Screens never share a name.

- [#231](https://github.com/arami-works/.github/pull/231) [`b0e8d15`](https://github.com/arami-works/.github/commit/b0e8d152ee2e8a2fe3c85ffb13591b6de7c0e822) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro.yml: Maestro installs per runner and version under `$RUNNER_TOOL_CACHE`, is reused when already present, and the step fails when the pinned version is not installed, so parallel Android and iOS jobs on one host no longer race the installer in `~/.maestro`.

- [#228](https://github.com/arami-works/.github/pull/228) [`b0bff5d`](https://github.com/arami-works/.github/commit/b0bff5d8059d368afa947d4c633a11f879e56a98) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro.yml: failed jobs scrub the test account (`E2E_EMAIL`, `E2E_PASSWORD`) from the artifact files before uploading them, since Maestro's debug output records flow variables.

## 2.1.0

### Minor Changes

- [#222](https://github.com/arami-works/.github/pull/222) [`e108edd`](https://github.com/arami-works/.github/commit/e108edd722c58d979ce2fa125d892bdc3f54b0d1) Thanks [@cheunjm](https://github.com/cheunjm)! - aramiworks 0.2.0: stories link the Figma variant they render (or the component set); no Stories frames, and the parity test drops the unique-node check.

### Patch Changes

- [#220](https://github.com/arami-works/.github/pull/220) [`1a37610`](https://github.com/arami-works/.github/commit/1a37610c48ce661b6f53426bdab820a5986d2439) Thanks [@cheunjm](https://github.com/cheunjm)! - The shared workflows call each other at `@v2`, fetch scripts from `v2` by default, and the caller templates use `@v2`.

- [#224](https://github.com/arami-works/.github/pull/224) [`2396f98`](https://github.com/arami-works/.github/commit/2396f9850f759ce93f9ad1ea76fd74d233203f64) Thanks [@cheunjm](https://github.com/cheunjm)! - `agent-rules-sync` names each changeset after the source commit, so a repo that still has an earlier one on main gets a new changeset in the PR.

- [#223](https://github.com/arami-works/.github/pull/223) [`5e89500`](https://github.com/arami-works/.github/commit/5e895000ca9c58de0ee609dd24fe1db980047974) Thanks [@cheunjm](https://github.com/cheunjm)! - `cd.yml`, `ci.yml` and `e2e-maestro.yml` restore setup-node's npm cache only on GitHub-hosted runners: on the Studio, which keeps its own `~/.npm`, the restore cost about 10 minutes per job.

- [#226](https://github.com/arami-works/.github/pull/226) [`65a5087`](https://github.com/arami-works/.github/commit/65a5087419a7205ff9ec8fb7ed66135e7baddade) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml: on develop, the pending-migrations check and the backend's history check fail when `supabase migration list` targets a `production` project, so a develop deploy whose `SUPABASE_PROJECT_REF` holds the main database's ref stops before `db push` (`cd_plan.py migrations --forbid-environment`).

- [#227](https://github.com/arami-works/.github/pull/227) [`7d93805`](https://github.com/arami-works/.github/commit/7d93805bd81feacb2a442c42ceddf3adbbee4b3a) Thanks [@cheunjm](https://github.com/cheunjm)! - The Firebase upload runs `npx firebase-tools` with a private npm cache per platform and run, so truncated files in the shared `~/.npm/_npx` can no longer break it. The cache is left out of the `cd-app` artifact.

## 2.0.0

### Major Changes

- [#219](https://github.com/arami-works/.github/pull/219) [`f0bc414`](https://github.com/arami-works/.github/commit/f0bc414165db1bf2a2e7ecf3835b644d3a2cb6ca) Thanks [@cheunjm](https://github.com/cheunjm)! - v2 removes the deprecated workflows and inputs (INF-2151 D14): `auto-label.yml`, `auto-update-branches.yml`, `db-migration-check.yml`, `ci-node.yml`, `ci-matrix.yml`, `changeset-prerelease.yml`, `release-candidate.yml`; `changeset-check.yml`'s `migration_paths` and `scripts_ref` (use `ci.yml`'s `migration_paths`); `openwiki-update.yml`'s `APP_ID`/`APP_PRIVATE_KEY` secrets and the `OPENWIKI_RUNNER` override; the release gate's `tag` input; the `workflow-templates/` (copy `fixtures/callers/` instead). Callers on `@v1` keep working; move to `@v2` by changing the ref.

## 1.8.0

### Minor Changes

- [#213](https://github.com/arami-works/.github/pull/213) [`e1f5c00`](https://github.com/arami-works/.github/commit/e1f5c008aeaf7946ed1087c27fb48dd608e4d0bf) Thanks [@cheunjm](https://github.com/cheunjm)! - Add `agent-rules-sync.yml`: syncs the aramiworks plugin rules into each repo's `AGENTS.md`/`CLAUDE.md` as a marked block, one PR per repo.

- [#212](https://github.com/arami-works/.github/pull/212) [`befdb57`](https://github.com/arami-works/.github/commit/befdb57c333af2a47c022bd379d9c2a194235b20) Thanks [@cheunjm](https://github.com/cheunjm)! - Add the `arami-works` Claude Code plugin marketplace with the `aramiworks` plugin: the `story-figma-sync` skill, the canonical `story-figma-parity.test.ts` and the Figma and Storybook rules.

### Patch Changes

- [#207](https://github.com/arami-works/.github/pull/207) [`34067ca`](https://github.com/arami-works/.github/commit/34067cac16f05b8c65aaad25d0323d5db64c7033) Thanks [@cheunjm](https://github.com/cheunjm)! - Rename the app-updates repo to foundation in the secrets manifest.

- [#209](https://github.com/arami-works/.github/pull/209) [`2bd9102`](https://github.com/arami-works/.github/commit/2bd9102e4c3dc8699e22cac4984e37c141a40ade) Thanks [@cheunjm](https://github.com/cheunjm)! - Manifest: aramiclaw deploy secrets for cd.yml (Supabase, App Store Connect, Apple team, Play).

## 1.7.0

### Minor Changes

- [#203](https://github.com/arami-works/.github/pull/203) [`cae6bc0`](https://github.com/arami-works/.github/commit/cae6bc046d883158dfcc79b7817bb5326331f257) Thanks [@cheunjm](https://github.com/cheunjm)! - `cd.yml`: `plan` runs the develop checks the release button's `cut` job ran and fails when nothing is ticked; production with no `tag` deploys the newest stable `vX.Y.Z`; `e2e_platforms` defaults to `platforms`; the checklist shows platforms; the `develop-status` and `e2e-status` jobs are gone. The release gate accepts `develop.yml` and proves deploys from the target jobs, still accepting the old proof.

- [#202](https://github.com/arami-works/.github/pull/202) [`cd6ae37`](https://github.com/arami-works/.github/commit/cd6ae3776af325e9048cf65f595e6c6d39385783) Thanks [@cheunjm](https://github.com/cheunjm)! - `ci.yml` takes `migration_paths`: on pull requests a `migrations` step writes the risk report to the job summary and fails the gate on an unmarked contract change or a contract migration without a minor changeset.

- [#204](https://github.com/arami-works/.github/pull/204) [`20e66a2`](https://github.com/arami-works/.github/commit/20e66a2617e72728c94e40c26908f65ea54a7841) Thanks [@cheunjm](https://github.com/cheunjm)! - `decision-dispatch.yml` also dispatches merged `feat/` and `fix/` branches without the label; `notify-merge.yml` skips wiki and Version PR merges; `openwiki-update.yml` skips when nothing but the wiki, changesets, the changelog or Version merges landed since its last update; the Version PR job is named `bump`.

### Patch Changes

- [#200](https://github.com/arami-works/.github/pull/200) [`c94f2b0`](https://github.com/arami-works/.github/commit/c94f2b07859ae79553e54c7ffe3d374125b88a27) Thanks [@cheunjm](https://github.com/cheunjm)! - Manage pipeline secrets for the new arami-works/app-updates repo.

- [#205](https://github.com/arami-works/.github/pull/205) [`42fc62c`](https://github.com/arami-works/.github/commit/42fc62ce41fa4d1b9bd0552d6820d66ea19403fc) Thanks [@cheunjm](https://github.com/cheunjm)! - Caller templates follow starlog: `PR`, `Main`, `Develop` and `Production`, with every button box off by default and no `tag` input; docs updated.

## 1.6.0

### Minor Changes

- [#198](https://github.com/arami-works/.github/pull/198) [`4006147`](https://github.com/arami-works/.github/commit/4006147c3b36dc0758f166132ed454f428cd30c9) Thanks [@cheunjm](https://github.com/cheunjm)! - The production gate no longer requires `ci / gate` on the tag commit: the release button runs CI before it deploys, and the tag must match a develop deploy. Caller templates move CI into the Pull request workflow and the release button (renamed Release develop), so app repos run no CI on pushes to main.

## 1.5.9

### Patch Changes

- [#194](https://github.com/arami-works/.github/pull/194) [`e7b19de`](https://github.com/arami-works/.github/commit/e7b19de5163acaa4a93d4c939331ae5d61cc89e6) Thanks [@cheunjm](https://github.com/cheunjm)! - Run the EAS upload after Firebase and store submit, and make its failure a warning, so an EAS quota error no longer blocks distribution.

- [#196](https://github.com/arami-works/.github/pull/196) [`56ce6f0`](https://github.com/arami-works/.github/commit/56ce6f0c969257f38f81689152b23d6042228bb0) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: the `<env>-internal` APK is no longer uploaded to EAS (it goes to Firebase and this run's e2e only), so a release uses one EAS upload instead of two.

## 1.5.8

### Patch Changes

- [#192](https://github.com/arami-works/.github/pull/192) [`66fff76`](https://github.com/arami-works/.github/commit/66fff766afd8f9783c399649209bfffc50346aaf) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: the installable Android profile is `<env>-internal` (legacy `<env>-apk` still works when no `-internal` profile exists); it must build an APK.

## 1.5.7

### Patch Changes

- [#191](https://github.com/arami-works/.github/pull/191) [`ef60977`](https://github.com/arami-works/.github/commit/ef60977a184232baddd08598a49ee39479e8fefe) Thanks [@cheunjm](https://github.com/cheunjm)! - cd: Firebase App Distribution always gets an Android APK; a store AAB release also builds `<env>-apk`, and the AAB only goes to the store.

- [#189](https://github.com/arami-works/.github/pull/189) [`ae14bb7`](https://github.com/arami-works/.github/commit/ae14bb7e293ea9ef94137537fc89278824303615) Thanks [@cheunjm](https://github.com/cheunjm)! - `sync-secrets.py` and `apply-rulesets.py` take each repo's GitHub owner from the manifest (default `arami-works`, personal repos `cheunjm`) instead of one `--owner`, and the manifest uses the renamed `aramiclaw` and `design`.

## 1.5.6

### Patch Changes

- [#186](https://github.com/arami-works/.github/pull/186) [`bb73b91`](https://github.com/arami-works/.github/commit/bb73b9145c00af303e0d3e677ac313f1c393618d) Thanks [@cheunjm](https://github.com/cheunjm)! - cd retries `eas upload` and the Firebase distribute twice after a failure, so a network blip no longer throws away a finished native build.

## 1.5.5

### Patch Changes

- [#184](https://github.com/arami-works/.github/pull/184) [`6d4ddb8`](https://github.com/arami-works/.github/commit/6d4ddb8d9827b963ba514fde4a7a629a3b305c7a) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e reads an installed APK's application id with `aapt2`, since `apkanalyzer` fails to parse some Expo manifests.

## 1.5.4

### Patch Changes

- [#181](https://github.com/arami-works/.github/pull/181) [`362f194`](https://github.com/arami-works/.github/commit/362f1947c6e9338c886db974fed491ab3549c205) Thanks [@cheunjm](https://github.com/cheunjm)! - The production gate ignores `openwiki/` changes between the develop-tested commit and the release tag, so a wiki merge after a release press no longer blocks production.

- [#183](https://github.com/arami-works/.github/pull/183) [`90ccd7b`](https://github.com/arami-works/.github/commit/90ccd7b858092eab9e9f273cdd82e8b222efe5ff) Thanks [@cheunjm](https://github.com/cheunjm)! - Point every reusable workflow, action and script at arami-works/.github after the org move, and default the secret and ruleset scripts to the arami-works owner.

## 1.5.3

### Patch Changes

- [#179](https://github.com/cheunjm/.github/pull/179) [`0793304`](https://github.com/cheunjm/.github/commit/0793304e666d6eea97638ead2a2cc41856ac1798) Thanks [@cheunjm](https://github.com/cheunjm)! - OpenWiki merges no longer carry `[skip ci]`, so `ci / gate` runs on the merge and the release button works right after a wiki merge.

## 1.5.2

### Patch Changes

- [#178](https://github.com/cheunjm/.github/pull/178) [`886d0e6`](https://github.com/cheunjm/.github/commit/886d0e621f3b0b57083788ae3eaab5c4c86ae61a) Thanks [@cheunjm](https://github.com/cheunjm)! - Reuse the Android APK built by this run as the e2e build instead of building e2e-<env> again.

- [#175](https://github.com/cheunjm/.github/pull/175) [`50b53e4`](https://github.com/cheunjm/.github/commit/50b53e49e3911c250d343ae3a3ec1d7ccc08cff0) Thanks [@cheunjm](https://github.com/cheunjm)! - Pass the Maestro test account and installed app id to flows as MAESTRO_E2E_EMAIL, MAESTRO_E2E_PASSWORD and MAESTRO_APP_ID.

## 1.5.1

### Patch Changes

- [#173](https://github.com/cheunjm/.github/pull/173) [`0805eb6`](https://github.com/cheunjm/.github/commit/0805eb6c176e02f0263fdab3c1b70eac32408c55) Thanks [@cheunjm](https://github.com/cheunjm)! - changeset-version.yml drops pending changesets when every one is empty (e.g. the OpenWiki bot's openwiki-docs.md), so the release run publishes instead of stopping at "All changesets are empty".

## 1.5.0

### Minor Changes

- [#167](https://github.com/cheunjm/.github/pull/167) [`1c3dd0b`](https://github.com/cheunjm/.github/commit/1c3dd0b351c65af875cfdf7c04702ca8dbcfd869) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml runs the D46 master release gate in plan and posts one Slack release summary from a notify job.

- [#167](https://github.com/cheunjm/.github/pull/167) [`1c3dd0b`](https://github.com/cheunjm/.github/commit/1c3dd0b351c65af875cfdf7c04702ca8dbcfd869) Thanks [@cheunjm](https://github.com/cheunjm)! - cd.yml gains working_directory, and this repo self-tests it with dry runs against an Expo fixture; the release and production button callers ship as templates in fixtures/callers.

- [#167](https://github.com/cheunjm/.github/pull/167) [`1c3dd0b`](https://github.com/cheunjm/.github/commit/1c3dd0b351c65af875cfdf7c04702ca8dbcfd869) Thanks [@cheunjm](https://github.com/cheunjm)! - Add the shared `cd.yml` deploy workflow (backend, app, web, Storybook and e2e checkboxes for the develop and master buttons) with its `scripts/cd_plan.py` and `scripts/cd_app.py` helpers.

- [#166](https://github.com/cheunjm/.github/pull/166) [`b09f437`](https://github.com/cheunjm/.github/commit/b09f437751306606e8ee33e5768d2bd2e4c6ed75) Thanks [@cheunjm](https://github.com/cheunjm)! - The release button no longer cuts rc tags or GitHub prereleases, and the production gate checks the newest commit deployed to develop instead of the latest rc.

### Patch Changes

- [#171](https://github.com/cheunjm/.github/pull/171) [`8c0a15d`](https://github.com/cheunjm/.github/commit/8c0a15d2d89fa0fa9b3192bad04dd1f3a433bc6b) Thanks [@cheunjm](https://github.com/cheunjm)! - The release gate now proves develop deploys from the release-button run jobs (develop-status, e2e-status) instead of commit statuses, so a forged status cannot unlock production.

## 1.4.0

### Minor Changes

- [#161](https://github.com/cheunjm/.github/pull/161) [`6586952`](https://github.com/cheunjm/.github/commit/65869528b170695e04b413701a5df533bf582f2d) Thanks [@cheunjm](https://github.com/cheunjm)! - Add migration contract guard (`block_destructive`, `migration_paths`) and the `app-json` version sync for the Version PR.

### Patch Changes

- [#163](https://github.com/cheunjm/.github/pull/163) [`4650516`](https://github.com/cheunjm/.github/commit/46505165e508f2980c79c9d4508853edc4348d54) Thanks [@cheunjm](https://github.com/cheunjm)! - `openwiki-update.yml`: when the OpenWiki planner exits without a plan (a model flake), the run retries once from a clean `openwiki/` instead of failing.

## 1.3.0

### Minor Changes

- [#160](https://github.com/cheunjm/.github/pull/160) [`9efb021`](https://github.com/cheunjm/.github/commit/9efb02108853cb48b20a5d7ccf3bbc0f0cd39ec8) Thanks [@cheunjm](https://github.com/cheunjm)! - `e2e-maestro.yml` takes a Studio slot on macOS and gains `app-artifact` (install a same-run build), `include-tags`, `environment` and the `E2E_TEST_ACCOUNTS` secret.

- [#158](https://github.com/cheunjm/.github/pull/158) [`88ab46a`](https://github.com/cheunjm/.github/commit/88ab46a583b12d5a41a2de0c34794a8222053e46) Thanks [@cheunjm](https://github.com/cheunjm)! - Add the `studio-lock` and `release-gate` composite actions for the CD stage.

### Patch Changes

- [#162](https://github.com/cheunjm/.github/pull/162) [`ba76471`](https://github.com/cheunjm/.github/commit/ba7647108c57ca7953fb5ef42e4d0de084d61187) Thanks [@cheunjm](https://github.com/cheunjm)! - `openwiki-update.yml`: the publish job bases the docs PR on the latest default branch instead of the triggering commit, so a queued run no longer opens a PR that conflicts with the docs the previous run merged.

## 1.2.1

### Patch Changes

- [#155](https://github.com/cheunjm/.github/pull/155) [`b445710`](https://github.com/cheunjm/.github/commit/b445710e5efd3f33fa496f7de937a9a1fb18015f) Thanks [@cheunjm](https://github.com/cheunjm)! - `openwiki-update.yml`: a failed generation no longer pushes its partial output over the open docs PR, and the merge waits for GitHub to compute mergeability before trying.

## 1.2.0

### Minor Changes

- [#151](https://github.com/cheunjm/.github/pull/151) [`a29d417`](https://github.com/cheunjm/.github/commit/a29d41742df0fcfd507bb4168636ea570b76b451) Thanks [@cheunjm](https://github.com/cheunjm)! - e2e-maestro: run Android on the Mac Studio (macOS arm64 emulator with a saved quick-boot snapshot) and default `android-runner` to `mac-studio-android` and `ios-runner` to `mac-studio-ios`.

## 1.1.2

### Patch Changes

- [#148](https://github.com/cheunjm/.github/pull/148) [`9d3726b`](https://github.com/cheunjm/.github/commit/9d3726bd819649a64d7dd3a0f3aef46613aaeff8) Thanks [@cheunjm](https://github.com/cheunjm)! - `openwiki-update.yml`: init PRs also carry the empty changeset, so `changeset / check` passes on them.

## 1.1.1

### Patch Changes

- [#146](https://github.com/cheunjm/.github/pull/146) [`4f7fe4e`](https://github.com/cheunjm/.github/commit/4f7fe4e8922a20987bc0cb92196693f8dbaab7a1) Thanks [@cheunjm](https://github.com/cheunjm)! - `openwiki-update.yml`: a repo whose `CLAUDE.md` is a symlink to `AGENTS.md` no longer fails with duplicated OpenWiki markers; only the link target is updated.

## 1.1.0

### Minor Changes

- [#143](https://github.com/cheunjm/.github/pull/143) [`142f6d9`](https://github.com/cheunjm/.github/commit/142f6d91d5b1440b38d8d8b457acc480e36e2b90) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] ci.yml is one job (`ci / gate` is the only check); the per-slot layout moves to ci-matrix.yml; caller workflows are named Checks and Release notes

- [#142](https://github.com/cheunjm/.github/pull/142) [`57a2806`](https://github.com/cheunjm/.github/commit/57a2806fc41c9c2d08f725a78f70c0aba920d947) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] ci.yml runs its slots in one job by default (`layout: single`, about 2 billed minutes per run; `matrix` keeps a check per slot) and ignores `openwiki/**`; openwiki-update opens wiki PRs with the arami-bot App and an empty changeset so they pass rulesets

### Patch Changes

- [#136](https://github.com/cheunjm/.github/pull/136) [`0447dfc`](https://github.com/cheunjm/.github/commit/0447dfc4769d0bf3484f057a5809b52a4739706c) Thanks [@cheunjm](https://github.com/cheunjm)! - fix(workflows): [INF-1983] major-tag.yml looks up the major tag exactly (git/ref) and resolves the release commit, so the first v1 is created; add a workflow_dispatch to point a major tag at an existing release

- [#138](https://github.com/cheunjm/.github/pull/138) [`4880ae6`](https://github.com/cheunjm/.github/commit/4880ae6f49276d6eae818d84a59a29a6ad0994f8) Thanks [@cheunjm](https://github.com/cheunjm)! - fix(workflows): [INF-1983] push major and prerelease tags with git instead of the refs API, which answers 403 for the App on commits that carry workflow files

## 1.0.0

### Major Changes

- [#115](https://github.com/cheunjm/.github/pull/115) [`1905423`](https://github.com/cheunjm/.github/commit/1905423e75b28432190ecb7511a751fafe8a2409) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(ci): [INF-1924] remove the reusable agent-review.yml (Review / openclaw); callers must drop their agent-review job

- [#122](https://github.com/cheunjm/.github/pull/122) [`f4d59ed`](https://github.com/cheunjm/.github/commit/f4d59ed18db0fd09ad53a77b951376b626b0a9dc) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(ci): [INF-1983] remove the reusable ci-autofix.yml; callers must drop their ci-autofix workflow

### Minor Changes

- [#89](https://github.com/cheunjm/.github/pull/89) [`3de9ea3`](https://github.com/cheunjm/.github/commit/3de9ea3e6a77e44d58b8b077f60787629a5f1338) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): add reusable OpenWiki update workflow and caller template

- [#90](https://github.com/cheunjm/.github/pull/90) [`dbb7cb6`](https://github.com/cheunjm/.github/commit/dbb7cb6314f8e85f068d60a83e0d83c3d649fe1d) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): [INF-1775] add reusable changeset-check, changeset-version and changeset-prerelease workflows

- [#92](https://github.com/cheunjm/.github/pull/92) [`3f874fd`](https://github.com/cheunjm/.github/commit/3f874fd684ff9fc0ef975f9597337e2de7b718b1) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): [INF-1782] openclaw is the only agent engine in agent-review and ci-autofix; runner now defaults to mac-studio and the PR-body markers are renamed to agent-review-summary

- [#113](https://github.com/cheunjm/.github/pull/113) [`aa5f39b`](https://github.com/cheunjm/.github/commit/aa5f39b535fdce8c3d9128d24a68eae487726d21) Thanks [@cheunjm](https://github.com/cheunjm)! - Add the reusable `e2e-maestro.yml` workflow: Maestro e2e on Android, iOS (Mac Studio) and web, with the device booted by the workflow and the app's setup, build and test passed in as commands.

- [#124](https://github.com/cheunjm/.github/pull/124) [`cdc1a5e`](https://github.com/cheunjm/.github/commit/cdc1a5e6b95d4993e3bde7b7aa4fd9a0022bb692) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): [INF-1982] add an opt-in trusted-publishing input to changeset-version for npm OIDC publishing without a token

- [#135](https://github.com/cheunjm/.github/pull/135) [`e018f70`](https://github.com/cheunjm/.github/commit/e018f7072dbd06407a8538a609607232ff6f6857) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] openwiki-update defaults to the mac-studio-openwiki runner label and the Studio LiteLLM (:4001, gpt-6.1-sol, Responses API), so callers pass nothing

- [#130](https://github.com/cheunjm/.github/pull/130) [`8052264`](https://github.com/cheunjm/.github/commit/8052264ddbee0981b5beb4e01d17729157995ab8) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] add release-candidate.yml, the button that cuts vX.Y.Z-next.N or vX.Y.Z-rc.N, deploys develop through the tag and, in package repos, publishes the prerelease under the matching npm dist-tag

- [#129](https://github.com/cheunjm/.github/pull/129) [`fb56c0d`](https://github.com/cheunjm/.github/commit/fb56c0d1c6443823b6b957198f8aecf625744d2b) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] add a `tag` input to changeset-version.yml that creates vX.Y.Z tags when the Version PR merges, and move the floating v<MAJOR> tag on each release

- [#133](https://github.com/cheunjm/.github/pull/133) [`325d36b`](https://github.com/cheunjm/.github/commit/325d36bf64a81a8a746cd11a91b36fe156c32166) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(scripts): [INF-1983] add scripts/apply-rulesets.py, which applies the default-branch ruleset (ci / gate, changeset / check, extras; admin bypass) from the manifest

- [#132](https://github.com/cheunjm/.github/pull/132) [`447383b`](https://github.com/cheunjm/.github/commit/447383ba0d63bc12c85eae775f61669230384dad) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(scripts): [INF-1983] add secrets.manifest.toml and scripts/sync-secrets.py, which push pipeline secrets from 1Password to every repo over stdin

- [#126](https://github.com/cheunjm/.github/pull/126) [`4c8c463`](https://github.com/cheunjm/.github/commit/4c8c463a6ffbd543a2e2bffebe05f3cb0cabb648) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(workflows): [INF-1983] add the shared stack-agnostic ci.yml (presets node, python, shell; one gate) and run it on fixtures in this repo's own CI (self.yml)

### Patch Changes

- [#94](https://github.com/cheunjm/.github/pull/94) [`de237b1`](https://github.com/cheunjm/.github/commit/de237b1618450171d2a06f67c8a7ac075c01cd38) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): [INF-1775] run the changeset workflows on the calling repo's CI_RUNNER (Mac Studio) when set

- [#91](https://github.com/cheunjm/.github/pull/91) [`91f6132`](https://github.com/cheunjm/.github/commit/91f613222c0b5d8a8a3822ecfdb5de17dbcfce20) Thanks [@cheunjm](https://github.com/cheunjm)! - fix(ci): [INF-1775] keep the ephemeral changesets install out of the Version Packages commit

- [#93](https://github.com/cheunjm/.github/pull/93) [`47a9bc2`](https://github.com/cheunjm/.github/commit/47a9bc2bf351e08aae664ff1f8d28f1f163a7742) Thanks [@cheunjm](https://github.com/cheunjm)! - docs(ci): [INF-1793] point the changeset-check error message at the cheunjm/.github docs instead of a file name

- [#95](https://github.com/cheunjm/.github/pull/95) [`5739822`](https://github.com/cheunjm/.github/commit/5739822935ccf2d37466b48cd9fc17b2d42f4c96) Thanks [@cheunjm](https://github.com/cheunjm)! - feat(ci): [INF-1795] add install-tooling input to changeset-version for repos that already install changesets

- [#96](https://github.com/cheunjm/.github/pull/96) [`fbcdc00`](https://github.com/cheunjm/.github/commit/fbcdc00c7fd5ad097ddea5fcb5e621400c723e35) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(ci): [INF-1807] add changesets with the shared check and version workflows

- [#98](https://github.com/cheunjm/.github/pull/98) [`d9ab190`](https://github.com/cheunjm/.github/commit/d9ab190bea4753bae0d56a0494881fda1f5b6baf) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(ci): [INF-1815] pin changesets/action to a commit SHA in changeset-version

- [#127](https://github.com/cheunjm/.github/pull/127) [`bac2a0f`](https://github.com/cheunjm/.github/commit/bac2a0f43f08e9ec7221c1158b56f59959f9a92d) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(workflows): [INF-1983] mark ci-node.yml deprecated in favour of ci.yml with preset: node (removed in v2)

- [#121](https://github.com/cheunjm/.github/pull/121) [`954b057`](https://github.com/cheunjm/.github/commit/954b0579f05bde237d82747486009819b4830614) Thanks [@cheunjm](https://github.com/cheunjm)! - The e2e-maestro install steps no longer append a PATH line to a self-hosted runner's ~/.zshrc and ~/.bash_profile on every run.

- [#13](https://github.com/cheunjm/.github/pull/13) [`f32c5c1`](https://github.com/cheunjm/.github/commit/f32c5c159910bab244c392d05eb9d4273781be36) Thanks [@cheunjm](https://github.com/cheunjm)! - chore: migrate org references from cheunjm to aramiworks

- [#16](https://github.com/cheunjm/.github/pull/16) [`630ac5f`](https://github.com/cheunjm/.github/commit/630ac5f18ec8ff91ec590043df80456851adab6b) Thanks [@cheunjm](https://github.com/cheunjm)! - chore: rename org from Arami-Works to aramiworks

- [#18](https://github.com/cheunjm/.github/pull/18) [`205ac47`](https://github.com/cheunjm/.github/commit/205ac478e0732603f7963737aacb0e1cf2cf441e) Thanks [@cheunjm](https://github.com/cheunjm)! - chore(ci): remove claude-code-review workflow (replaced by Greptile)
