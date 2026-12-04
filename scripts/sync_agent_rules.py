#!/usr/bin/env python3
"""Sync a rules file from the aramiworks plugin into a repo's agent files (INF-2175).

Codex does not load Claude Code plugins, so the plugin's rules reach Codex as a marked
block in each repo's AGENTS.md and CLAUDE.md:

    <!-- ARAMIWORKS:<NAME>:START -->
    ...rules, verbatim...
    <!-- ARAMIWORKS:<NAME>:END -->

An existing block is replaced in place; a file without one gets it appended. Only files
that already exist are touched, and a CLAUDE.md that imports AGENTS.md (a line
`@AGENTS.md`) is skipped when AGENTS.md exists, so Claude does not load the block
twice. Prints the files it changed, one per line.

Usage: sync_agent_rules.py --rules <rules.md> --name <NAME> --repo <checkout dir>
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

AGENT_FILES = ("AGENTS.md", "CLAUDE.md")
NOTE = (
    "<!-- Synced from arami-works/.github plugins/aramiworks/rules/; "
    "edit it there, not here. -->"
)


def markers(name: str) -> tuple[str, str]:
    return f"<!-- ARAMIWORKS:{name}:START -->", f"<!-- ARAMIWORKS:{name}:END -->"


def render_block(rules: str, name: str) -> str:
    start, end = markers(name)
    return f"{start}\n{NOTE}\n\n{rules.strip()}\n\n{end}"


def apply_block(doc: str, block: str, name: str) -> str:
    """Return doc with its ARAMIWORKS:<name> block replaced by block, or block appended."""
    start, end = markers(name)
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
    if pattern.search(doc):
        return pattern.sub(lambda _: block, doc, count=1)
    body = doc.rstrip("\n")
    return f"{body}\n\n{block}\n" if body else f"{block}\n"


def imports_agents(doc: str) -> bool:
    return any(line.strip() == "@AGENTS.md" for line in doc.splitlines())


def sync(repo: Path, rules: str, name: str) -> list[str]:
    block = render_block(rules, name)
    changed = []
    for file_name in AGENT_FILES:
        path = repo / file_name
        if not path.is_file():
            continue
        doc = path.read_text(encoding="utf-8")
        if file_name == "CLAUDE.md" and imports_agents(doc) and (repo / "AGENTS.md").is_file():
            continue
        new = apply_block(doc, block, name)
        if new != doc:
            path.write_text(new, encoding="utf-8")
            changed.append(file_name)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rules", required=True, type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--repo", required=True, type=Path)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Z0-9-]+", args.name):
        parser.error("--name must be upper-case letters, digits and dashes")
    for file_name in sync(args.repo, args.rules.read_text(encoding="utf-8"), args.name):
        print(file_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
