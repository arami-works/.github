## Context

Before writing this, gitleaks 8.30.1 with its default rules scanned the full history of arami, aramiclaw, giveandtake, starlog, expo-app-template, design, foundation and .github. It found 23 findings, all public values: Figma `fileKey` / `FIGMA_FILE_KEY` (generic-api-key), the Supabase CLI demo anon key (jwt, `iss: supabase-demo`) and Firebase `google-services.json` keys (gcp-api-key, generic-api-key).

## Decisions

### D1: A step in `ci / gate`, not a slot or a new check
- **Options:** A) step beside `Migrations`, folded into the Gate; B) a slot; C) its own reusable workflow and required check.
- **Choice:** A. A slot is skipped by `paths_ignore` and waits for the install, yet docs can leak a key too. A separate check needs a caller change and a ruleset update in every repo.
- Proposed by: ai · Chosen by: ai · Impact: med

### D2: Scan only the PR's commits
- **Options:** A) `--log-opts=<merge-base>..HEAD`; B) the whole tree; C) full history.
- **Choice:** A. It fails only on what the PR adds, so an old finding never turns every PR red, and it stays fast.
- Proposed by: ai · Chosen by: ai · Impact: med

### D3: One shared config at `scripts_ref`; per-repo exceptions by fingerprint
- **Options:** A) `templates/gitleaks.toml` in this repo, fetched like `contract_check.py`, plus each repo's `.gitleaksignore`; B) a `.gitleaks.toml` in every repo.
- **Choice:** A. One allowlist for values every app shares. A repo can only silence a single finding, not a rule.
- Proposed by: ai · Chosen by: ai · Impact: low

### D4: A pinned binary, verified by checksum
- **Options:** A) download the release tarball and check its sha256; B) `gitleaks/gitleaks-action`.
- **Choice:** A. The action needs a paid license for organization accounts. The pinned checksum keeps a swapped release asset out.
- Linux x64 (hosted runners) and macOS arm64 (the Studio) are pinned; any other runner fails the step and names itself.
- Proposed by: ai · Chosen by: ai · Impact: low
