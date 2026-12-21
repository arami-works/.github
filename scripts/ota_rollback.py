#!/usr/bin/env python3
"""The "Rollback" button (INF-2560): undo a bad over-the-air update on one channel.

  ota_rollback.py --environment develop|master --platforms android,ios --app-json app.json
                  [--group GROUP_ID] [--dry-run] [--eas "npx --yes eas-cli@X"]

Per platform it reads the channel's branch (`eas channel:view`) and the branch's updates,
newest first (`eas update:list`), then (D1, D3):
  - the newest update of that platform is the bad one;
  - the next older update with the same runtime version is republished
    (`eas update:republish --group`);
  - when there is none, or it is itself a roll-back-to-embedded, the platform's installs of
    that runtime go back to the bundle built into their binary
    (`eas update:roll-back-to-embedded`).
Every rollback publishes with a message starting `rollback:`. When the newest update already
is one (or is a roll-back-to-embedded) the button stops: the next older group would be the
bad update itself. `--group` names the update group to republish instead, which also goes
further back.

Nothing is published unless every platform has a plan: a stop on one platform fails the run
before the other publishes. `--dry-run` prints the plans and publishes nothing.

EAS runs from a stripped project in a temporary directory, holding only `name`, `slug`,
`owner` and `extra.eas.projectId` from the app's `app.json` (D4): no `npm ci`, no Doppler,
no plugins to resolve. EXPO_TOKEN comes from the environment. GITHUB_STEP_SUMMARY, when set,
receives the plans.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

ENVIRONMENTS = ("develop", "master")
PLATFORMS = ("android", "ios")
PREFIX = "rollback:"
LIST_LIMIT = "50"
DEFAULT_EAS = "npx --yes eas-cli@27.11.0"
# update:list --json decorates each message: `"1.12.0+4d2f30b" (6 hours ago by someone)`.
DECORATED = re.compile(r'^"(.*)" \([^()]*\)$', re.DOTALL)


class RollbackError(Exception):
    pass


@dataclass(frozen=True)
class Update:
    group: str
    message: str
    runtime: str
    platforms: tuple
    embedded: bool  # a roll-back-to-embedded


@dataclass(frozen=True)
class Plan:
    platform: str
    action: str  # republish | embedded | stop
    runtime: str = ""
    group: str = ""
    message: str = ""  # the message the rollback publishes with
    bad: str = ""  # the message of the update being undone
    reason: str = ""  # why it stops


def message_of(raw: str) -> str:
    m = DECORATED.match(raw or "")
    return m.group(1) if m else (raw or "")


def parse_updates(data) -> list:
    """`eas update:list --json` (newest first) -> Updates."""
    rows = data.get("currentPage", []) if isinstance(data, dict) else data
    out = []
    for row in rows or []:
        out.append(
            Update(
                group=str(row.get("group", "")),
                message=message_of(str(row.get("message", ""))),
                runtime=str(row.get("runtimeVersion", "")),
                platforms=tuple(
                    p.strip()
                    for p in str(row.get("platforms", "")).split(",")
                    if p.strip()
                ),
                embedded=bool(row.get("isRollBackToEmbedded")),
            )
        )
    return out


def _embedded(platform: str, runtime: str, bad: str) -> Plan:
    return Plan(
        platform,
        "embedded",
        runtime=runtime,
        message=f"{PREFIX} embedded {runtime}",
        bad=bad,
    )


def _republish(platform: str, target: Update, bad: str) -> Plan:
    if target.embedded:
        return _embedded(platform, target.runtime, bad)
    return Plan(
        platform,
        "republish",
        runtime=target.runtime,
        group=target.group,
        message=f"{PREFIX} {target.message} (group {target.group})",
        bad=bad,
    )


def pick(updates: list, platform: str, group: str = "") -> Plan:
    rows = [u for u in updates if platform in u.platforms]
    if not rows:
        return Plan(
            platform, "stop", reason=f"no {platform} update on the channel's branch"
        )
    newest = rows[0]
    if group:
        for u in rows:
            if u.group == group:
                if u is newest:
                    return Plan(
                        platform,
                        "stop",
                        reason=f"group {group} already is the newest {platform} update",
                    )
                return _republish(platform, u, newest.message)
        return Plan(
            platform,
            "stop",
            reason=f"group {group} has no {platform} update in the last {LIST_LIMIT}",
        )
    if newest.embedded or newest.message.startswith(PREFIX):
        return Plan(
            platform,
            "stop",
            reason=f"the newest {platform} update already is a rollback ({newest.message or 'roll back to embedded'}); "
            "pass group to go further back",
        )
    for u in rows[1:]:
        if u.runtime == newest.runtime:
            return _republish(platform, u, newest.message)
    return _embedded(platform, newest.runtime, newest.message)


def command(plan: Plan, branch: str) -> list:
    if plan.action == "republish":
        return [
            "update:republish",
            "--group",
            plan.group,
            "--platform",
            plan.platform,
            "--message",
            plan.message,
            "--non-interactive",
        ]
    if plan.action == "embedded":
        return [
            "update:roll-back-to-embedded",
            "--branch",
            branch,
            "--runtime-version",
            plan.runtime,
            "--platform",
            plan.platform,
            "--message",
            plan.message,
            "--non-interactive",
        ]
    raise RollbackError(f"no command for {plan.action}")


def describe(plan: Plan) -> str:
    if plan.action == "stop":
        return f"{plan.platform}: stop: {plan.reason}"
    if plan.action == "republish":
        return f"{plan.platform}: undo {plan.bad!r} (runtime {plan.runtime}) by republishing group {plan.group} ({plan.message[len(PREFIX) + 1 :]})"
    return f"{plan.platform}: undo {plan.bad!r} by rolling runtime {plan.runtime} back to the embedded bundle"


def stripped_project(app_json: Path, into: Path) -> None:
    """Write package.json and app.json holding only what EAS needs to find the project (D4)."""
    try:
        expo = json.loads(app_json.read_text())["expo"]
    except (OSError, ValueError, KeyError) as e:
        raise RollbackError(f"cannot read expo config from {app_json}: {e}") from e
    project_id = expo.get("extra", {}).get("eas", {}).get("projectId")
    missing = [k for k in ("slug", "owner") if not expo.get(k)] + (
        [] if project_id else ["extra.eas.projectId"]
    )
    if missing:
        raise RollbackError(f"{app_json} has no {', '.join(missing)}")
    config = {
        "expo": {
            "name": expo.get("name") or expo["slug"],
            "slug": expo["slug"],
            "owner": expo["owner"],
            "extra": {"eas": {"projectId": project_id}},
        }
    }
    (into / "app.json").write_text(json.dumps(config, indent=2) + "\n")
    (into / "package.json").write_text(
        json.dumps({"name": expo["slug"], "private": True}) + "\n"
    )


Runner = Callable[[list, Path], subprocess.CompletedProcess]


def real_runner(argv: list, cwd: Path) -> subprocess.CompletedProcess:
    print(f"$ {shlex.join(argv)}", flush=True)
    return subprocess.run(argv, cwd=cwd, stdout=subprocess.PIPE, text=True, check=False)


def eas_json(run: Runner, eas: list, args: list, cwd: Path):
    proc = run(eas + args, cwd)
    if proc.returncode != 0:
        raise RollbackError(f"eas {args[0]} failed (exit {proc.returncode})")
    try:
        return json.loads(proc.stdout)
    except ValueError as e:
        raise RollbackError(f"eas {args[0]} printed no JSON: {e}") from e


def channel_branch(data, channel: str) -> str:
    page = data.get("currentPage", data) if isinstance(data, dict) else {}
    branches = [b.get("name") for b in page.get("updateBranches", []) if b.get("name")]
    if not branches:
        raise RollbackError(f"channel {channel} points at no branch")
    if len(branches) > 1:
        raise RollbackError(
            f"channel {channel} is mid-rollout across {', '.join(branches)}; end the rollout first"
        )
    return branches[0]


def summary(lines: list, environment: str, dry_run: bool) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    head = f"### OTA rollback ({environment}{', dry run' if dry_run else ''})"
    with open(path, "a") as fh:
        fh.write("\n".join([head, "", *[f"- {line}" for line in lines], ""]) + "\n")


def rollback(
    environment: str,
    platforms: list,
    app_json: Path,
    group: str = "",
    dry_run: bool = False,
    eas: str = DEFAULT_EAS,
    run: Runner = real_runner,
) -> int:
    if environment not in ENVIRONMENTS:
        raise RollbackError(f"environment must be one of {', '.join(ENVIRONMENTS)}")
    bad = [p for p in platforms if p not in PLATFORMS]
    if bad or not platforms:
        raise RollbackError(
            f"platforms must be android and/or ios, got {','.join(platforms) or 'none'}"
        )
    prefix = shlex.split(eas)
    with tempfile.TemporaryDirectory(prefix="ota-rollback-") as tmp:
        cwd = Path(tmp)
        stripped_project(app_json, cwd)
        view = eas_json(
            run,
            prefix,
            ["channel:view", environment, "--json", "--non-interactive"],
            cwd,
        )
        branch = channel_branch(view, environment)
        listing = eas_json(
            run,
            prefix,
            [
                "update:list",
                "--branch",
                branch,
                "--json",
                "--non-interactive",
                "--limit",
                LIST_LIMIT,
            ],
            cwd,
        )
        updates = parse_updates(listing)
        plans = [pick(updates, p, group) for p in platforms]
        lines = [describe(p) for p in plans]
        for line in lines:
            print(line, flush=True)
        stops = [p for p in plans if p.action == "stop"]
        if stops:
            summary(lines + ["nothing published"], environment, dry_run)
            for p in stops:
                print(f"::error::{p.platform}: {p.reason}", flush=True)
            return 1
        if dry_run:
            summary(lines + ["dry run: nothing published"], environment, dry_run)
            for p in plans:
                print(
                    f"[dry run] {shlex.join(prefix + command(p, branch))}", flush=True
                )
            return 0
        done = []
        for p in plans:
            proc = run(prefix + command(p, branch), cwd)
            if proc.returncode != 0:
                summary(
                    done + [f"{p.platform}: FAILED (exit {proc.returncode})"],
                    environment,
                    dry_run,
                )
                print(
                    f"::error::{p.platform}: rollback failed (exit {proc.returncode})",
                    flush=True,
                )
                return 1
            done.append(f"{describe(p)}: done")
        summary(done, environment, dry_run)
        return 0


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="ota_rollback.py")
    ap.add_argument("--environment", required=True, choices=ENVIRONMENTS)
    ap.add_argument("--platforms", default="android,ios")
    ap.add_argument("--app-json", default="app.json")
    ap.add_argument("--group", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--eas", default=DEFAULT_EAS)
    a = ap.parse_args(argv)
    platforms = [p.strip() for p in a.platforms.split(",") if p.strip()]
    try:
        return rollback(
            a.environment,
            platforms,
            Path(a.app_json),
            a.group.strip(),
            a.dry_run,
            a.eas,
        )
    except RollbackError as e:
        print(f"::error::{e}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
