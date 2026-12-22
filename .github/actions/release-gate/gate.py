#!/usr/bin/env python3
"""Master release gate (INF-1983 D45, D46).

  gate.py --sha SHA --version X.Y.Z [--require-e2e]   (--tag is accepted and ignored)

Needs GH_TOKEN (gh, `actions: read`) and a full-history checkout. Fails in this order: not
on main; no develop deploy in the SHA's first-parent
history, 100 commits back at most (a deploy is a workflow_dispatch run of the develop
button, develop.yml or release-candidate.yml, on the default branch at that commit whose
jobs prove it: see `deployed`; commit statuses are never read); code differs from the newest such
commit (the tested commit) beyond version fields, CHANGELOG.md, .changeset/ and openwiki/
(wiki merges land after every push and ship nowhere);
(--require-e2e) the tested commit has no run whose e2e jobs prove it (see `tested`).
Every failure message ends in `press the release button first`. Exit 2 means develop has
not deployed this code yet (no deploy, code differs, no green e2e); exit 1 is a real error
(not on main, deploys unverifiable). cd.yml turns exit 2 into a skipped, green release.

  gate.py --develop --sha SHA   (INF-2581, run by a develop deploy's plan)

Exit 2 when the newest develop deploy (any commit, this run excluded) is of a commit that is
ahead of SHA: a queued run must not put older code over newer code. Any API error, a missing
`actions: read` included, only warns and exits 0: develop is a test channel, and this check is
a safety net, not a release gate.

The SHA's own CI is not read: the release button runs CI and refuses to deploy a commit
whose `ci / gate` is not green, so the tested commit passed CI, and the SHA may differ
from it only in the files listed above.
"""

import argparse
import copy
import json
import os
import subprocess
import sys
import urllib.parse

DEVELOP_JOB = "develop-status"
E2E_JOB = "e2e-status"
# The develop button's file: develop.yml (INF-2151), or release-candidate.yml before it.
RELEASE_WORKFLOW_FILES = ["develop.yml", "release-candidate.yml"]
RELEASE_WORKFLOWS = {".github/workflows/" + f for f in RELEASE_WORKFLOW_FILES}
TARGETS = ("backend", "app", "web")
BAD = ("failure", "cancelled", "timed_out")
SEARCH_DEPTH = 100
HINT = "press the release button first"
MISSING = object()
VERSION_FILES = {
    "package.json": [("version",)],
    "package-lock.json": [("version",), ("packages", "", "version")],
    "app.json": [("expo", "version")],
}


def gh_api(path):
    out = subprocess.run(
        ["gh", "api", path], capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out)


def git(cwd, *args, check=True):
    return subprocess.run(
        ["git", "-C", cwd, *args], capture_output=True, text=True, check=check
    )


def on_main(cwd, sha):
    base = (
        "origin/main"
        if git(
            cwd, "rev-parse", "--verify", "-q", "origin/main", check=False
        ).returncode
        == 0
        else "main"
    )
    return (
        git(cwd, "merge-base", "--is-ancestor", sha, base, check=False).returncode == 0
    )


class UnverifiedDeploys(Exception):
    pass


def run_path(run):
    """The run's workflow file; GitHub may append `@refs/...`."""
    return (run.get("path") or "").split("@", 1)[0]


class Deploys:
    """Develop deploys proven by the jobs of develop-button runs, never by commit statuses.

    A commit status can be posted by any job token, so it proves nothing. A run of the
    repo's develop.yml or release-candidate.yml, dispatched on the default branch at the
    commit, whose cd.yml jobs prove it (`deployed`, `tested`), does. The run's own
    conclusion is not checked: a failing Storybook leaves the deploy standing.
    """

    def __init__(self, api, repo):
        self.api = api
        self.repo = repo
        self.branch = None
        self._jobs = {}

    def _get(self, path):
        try:
            return self.api(path)
        except Exception as e:
            raise UnverifiedDeploys() from e

    def default_branch(self):
        if self.branch is None:
            self.branch = self._get(f"repos/{self.repo}").get("default_branch")
        return self.branch

    def jobs(self, run_id):
        if run_id not in self._jobs:
            out = self._get(
                f"repos/{self.repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100"
            )
            self._jobs[run_id] = out.get("jobs", [])
        return self._jobs[run_id]

    def workflow_files(self):
        """The develop button files this repo has (a missing file is not an API error)."""
        if not hasattr(self, "_files"):
            out = self._get(f"repos/{self.repo}/actions/workflows?per_page=100")
            paths = {w.get("path") for w in out.get("workflows", [])}
            self._files = [
                f for f in RELEASE_WORKFLOW_FILES if ".github/workflows/" + f in paths
            ]
        return self._files

    def runs(self, sha):
        branch = self.default_branch()
        q = urllib.parse.urlencode(
            {
                "head_sha": sha,
                "event": "workflow_dispatch",
                "branch": branch,
                "per_page": 100,
            }
        )
        runs = []
        for f in self.workflow_files():
            out = self._get(f"repos/{self.repo}/actions/workflows/{f}/runs?{q}")
            runs += [
                r
                for r in out.get("workflow_runs", [])
                if r.get("event") == "workflow_dispatch"
                and run_path(r) in RELEASE_WORKFLOWS
                and r.get("head_sha") == sha
                and r.get("head_branch") == branch
            ]
        return sorted(runs, key=lambda r: r.get("created_at", ""), reverse=True)

    def recent_runs(self, limit=20):
        """The newest develop-button runs on the default branch, any commit, newest first."""
        branch = self.default_branch()
        q = urllib.parse.urlencode(
            {"event": "workflow_dispatch", "branch": branch, "per_page": limit}
        )
        runs = []
        for f in self.workflow_files():
            out = self._get(f"repos/{self.repo}/actions/workflows/{f}/runs?{q}")
            runs += [
                r
                for r in out.get("workflow_runs", [])
                if r.get("event") == "workflow_dispatch"
                and run_path(r) in RELEASE_WORKFLOWS
                and r.get("head_branch") == branch
            ]
        return sorted(runs, key=lambda r: r.get("created_at", ""), reverse=True)[:limit]

    def deployed(self, sha):
        return any(deployed(self.jobs(r.get("id"))) for r in self.runs(sha))

    def tested(self, sha):
        return any(tested(self.jobs(r.get("id"))) for r in self.runs(sha))


