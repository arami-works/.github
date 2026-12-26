## 1. Guard

- [x] 1.1 `scripts/publish_guard.py` with tests (`scripts/test_publish_guard.py`), using the failed run's output
- [x] 1.2 `changeset-version.yml` fetches it at `scripts-ref` and wraps `publish`
- [x] 1.3 End-to-end run with a fake npm: a staged version that goes live passes and is tagged; one that never does stays red
- [x] 1.4 CLAUDE.md row and changeset
- [x] 1.5 Require npm's `gitHead` to be the released commit (D5, security review)

## 2. Release

- [x] 2.1 Merge, release `.github` (Version PR), confirm `v2` carries the guard
- [x] 2.2 Next foundation or design release passes through the guard (log shows the command run under `publish_guard.py`): foundation run 51942256336
- [x] 2.3 Archive this change
