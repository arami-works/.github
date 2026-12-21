## ADDED Requirements

### Requirement: Every iOS e2e run has a device IPA
When e2e covers iOS, `build / ios` SHALL upload artifact `e2e-app-ios-device` holding an IPA installable on the Studio's iPhone: the `<env>` build when it is not store-signed, else the `<env>-internal` build. When the app has neither profile, the build SHALL fail naming the profile to add, before any e2e runs (INF-2540 D8).

#### Scenario: Store-signed env with an internal profile
- **WHEN** `<env>` builds a store-signed IPA and `eas.json` has `<env>-internal`
- **THEN** the `<env>-internal` IPA is uploaded as `e2e-app-ios-device`

#### Scenario: No installable profile
- **WHEN** `<env>` is store-signed and `eas.json` has no `<env>-internal`
- **THEN** `build / ios` fails with an error naming `<env>-internal`, and `e2e / ios` does not run

#### Scenario: No simulator build
- **WHEN** e2e covers iOS
- **THEN** no `e2e-<env>` simulator build is made and no `e2e-app-ios` artifact is uploaded