def named(jobs, suffix):
    """Jobs whose name is `<caller job> / <suffix>` exactly (so `plan (dry run)` is not `plan`)."""
    return [j for j in jobs if (j.get("name") or "").split(" / ", 1)[-1] == suffix]


def legacy(jobs):
    """Runs from before INF-2151 carry the status jobs; their proof is those jobs."""
    return bool(named(jobs, DEVELOP_JOB) or named(jobs, E2E_JOB))


def real_plan(jobs):
    """cd.yml names the plan job `plan (dry run)` in a dry run, so only a real run has `plan`."""
    return any(j.get("conclusion") == "success" for j in named(jobs, "plan"))


def deployed(jobs):
    """A develop deploy: a real plan, at least one of backend/app/web succeeded, none failed.

    A test-only app job (the e2e box, INF-2444) builds without publishing; it counts only when its
    `Deployed` step succeeded. Storybook never counts (R14)."""
    if legacy(jobs):
        return any(j.get("conclusion") == "success" for j in named(jobs, DEVELOP_JOB))
    if not real_plan(jobs):
        return False
    # INF-2455: `build / <p>` and `build / web` run before e2e and publish; a failed build
    # leaves its publish job skipped, so it is checked on its own.
    results = [j.get("conclusion") for t in TARGETS + ("build",) for j in target_jobs(jobs, t)]
    if any(r in BAD for r in results):
        return False
    return any(
        j.get("conclusion") == "success" and (t == "backend" or distributed(j, DEPLOY_STEP[t]))
        for t in TARGETS
        for j in target_jobs(jobs, t)
    )


def target_jobs(jobs, target):
    """A target's jobs: `<caller> / app`, or one per platform since INF-2444 (`<caller> / app / ios`)."""
    found = []
    for j in jobs:
        suffix = (j.get("name") or "").split(" / ", 1)[-1]
        if suffix == target or suffix.startswith(target + " / "):
            found.append(j)
    return found


# The step that proves a target published: the app job's `Deployed` step runs only when the app
# box was ticked, and web's `Deploy` step is skipped in a test-only run (the e2e box, INF-2444).
DEPLOY_STEP = {"app": "Deployed", "web": "Deploy"}


def distributed(job, step="Deployed"):
    """The job's publishing step succeeded."""
    return any(
        s.get("name") == step and s.get("conclusion") == "success"
        for s in job.get("steps") or []
    )


def tested(jobs):
    """Green develop e2e: a real plan, at least one `e2e / <platform>` job succeeded, none failed."""
    if legacy(jobs):
        return any(j.get("conclusion") == "success" for j in named(jobs, E2E_JOB))
    if not real_plan(jobs):
        return False
    results = [
        j.get("conclusion")
        for j in jobs
        if (j.get("name") or "").split(" / ")[-2:-1] == ["e2e"]
    ]
    # A failed build or deploy skips its platform's e2e rather than failing it (INF-2444), so a
    # run with one counts as untested.
    built = [j.get("conclusion") for t in ("build", "app", "web") for j in target_jobs(jobs, t)]
    return "success" in results and not any(r in BAD for r in results + built)


def tested_commit(deploys, cwd, sha):
    """Newest commit in sha's first-parent history (sha included) deployed to develop."""
    commits = git(
        cwd, "rev-list", "--first-parent", "-n", str(SEARCH_DEPTH), sha
    ).stdout.split()
    for c in commits:
        try:
            if deploys.deployed(c):
                return c
        except UnverifiedDeploys as e:
            raise UnverifiedDeploys(
                f"could not verify develop deploys on {c[:7]}"
            ) from e
    return None


def show_json(cwd, rev, path):
    return json.loads(git(cwd, "show", f"{rev}:{path}").stdout)


