#!/usr/bin/env python3
"""Copy one kind of commit hook template into a repo (INF-2373).

    python3 scripts/sync_hooks.py --templates templates/hooks --kind npm --repo ../starlog

Every file under <templates>/<kind> is copied to the same path in <repo>, byte for
byte and with its exec bit. A file whose content and exec bit already match is left
alone. Prints each changed path, one per line; prints nothing when the repo is in
sync. Never deletes, and never touches a file the template does not have
(package.json, other hooks).
"""

import argparse
import filecmp
import os
import shutil
import sys
from pathlib import Path


def is_exec(path: Path) -> bool:
    return os.access(path, os.X_OK)


def sync(templates: Path, kind: str, repo: Path) -> list[str]:
    src_root = templates / kind
    if not src_root.is_dir():
        raise ValueError(f"unknown template kind: {kind}")
    changed: list[str] = []
    for src in sorted(p for p in src_root.rglob("*") if p.is_file()):
        rel = src.relative_to(src_root)
        dst = repo / rel
        if (
            dst.is_file()
            and filecmp.cmp(src, dst, shallow=False)
            and is_exec(src) == is_exec(dst)
        ):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        changed.append(rel.as_posix())
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--templates", required=True, type=Path)
    parser.add_argument("--kind", required=True)
    parser.add_argument("--repo", required=True, type=Path)
    args = parser.parse_args()
    try:
        changed = sync(args.templates, args.kind, args.repo)
    except ValueError as e:
        print(f"sync_hooks: {e}", file=sys.stderr)
        return 2
    for path in changed:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
