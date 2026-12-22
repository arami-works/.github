#!/usr/bin/env python3
"""Publish check for the Version Packages PR (INF-2601). Stdlib only.

npm trusted publishing (OIDC) cannot create a package: the first release of a new package fails
with ENEEDAUTH after the Version PR has merged, and the rest of the release goes on without it.
Run on the Version PR, this fails first, naming each package the PR releases that npmjs.org does
not know yet.

publish_check.py
    Reads the workspace packages at HEAD (the root's npm `workspaces`, else the root package), as
    changesets does. `changeset publish` sends each package that is not
    private and whose version npm lacks, whether or not this PR bumps it, so every package that
    publishes to npmjs.org (no other publishConfig.registry) as public (unscoped, or
    publishConfig.access "public") counts. Exits 1 when npmjs.org has never seen one of them.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

NPMJS = "https://registry.npmjs.org"


def publishes_to_npmjs(manifest: dict) -> bool:
    if (
        manifest.get("private")
        or not manifest.get("name")
        or not manifest.get("version")
    ):
        return False
    config = manifest.get("publishConfig") or {}
    registry = str(config.get("registry", NPMJS)).rstrip("/")
    if registry != NPMJS:
        return False
    # A scoped package is restricted unless it says otherwise; a 404 for it proves nothing.
    return not manifest["name"].startswith("@") or config.get("access") == "public"


def in_glob(directory: str, glob: str) -> bool:
    """A workspace glob such as packages/*: `*` stays within one path segment."""
    parts, pattern = directory.split("/"), glob.strip("/").split("/")
    return len(parts) == len(pattern) and all(map(fnmatch.fnmatchcase, parts, pattern))


def workspace(head: dict[str, dict]) -> dict[str, dict]:
    """The packages changesets manages: the root's npm workspaces, else the root alone."""
    root = head.get("package.json", {})
    globs = root.get("workspaces") or []
    if isinstance(globs, dict):
        globs = globs.get("packages") or []
    if not globs:
        return {"package.json": root} if root else {}
    return {
        path: manifest
        for path, manifest in head.items()
        if path != "package.json"
        and any(in_glob(path.removesuffix("/package.json"), g) for g in globs)
    }


def publishable(head: dict[str, dict]) -> list[str]:
    """Names of the packages `changeset publish` may send to npmjs.org."""
    return sorted(
        {m["name"] for m in workspace(head).values() if publishes_to_npmjs(m)}
    )


def missing(names: list[str], exists: Callable[[str], bool]) -> list[str]:
    return [name for name in names if not exists(name)]


def on_npmjs(name: str) -> bool:
    url = f"{NPMJS}/{urllib.parse.quote(name, safe='@')}"
    request = urllib.request.Request(
        url, headers={"Accept": "application/vnd.npm.install-v1+json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=30):
            return True
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


def manifests(ref: str) -> dict[str, dict]:
    """Every tracked package.json at ref, node_modules aside."""
    listing = ["git", "ls-tree", "-r", "--name-only", ref]
    paths = subprocess.run(
        listing, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    out = {}
    for path in paths:
        if not (path == "package.json" or path.endswith("/package.json")):
            continue
        if "node_modules/" in path:
            continue
        show = ["git", "show", f"{ref}:{path}"]
        text = subprocess.run(show, capture_output=True, text=True, check=True).stdout
        try:
            out[path] = json.loads(text)
        except json.JSONDecodeError:
            continue
    return out


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.split("\n\n")[0]).parse_args(argv)

    names = publishable(manifests("HEAD"))
    if not names:
        print("No package here publishes to npmjs.org")
        return 0
    print("Publishes to npmjs.org: " + ", ".join(names))
    gone = missing(names, on_npmjs)
    for name in gone:
        print(
            f"::error::{name} has never been published. npm trusted publishing cannot create a"
            " package: publish this version once by hand (npm publish --access public), add the"
            " release workflow as its trusted publisher on npmjs.com, then re-run this check."
        )
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
