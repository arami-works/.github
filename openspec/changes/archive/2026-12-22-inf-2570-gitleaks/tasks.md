## 1. Shared workflow (this repo)

- [x] 1.1 `templates/gitleaks.toml`: default rules plus the three public-value allowlists (D3)
- [x] 1.2 `ci.yml`: `Gitleaks` step and `gitleaks` input; the Gate fails on it (D1, D2, D4)
- [x] 1.3 `self.yml`: `ci` and `docs-only` scan this PR at its head; slot-only jobs turn it off
- [x] 1.4 Local check: full history of all 8 repos clean; a planted token and a non-demo JWT are caught
- [x] 1.5 Release `v2` (.github 2.26.0, #399)

## 2. Rollout

- [x] 2.1 A PR in an app shows the `gitleaks` line in the `ci / gate` summary
- [x] 2.2 Archive this change
