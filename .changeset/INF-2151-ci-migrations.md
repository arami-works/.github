---
".github": minor
---

`ci.yml` takes `migration_paths`: on pull requests a `migrations` step writes the risk report to the job summary and fails the gate on an unmarked contract change or a contract migration without a minor changeset.
