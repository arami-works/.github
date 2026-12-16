## MODIFIED Requirements

### Requirement: Studio runner defaults
`android-runner` SHALL default to `mac-studio-e2e-android`, `ios-runner` to `mac-studio-e2e-ios` and `web-runner` to `ubuntu-latest`. The Studio's e2e runners are org runners shared by every app repo.

#### Scenario: Default runners
- **WHEN** a caller omits the runner inputs
- **THEN** the native jobs target the Studio e2e runners and web runs on `ubuntu-latest`
