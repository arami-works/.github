## Decisions

### D1 Per-flow results only, no non-blocking flaky tag
- **Problem:** INF-2558 was opened to separate flaky flows from real failures. INF-2540 (D1, D5) had already decided that assertions are real and fail fast, and that only infra errors retry. The giveandtake failures behind the issue were a real bug.
- **Options:**
  - A: per-flow results in the job summary plus reports uploaded on every run.
  - B: A plus a `flaky` tag that reports without blocking.
  - C: cancel the issue.
- **Choice:** A.
- **Rationale:** it keeps INF-2540's rules and makes every run's per-flow result and time readable. That time also informs INF-2559 (runner queueing). B would have hidden the sign-out bug.
- Proposed by: ai. Chosen by: human. Impact: low.

### D2 The summary reads redacted reports
- **Problem:** Maestro's reports can carry flow variables, including the test account.
- **Choice:** redaction runs on every run, and Flow results and Upload reports run after it. The upload needs `steps.redact.outcome == 'success'`, as the failure upload does.
- Proposed by: ai. Chosen by: ai. Impact: low.
