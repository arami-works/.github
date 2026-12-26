#!/usr/bin/env python3
"""Publish guard for changeset-version.yml (INF-2628). Stdlib only.

publish_guard.py [--wait SECONDS] [--interval SECONDS] -- <publish command...>

Runs the publish command (`npx changeset publish`), passing its output through. When it fails
only because npm already holds a version (E409 "Cannot publish over previously staged version",
or "previously published"), the release did happen: npm staged the version and makes it live a
little later (foundation's monitoring@0.1.1 went live 80 s after the run failed). The guard then
waits up to `--wait` seconds for npm (`npm view --prefer-online`) to show every such version,
requires npm's `gitHead` for it to be the commit being released, creates the git tag `changeset publish` skipped for it, records the tag in CHANGESETS_OUTPUT so
changesets/action pushes it and creates the GitHub release, and exits 0 with a warning.

Any other failure, a conflict whose version never shows up or was built from another commit
(or names none), or output the guard cannot read keeps
the command's exit code: a release is only green when npm has every version.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
FAILED_HEADER = "Some packages failed to publish"
PACKAGE = re.compile(r"^(@[^@\s/]+/[^@\s]+|[^@\s]+)@(\d\S*)$")
REASON = re.compile(r"^[└|`\-\s]*(E\d{3}\b.*)$")
CONFLICT = re.compile(r"\bE409\b|previously (staged|published)", re.IGNORECASE)


@dataclass(frozen=True)
class Failure:
    name: str
    version: str
    reason: str

    @property
    def conflict(self) -> bool:
        return bool(CONFLICT.search(self.reason))


def failures(output: str) -> list[Failure]:
    """The packages under `changeset publish`'s "Some packages failed to publish" list.

    Each is a `name@version` line, followed by an `└ E<code>: ...` line when npm gave a reason.
    """
    lines = [ANSI.sub("", line).strip() for line in output.splitlines()]
    try:
        start = next(i for i, line in enumerate(lines) if FAILED_HEADER in line)
    except StopIteration:
        return []
    found: list[Failure] = []
    for line in lines[start + 1 :]:
        if not line:
            continue
        package = PACKAGE.match(line)
        if package:
            found.append(Failure(package[1], package[2], ""))
            continue
        reason = REASON.match(line)
        if reason and found and not found[-1].reason:
            found[-1] = Failure(found[-1].name, found[-1].version, reason[1])
            continue
        break
    return found


def tag_name(name: str, version: str, root: dict) -> str:
    """The tag `changeset publish` gives a release: name@version in a workspace, else vX.Y.Z."""
    return f"{name}@{version}" if root.get("workspaces") else f"v{version}"


def on_npm(name: str, version: str) -> str | None:
    """The commit npm says the live version was built from (`gitHead`), "" when it names none,
    or None while npm does not show the version."""
    result = subprocess.run(
        [
            "npm",
            "view",
            f"{name}@{version}",
            "version",
            "gitHead",
            "--json",
            "--prefer-online",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout or "null")
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or data.get("version") != version:
        return None
    return str(data.get("gitHead") or "")


def head_commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


def wait_for(
    pending: list[Failure],
    lookup: Callable[[str, str], str | None],
    wait: float,
    interval: float,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> tuple[dict[Failure, str], list[Failure]]:
    """Polls npm until every version is live or `wait` runs out.

    Returns each live version's gitHead, and the versions npm still does not show."""
    deadline = clock() + wait
    live: dict[Failure, str] = {}
    while True:
        for f in pending:
            commit = lookup(f.name, f.version)
            if commit is not None:
                live[f] = commit
        pending = [f for f in pending if f not in live]
        if not pending or clock() >= deadline:
            return live, pending
        sleep(interval)


def tag_exists(tag: str) -> bool:
    return (
        subprocess.run(
            ["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )


def create_tag(tag: str) -> None:
    # Annotated, as `changeset publish` makes them; the action pushes it through the API.
    subprocess.run(["git", "tag", "-a", tag, "-m", tag], check=True)


def record(output_file: str, tag: str, name: str) -> None:
    with open(output_file, "a", encoding="utf-8") as out:
        out.write(
            json.dumps({"type": "git-tag", "tag": tag, "packageName": name}) + "\n"
        )


def run(command: list[str]) -> tuple[int, str]:
    """Runs the command, echoing its output as it comes, and returns its exit code and output."""
    proc = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
    )
    seen: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        seen.append(line)
    return proc.wait(), "".join(seen)


def guard(
    code: int,
    output: str,
    root: dict,
    wait: float,
    interval: float,
    head: str = "",
    lookup: Callable[[str, str], str | None] = on_npm,
    has_tag: Callable[[str], bool] = tag_exists,
    make_tag: Callable[[str], None] = create_tag,
    output_file: str | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    if code == 0:
        return 0
    failed = failures(output)
    if not failed:
        return code
    others = [f for f in failed if not f.conflict]
    if others:
        names = ", ".join(f"{f.name}@{f.version}" for f in others)
        print(
            f"publish guard: {names} failed for another reason than a version npm already holds"
        )
        return code

    names = ", ".join(f"{f.name}@{f.version}" for f in failed)
    print(
        f"publish guard: npm already holds {names}; waiting up to {int(wait)} s for it to go live"
    )
    live, missing = wait_for(failed, lookup, wait, interval, sleep, clock)
    if missing:
        names = ", ".join(f"{f.name}@{f.version}" for f in missing)
        print(f"::error::npm still does not show {names} after {int(wait)} s")
        return code
    # Only a version built from this commit counts: npm may hold one published from another
    # branch (monitoring@0.1.1 came from the Version PR's head, not main), and tagging this
    # commit with it would name code npm does not serve.
    foreign = [f for f in failed if not head or live[f] != head]
    if foreign:
        for f in foreign:
            built = live[f] or "no gitHead"
            print(
                f"::error::npm's {f.name}@{f.version} was built from {built}, not this commit "
                f"({head or 'unknown'}); not tagging it"
            )
        return code

    for f in failed:
        tag = tag_name(f.name, f.version, root)
        if not has_tag(tag):
            make_tag(tag)
        if output_file:
            record(output_file, tag, f.name)
        else:
            print(
                f"::warning::CHANGESETS_OUTPUT is not set: push {tag} and create its release by hand"
            )
    print(
        f"::warning::npm already held {names} (E409) and now shows it; tagged it and treated the "
        "publish as done (INF-2628)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--wait", type=float, default=600, help="seconds to wait for npm"
    )
    parser.add_argument(
        "--interval", type=float, default=15, help="seconds between npm checks"
    )
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("no publish command given")

    code, output = run(command)
    root_file = Path("package.json")
    root = json.loads(root_file.read_text()) if root_file.exists() else {}
    return guard(
        code,
        output,
        root,
        args.wait,
        args.interval,
        head=head_commit() if code else "",
        output_file=os.environ.get("CHANGESETS_OUTPUT"),
    )


if __name__ == "__main__":
    sys.exit(main())
