## MODIFIED Requirements

### Requirement: Smoke e2e on production
The `e2e` target SHALL run `e2e-maestro.yml` after every publish: on the app platforms' test builds when `app` ran, and on `web` against the deployed site when `web` ran. It SHALL also run when the `e2e` box is ticked alone, and SHALL NOT run when `skip_e2e` is ticked. On `master` it SHALL run only flows tagged `smoke`.

#### Scenario: Production e2e
- **WHEN** the production button runs with app and web ticked
- **THEN** Maestro runs with `--include-tags smoke` on android, ios and web

#### Scenario: Develop app publish
- **WHEN** the develop button runs with only app ticked
- **THEN** e2e runs on the app platforms without the e2e box, and web is not tested

#### Scenario: Emergency release
- **WHEN** a button runs with web and skip_e2e ticked
- **THEN** web deploys and the e2e job is skipped
