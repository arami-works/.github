## Why

A Develop run's e2e result was readable only by downloading the failure artifact. Successful runs kept nothing, so a flow's history and its time could not be compared across runs. An audit on 2026-12-21 first read giveandtake's repeated iOS failures as flakiness. They were one real bug (INF-2515, recorded in INF-2540), which a per-flow view would have shown at once.

## What Changes

- Every native and web e2e job writes a **Flow results** table to its job summary: stage, flow, result and time per flow. A retried first attempt is shown but not counted.
- The `Redact test account` step runs on every run, not only failed ones. The redacted `report.xml` files upload as `e2e-<platform>-reports` on every run.
- Blocking is unchanged: INF-2540's rules (retry only infra errors, assertions fail fast) stay. There is no `flaky` tag (D1).

## Impact

- `e2e-maestro.yml` (android, ios, web jobs), `scripts/test_e2e_flow_results.py`, `CLAUDE.md`.
- One more small artifact per e2e job.
