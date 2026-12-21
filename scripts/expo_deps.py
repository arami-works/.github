#!/usr/bin/env python3
"""ci.yml's expo-deps slot (INF-2553, INF-2571).

`check --base <sha>` runs in the app's directory on a pull request:

1. It compares the app's dependencies at the merge base with HEAD: the dependency maps of
   package.json and the lockfile's packages (the root entry, which holds the app's own
   version, is ignored). When they are equal, as on a Version PR that only bumps
   `version`, it passes without running Expo.
2. Otherwise it runs `npx --no-install expo install --check` and judges each package Expo
   lists: off by a major or minor version fails, off by a patch only warns, so an Expo
   patch release never turns a PR red. A package the app keeps ahead of Expo's list on
   purpose belongs in package.json `expo.install.exclude`, which Expo honours itself.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

DEP_KEYS = (
    "dependencies",
    "devDependencies",
    "optionalDependencies",
    "peerDependencies",
    "overrides",
)
LINE = re.compile(r"^\s*(@?[^@\s]+)@(\S+)\s+-\s+expected version:\s+(.+?)\s*$")
VERSION = re.compile(r"(\d+)\.(\d+)")


def dependency_view(pkg: dict | None, lock: dict | None) -> dict:
    """What decides the installed dependencies: package.json's maps and the locked packages."""
    pkg = pkg or {}
    packages = dict((lock or {}).get("packages", {}))
    packages.pop("", None)
    return {"pkg": {k: pkg.get(k) for k in DEP_KEYS}, "lock": packages}


def deps_changed(base_pkg, head_pkg, base_lock, head_lock) -> bool:
    return dependency_view(base_pkg, base_lock) != dependency_view(head_pkg, head_lock)


def major_minor(text: str) -> tuple[int, int] | None:
    m = VERSION.search(text)
    return (int(m.group(1)), int(m.group(2))) if m else None


def judge(output: str) -> tuple[list[str], list[str]]:
    """Split `expo install --check` mismatches into (errors, warnings)."""
    errors, warnings = [], []
    for line in output.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        name, installed, expected = m.groups()
        have, want = major_minor(installed), major_minor(expected)
        msg = f"{name}@{installed}, Expo expects {expected}"
        if have is None or want is None or have != want:
            errors.append(msg)
        else:
            warnings.append(msg)
    return errors, warnings


def git_json(ref: str, path: str) -> dict | None:
    r = subprocess.run(
        ["git", "show", f"{ref}:{path}"], check=False, capture_output=True, text=True
    )
    return json.loads(r.stdout) if r.returncode == 0 else None


def check(base: str) -> int:
    prefix = subprocess.run(
        ["git", "rev-parse", "--show-prefix"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    mb = subprocess.run(
        ["git", "merge-base", base, "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    base_pkg, head_pkg = (
        git_json(ref, prefix + "package.json") for ref in (mb, "HEAD")
    )
    base_lock, head_lock = (
        git_json(ref, prefix + "package-lock.json") for ref in (mb, "HEAD")
    )
    if not deps_changed(base_pkg, head_pkg, base_lock, head_lock):
        print(
            "expo-deps: no dependency changed (package.json maps and locked packages are the same)"
        )
        return 0

    r = subprocess.run(
        ["npx", "--no-install", "expo", "install", "--check"],
        check=False,
        capture_output=True,
        text=True,
    )
    out = r.stdout + r.stderr
    print(out, end="")
    errors, warnings = judge(out)
    for w in warnings:
        print(
            f"::warning title=expo-deps::{w} (patch only; run npx expo install --fix when convenient)"
        )
    for e in errors:
        print(
            f"::error title=expo-deps::{e}: fix with npx expo install --fix, or list it in expo.install.exclude if it is ahead on purpose"
        )
    if errors:
        return 1
    if r.returncode != 0 and not warnings:
        print(
            "::error title=expo-deps::expo install --check failed without listing a package"
        )
        return 1
    return 0


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--base", required=True)
    args = p.parse_args(argv)
    return check(args.base)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
