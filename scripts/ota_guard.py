#!/usr/bin/env python3
"""OTA guard (INF-2475). Stdlib only.

Apps use the version's major.minor as the OTA runtime: a patch reaches every install of its
major.minor over the air, so a patch must not change the native side. A native change needs a
minor (or major) bump and ships through the stores. Fingerprints come from fingerprint.js.

ota_guard.py level --package NAME FILE...
    The highest bump the given changeset files ask for NAME: major, minor, patch or none.
ota_guard.py base-tag --version X.Y.Z
    Reads tag refs (refs/tags/vX.Y.Z, one per line) from stdin and writes `tag`: the newest
    stable vX.Y.* below X.Y.Z, the release whose installs this patch updates over the air.
    Empty for X.Y.0 (a store release) or when no such tag exists.
ota_guard.py compare BASE.json HEAD.json [--hint TEXT]
    Exits 1 when the two fingerprints differ, listing the native sources that changed.
    Sources in IGNORED (INF-2534) or under IGNORED_PREFIXES (INF-2592) never fail it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

RANK = {"none": 0, "patch": 1, "minor": 2, "major": 3}
LEVEL = {v: k for k, v in RANK.items()}
# Expo hashes package.json `scripts` when the android/ios scripts call `expo run:*`. npm scripts
# never ship in the binary, so renaming one must not ask for a store release (INF-2534).
IGNORED = frozenset({"packageJson:scripts"})
# app.config.ts loads @aramiworks/expo-config's compiled code, so Expo hashes it. What that code
# does to the native build is the resolved config, hashed as `expoConfig`; its config plugins stay
# hashed too. A change to the code alone is not native (INF-2592 D5).
IGNORED_PREFIXES = ("node_modules/@aramiworks/expo-config/build/",)


def ignored(key: str) -> bool:
    return key in IGNORED or key.startswith(IGNORED_PREFIXES)


def changeset_level(name: str, texts: list[str]) -> str:
    """Highest bump for `name` across changeset files; an empty changeset is `none`."""
    best = 0
    for text in texts:
        m = re.match(r"^---\r?\n([\s\S]*?)\r?\n?---", text)
        if not m:
            continue
        for line in m.group(1).splitlines():
            r = re.match(
                r"""^\s*["']?([^"':]+)["']?\s*:\s*(major|minor|patch|none)\s*$""", line
            )
            if r and r.group(1).strip() == name:
                best = max(best, RANK[r.group(2)])
    return LEVEL[best]


def parse_version(version: str) -> tuple[int, int, int]:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?", version.strip())
    if not m:
        raise ValueError(f"not a version: {version!r}")
    return tuple(int(x) for x in m.groups())  # type: ignore[return-value]


def base_tag(version: str, refs: list[str]) -> str:
    """Newest stable vX.Y.* tag below `version`; empty for X.Y.0 or none found."""
    major, minor, patch = parse_version(version)
    if patch == 0:
        return ""
    best = None
    for ref in refs:
        m = re.fullmatch(r"(?:refs/tags/)?v(\d+)\.(\d+)\.(\d+)", ref.strip())
        if not m:
            continue
        key = tuple(int(x) for x in m.groups())
        if (
            key[:2] == (major, minor)
            and key[2] < patch
            and (best is None or key > best)
        ):
            best = key
    return "" if best is None else "v{}.{}.{}".format(*best)


def changed_sources(base: dict, head: dict) -> list[str]:
    """Source keys whose hash differs, was added or was removed."""
    a = {s["key"]: s.get("hash") for s in base.get("sources", [])}
    b = {s["key"]: s.get("hash") for s in head.get("sources", [])}
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def compare(base: dict, head: dict) -> tuple[bool, list[str]]:
    if base.get("hash") == head.get("hash"):
        return True, []
    changed = [k for k in changed_sources(base, head) if not ignored(k)]
    return not changed, changed


def write_outputs(values: dict) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    text = "".join(f"{k}={v}\n" for k, v in values.items())
    if path:
        with open(path, "a") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="ota_guard.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lv = sub.add_parser("level")
    lv.add_argument("--package", required=True)
    lv.add_argument("files", nargs="*")
    bt = sub.add_parser("base-tag")
    bt.add_argument("--version", required=True)
    cp = sub.add_parser("compare")
    cp.add_argument("base")
    cp.add_argument("head")
    cp.add_argument("--hint", default="")
    args = ap.parse_args(argv)

    if args.cmd == "level":
        texts = [Path(f).read_text() for f in args.files if Path(f).name != "README.md"]
        print(changeset_level(args.package, texts))
        return 0
    if args.cmd == "base-tag":
        tag = base_tag(args.version, sys.stdin.read().splitlines())
        write_outputs({"tag": tag})
        return 0

    base = json.loads(Path(args.base).read_text())
    head = json.loads(Path(args.head).read_text())
    same, changed = compare(base, head)
    if same:
        skipped = [k for k in changed_sources(base, head) if ignored(k)]
        print(f"native fingerprint unchanged ({head.get('hash')})")
        for key in skipped:
            print(f"  ignored: {key} (not part of the native build)")
        return 0
    print(f"native fingerprint changed: {base.get('hash')} -> {head.get('hash')}")
    for key in changed:
        print(f"  changed: {key}")
    if args.hint:
        print(args.hint)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