def strip_version(doc, paths):
    """Return (doc without the version fields, {path: value or MISSING})."""
    doc = copy.deepcopy(doc)
    values = {}
    for path in paths:
        node = doc
        for key in path[:-1]:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, dict) and path[-1] in node:
            values[path] = node.pop(path[-1])
        else:
            values[path] = MISSING
    return doc, values


def strict_eq(a, b):
    """Equality that requires the same JSON type (Python treats 1 == 1.0 == True)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_eq(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict_eq(x, y) for x, y in zip(a, b))
    return a == b


def version_only(cwd, tested, sha, path, version):
    try:
        old = show_json(cwd, tested, path)
        new = show_json(cwd, sha, path)
        old_doc, old_vals = strip_version(old, VERSION_FILES[path])
        new_doc, new_vals = strip_version(new, VERSION_FILES[path])
    except (ValueError, subprocess.CalledProcessError, AttributeError):
        return False
    if not strict_eq(old_doc, new_doc):
        return False
    for key, val in new_vals.items():
        if (val is MISSING) != (old_vals[key] is MISSING):
            return False
        if val is not MISSING and val != version:
            return False
    return True


def code_differs(cwd, tested, sha, version):
    out = git(
        cwd,
        "diff",
        "--no-renames",
        "--name-status",
        "-z",
        "--no-ext-diff",
        "--no-textconv",
        "--no-color",
        tested,
        sha,
    ).stdout
    parts = out.split("\0")
    for status, path in zip(parts[0::2], parts[1::2]):
        if path == "CHANGELOG.md" or path.startswith((".changeset/", "openwiki/")):
            continue
        if (
            path in VERSION_FILES
            and status == "M"
            and version_only(cwd, tested, sha, path, version)
        ):
            continue
        return True
    return False


NEEDS_DEVELOP = 2  # exit code: nothing wrong, develop just has to deploy this code first


def fail(msg):
    print(msg, file=sys.stderr)
    return 1


def needs_develop(msg):
    """Not an error: the release waits for a develop deploy of this code (INF-2263)."""
    print(msg, file=sys.stderr)
    return NEEDS_DEVELOP


def check(sha, version, require_e2e, api=gh_api, cwd=".", repo=None):
    repo = repo or os.environ.get("GITHUB_REPOSITORY", "")
    if not on_main(cwd, sha):
        return fail(f"{sha} is not on main: {HINT}")

    deploys = Deploys(api, repo)
    try:
        tested = tested_commit(deploys, cwd, sha)
    except UnverifiedDeploys as e:
        return fail(f"{e}: {HINT}")
    if not tested:
        return needs_develop(f"no develop deploy before {sha[:7]}: {HINT}")

    if code_differs(cwd, tested, sha, version):
        return needs_develop(f"code differs from the last develop deploy {tested[:7]}: {HINT}")

    if require_e2e:
        try:
            e2e_ok = deploys.tested(tested)
        except UnverifiedDeploys:
            return fail(f"could not verify develop deploys on {tested[:7]}: {HINT}")
        if not e2e_ok:
            return needs_develop(f"{tested[:7]} has no green develop e2e: {HINT}")

    print(f"gate ok: {sha} matches the develop deploy {tested[:7]}")
    return 0


def check_develop(sha, api=gh_api, repo=None, run_id=None):
    """INF-2581: exit 2 when develop already has a deploy of a newer commit than sha."""
    repo = repo or os.environ.get("GITHUB_REPOSITORY", "")
    run_id = str(run_id if run_id is not None else os.environ.get("GITHUB_RUN_ID", ""))
    deploys = Deploys(api, repo)
    try:
        last = None
        for r in deploys.recent_runs():
            if str(r.get("id")) == run_id:
                continue
            if deployed(deploys.jobs(r.get("id"))):
                last = r.get("head_sha")
                break
        if not last or last == sha:
            print(f"develop ok: no newer develop deploy than {sha[:7]}")
            return 0
        try:
            status = api(f"repos/{repo}/compare/{sha}...{last}").get("status")
        except Exception as e:
            raise UnverifiedDeploys() from e
    except UnverifiedDeploys:
        print(
            "::warning title=Develop order not checked::could not read this repo's develop "
            "deploys (does develop.yml grant `actions: read`?); deploying anyway"
        )
        return 0
    if status == "ahead":
        print(
            f"develop already has newer code: {last[:7]} is ahead of {sha[:7]}",
            file=sys.stderr,
        )
        return NEEDS_DEVELOP
    print(f"develop ok: the last develop deploy {last[:7]} is not ahead of {sha[:7]} ({status})")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sha", required=True)
    p.add_argument("--tag", default="", help="accepted and ignored")
    p.add_argument("--version", default="")
    p.add_argument("--require-e2e", action="store_true")
    p.add_argument("--develop", action="store_true", help="INF-2581: refuse older code on develop")
    a = p.parse_args()
    if a.develop:
        return check_develop(a.sha)
    if not a.version:
        p.error("--version is required without --develop")
    return check(a.sha, a.version, a.require_e2e)


if __name__ == "__main__":
    sys.exit(main())
