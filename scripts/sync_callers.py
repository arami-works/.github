#!/usr/bin/env python3
"""Copy the app caller workflows into an app repo (INF-2534).

    python3 scripts/sync_callers.py --callers fixtures/callers --repo ../starlog

Each file in FILES is copied from <callers> to .github/workflows/ in <repo>, byte for byte,
so every app runs the same PR checks and has the same Rollback button (INF-2560). A file that already matches is left alone. Prints
each changed path, one per line; prints nothing when the repo is in sync. Never deletes,
and never touches another workflow (develop.yml, main.yml, production.yml).
"""

import argparse
import filecmp
import shutil
import sys
from pathlib import Path

FILES = ("pr.yml", "e2e-check.yml", "title.yml", "ota-rollback.yml")


def sync(callers: Path, repo: Path) -> list[str]:
    changed: list[str] = []
    for name in FILES:
        src = callers / name
        if not src.is_file():
            raise ValueError(f"missing template: {src}")
        dst = repo / ".github" / "workflows" / name
        if dst.is_file() and filecmp.cmp(src, dst, shallow=False):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        changed.append(dst.relative_to(repo).as_posix())
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--callers", required=True, type=Path)
    parser.add_argument("--repo", required=True, type=Path)
    args = parser.parse_args()
    try:
        changed = sync(args.callers, args.repo)
    except ValueError as e:
        print(f"sync_callers: {e}", file=sys.stderr)
        return 2
    for path in changed:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
