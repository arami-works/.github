## ADDED Requirements

### Requirement: App changes need no flow change
`e2e-check.yml` SHALL NOT fail a pull request because its diff changes the app without changing `.maestro/` or `e2e/web/`, and SHALL NOT read the PR body. `source_paths` and `ignore_paths` SHALL stay accepted as inputs and be ignored (INF-2540 D7).

#### Scenario: Analytics wiring
- **WHEN** a PR changes `src/app/layouts/RootLayout.tsx` and nothing under `.maestro/` or `e2e/web/`, and every `testID` is covered
- **THEN** `e2e / check` passes

#### Scenario: Old caller input
- **WHEN** a caller still passes `source_paths`
- **THEN** the workflow accepts it and the check ignores it

## REMOVED Requirements

### Requirement: App changes update the e2e tests
**Reason**: the rule asked for flow edits or an unverified waiver on every app change, and did not catch the iOS-only failures it was meant to prevent (INF-2540 D7).
**Migration**: none. The `testID` coverage check still makes new UI reach both suites.

### Requirement: Waiver with a reason
**Reason**: nothing verified the reason; with the diff rule gone there is nothing to waive.
**Migration**: delete `e2e: none` lines from PR templates. Callers may drop `edited` from their `pull_request` types.

### Requirement: Platform off
**Reason**: it switched off the removed diff rule; the coverage check keeps its own switch ("Coverage follows the platform switches").
**Migration**: none. An empty `native_paths` or `web_paths` still turns that platform's coverage off.
