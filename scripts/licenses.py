#!/usr/bin/env python3
"""Licence check for ci.yml's `licenses` slot (INF-2631). Stdlib only.

licenses.py check [--lockfile package-lock.json]

Every production package in the lockfile (not `dev`; `devOptional` ones can be installed in
production, so they count) must carry a licence on ALLOWED. An SPDX expression passes when any
side of an OR and every side of an AND is allowed. A lockfile entry with no licence falls back to
the installed package's package.json (`license`, or the old `licenses` list); still none fails.
Our own @aramiworks/* packages are exempt.

ALLOWED is every licence the seven node repos shipped on 2026-12-26: a PR that brings in another
fails until a .github PR adds it here on purpose.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

ALLOWED = frozenset(
    {
        "0BSD",
        "Apache-2.0",
        "BlueOak-1.0.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "CC-BY-4.0",
        "CC0-1.0",
        "FSL-1.1-Apache-2.0",
        "FSL-1.1-MIT",
        "ISC",
        "LGPL-3.0-or-later",
        "MIT",
        "MPL-2.0",
        "OFL-1.1",
        "Python-2.0",
        "Unlicense",
    }
)
EXEMPT = ("@aramiworks/",)
TOKEN = re.compile(r"\(|\)|[^\s()]+")


class Unreadable(ValueError):
    pass


def allowed(expression: str, allow: frozenset[str] = ALLOWED) -> bool:
    """Whether an SPDX expression is satisfied by the allow-list (OR: any side, AND: every side).

    `X WITH exception` counts as X; `+` (an old "or later") is dropped."""
    tokens = TOKEN.findall(expression)
    pos = 0

    def peek() -> str | None:
        return tokens[pos] if pos < len(tokens) else None

    def take() -> str:
        nonlocal pos
        if pos >= len(tokens):
            raise Unreadable(expression)
        pos += 1
        return tokens[pos - 1]

    def term() -> bool:
        token = take()
        if token == "(":
            value = either()
            if take() != ")":
                raise Unreadable(expression)
        elif token in (")", "AND", "OR", "WITH"):
            raise Unreadable(expression)
        else:
            value = token.rstrip("+") in allow
        if peek() == "WITH":
            take()
            take()
        return value

    def both() -> bool:
        value = term()
        while peek() == "AND":
            take()
            value = term() and value
        return value

    def either() -> bool:
        value = both()
        while peek() == "OR":
            take()
            value = both() or value
        return value

    value = either()
    if peek() is not None:
        raise Unreadable(expression)
    return value


def declared(manifest: dict) -> str:
    """The licence a package.json or lockfile entry declares, as one SPDX expression ("" if none)."""
    lic = manifest.get("license")
    if isinstance(lic, dict):
        lic = lic.get("type")
    if isinstance(lic, str) and lic.strip():
        return lic.strip()
    old = manifest.get("licenses")
    if isinstance(old, list):
        names = [x.get("type") if isinstance(x, dict) else x for x in old]
        names = [n for n in names if isinstance(n, str) and n.strip()]
        if names:
            return " OR ".join(names)
    return ""


def installed(root: Path) -> Callable[[str], dict]:
    def read(path: str) -> dict:
        manifest = root / path / "package.json"
        try:
            return json.loads(manifest.read_text())
        except (OSError, ValueError):
            return {}

    return read


def packages(lock: dict) -> dict:
    """The lockfile's `packages` map; any other shape fails closed, since an empty or unknown
    format would otherwise pass with nothing checked."""
    if lock.get("lockfileVersion") not in (2, 3):
        raise Unreadable(
            f"lockfileVersion {lock.get('lockfileVersion')!r} (need 2 or 3)"
        )
    found = lock.get("packages")
    if not isinstance(found, dict) or "" not in found:
        raise Unreadable("no `packages` map with a root entry")
    return found


def problems(lock: dict, read: Callable[[str], dict]) -> list[str]:
    found: list[str] = []
    for path, entry in sorted(packages(lock).items()):
        if "node_modules/" not in path or entry.get("dev") or entry.get("link"):
            continue
        installed_manifest = read(path)
        # An npm alias installs another package under the path's name, so both must be ours.
        names = {
            path.rsplit("node_modules/", 1)[-1],
            entry.get("name") or "",
            installed_manifest.get("name") or "",
        } - {""}
        name = path.rsplit("node_modules/", 1)[-1]
        if all(n.startswith(EXEMPT) for n in names):
            continue
        version = installed_manifest.get("version") or entry.get("version", "?")
        # The installed package.json is what ships; the lockfile entry only covers packages not
        # installed on this platform (other OSes' optional binaries).
        lic = declared(installed_manifest) or declared(entry)
        if not lic:
            found.append(f"{name}@{version}: no licence")
            continue
        try:
            ok = allowed(lic)
        except Unreadable:
            found.append(f"{name}@{version}: unreadable licence {lic!r}")
            continue
        if not ok:
            found.append(f"{name}@{version}: {lic}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument(
        "--lockfile",
        help="default: npm-shrinkwrap.json if present, else package-lock.json",
    )
    args = parser.parse_args(argv)

    shrinkwrap = Path("npm-shrinkwrap.json")
    lockfile = Path(
        args.lockfile or (shrinkwrap if shrinkwrap.exists() else "package-lock.json")
    )
    try:
        lock = json.loads(lockfile.read_text())
        found = problems(lock, installed(lockfile.parent))
    except (OSError, ValueError) as err:
        print(f"::error::cannot check licences in {lockfile}: {err}")
        return 1
    count = sum(
        1
        for path, entry in packages(lock).items()
        if "node_modules/" in path and not entry.get("dev")
    )
    if found:
        for line in dict.fromkeys(found):
            print(f"::error::licence not allowed: {line}")
        print(
            f"{len(found)} of {count} production packages carry a licence outside the allow-list. "
            "Replace the dependency, or add the licence to ALLOWED in arami-works/.github "
            "scripts/licenses.py (INF-2631)."
        )
        return 1
    print(f"licences ok: {count} production packages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
