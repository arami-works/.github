---
".github": minor
---

ci.yml scans the commits each PR adds with gitleaks (shared templates/gitleaks.toml; `.gitleaksignore` for single false positives) and fails ci / gate on a finding.
