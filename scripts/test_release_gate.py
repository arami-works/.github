"""Tests for the release-gate action. Run: python3 -m unittest scripts/test_release_gate.py

Each test builds a temp git repo with a `main` branch; the GitHub API is a fake
function passed to gate.check, so nothing touches the network.
"""

import contextlib
import importlib.util
import io
import os
import re
import subprocess
import tempfile
import urllib.parse
import unittest
from pathlib import Path

GATE = (
    Path(__file__).resolve().parent.parent
    / ".github"
    / "actions"
    / "release-gate"
    / "gate.py"
)
spec = importlib.util.spec_from_file_location("gate", GATE)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

PKG = '{\n  "name": "x",\n  "version": "%s",\n  "retries": 1,\n  "dependencies": {"a": "%s"}\n}\n'
LOCK = (
    '{\n  "name": "x",\n  "version": "%s",\n  "packages": {\n    "": {\n      "version": "%s"\n    },\n'
    '    "node_modules/a": {\n      "version": "%s"\n    }\n  }\n}\n'
)
APP = '{\n  "expo": {\n    "version": "%s",\n    "supportsTablet": true\n  }\n}\n'


class ReleaseGateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = self._tmp.name
        self.paths = []
        self.check_runs = [
            {
                "id": 1,
                "name": "ci / gate",
                "conclusion": "success",
                "app": {"id": 15368},
            }
        ]
        self.runs = []
        self.jobs = {}
        self.api_error = False
        self.loose_runs = False
        self.status_reads = []
        self.default_branch = "main"
        self.workflow_files = ["release-candidate.yml"]
        self.git("init", "-q", "-b", "main")
        self.write_versions("1.2.2", "1.0.0", "1.0.0")
        self.write("src.js", "one\n")
        self.write("critical.js", "critical\n")
        self.write("CHANGELOG.md", "# log\n")
        self.commit("base")
        self.dev_sha = self.sha()
        self.deploy(self.dev_sha)

    def write_versions(self, version, dep, lockdep):
        self.write("package.json", PKG % (version, dep))
        self.write("package-lock.json", LOCK % (version, version, lockdep))
        self.write("app.json", APP % version)

    def bump(self, version="1.2.3"):
        self.write_versions(version, "1.0.0", "1.0.0")
        self.commit("bump")

    def deploy(
        self,
        sha,
        state="success",
        created_at="2026-01-01T00:00:00Z",
        job="develop-status",
        **run,
    ):
        """A release-button run on sha whose cd job `job` ended `state` (latest attempt)."""
        rid = 1000 + len(self.runs)
        self.runs.append(
            {
                "id": rid,
                "event": "workflow_dispatch",
                "head_branch": self.default_branch,
                "path": ".github/workflows/release-candidate.yml",
                "head_sha": sha,
                "conclusion": "success",
                "created_at": created_at,
                **run,
            }
        )
        self.jobs[rid] = [{"name": f"cd / {job}", "conclusion": state}]
        return rid

    def git(self, *args):
        return subprocess.run(
            [
                "git",
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@t",
                "-C",
                self.repo,
                *args,
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def write(self, name, text):
        p = Path(self.repo, name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def sha(self):
        return self.git("rev-parse", "HEAD")

    def api(self, path):
        self.paths.append(path)
        if self.api_error and "/actions/" in path:
            raise RuntimeError("HTTP 500")
        if "check-runs" in path:
            return {"check_runs": self.check_runs}
        if "/statuses" in path:
            self.status_reads.append(path)
            return []
        if path == "repos/o/r/actions/workflows?per_page=100":
            return {
                "workflows": [
                    {"path": ".github/workflows/" + f} for f in self.workflow_files
                ]
            }
        m = re.fullmatch(
            r"repos/o/r/actions/workflows/(?:develop|release-candidate)\.yml/runs\?(.*)",
            path,
        )
        if m:
            q = urllib.parse.parse_qs(m.group(1))
            assert q["event"] == ["workflow_dispatch"] and q["branch"] == [
                self.default_branch
            ], q
            if "head_sha" not in q:
                return {"workflow_runs": list(self.runs)}
            sha = q["head_sha"][0]
            return {
                "workflow_runs": [
                    r for r in self.runs if r["head_sha"] == sha or self.loose_runs
                ]
            }
        m = re.fullmatch(r"repos/o/r/compare/([0-9a-f]+)\.\.\.([0-9a-f]+)", path)
        if m:
            if self.api_error:
                raise RuntimeError("HTTP 500")
            base, head = m.groups()
            if base == head:
                return {"status": "identical"}
            anc = lambda a, b: subprocess.run(
                ["git", "-C", self.repo, "merge-base", "--is-ancestor", a, b], check=False
            ).returncode == 0
            if anc(base, head):
                return {"status": "ahead"}
            if anc(head, base):
                return {"status": "behind"}
            return {"status": "diverged"}
        m = re.fullmatch(r"repos/o/r/actions/runs/([0-9]+)/jobs\?(.*)", path)
        if m:
            assert "filter=latest" in m.group(2), path
            return {"jobs": self.jobs[int(m.group(1))]}
        if path == "repos/o/r":
            return {"default_branch": self.default_branch}
        raise AssertionError(path)

    def run_gate(self, require_e2e=False, sha=None):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = gate.check(
                sha or self.sha(),
                "1.2.3",
                require_e2e,
                self.api,
                cwd=self.repo,
                repo="o/r",
            )
        return code, err.getvalue()

    def run_develop(self, sha, run_id="999"):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            code = gate.check_develop(sha, self.api, repo="o/r", run_id=run_id)
        return code, out.getvalue() + err.getvalue()

    def newer_commit(self):
        self.write("src.js", "newer\n")
        self.commit("newer")
        return self.sha()

    # INF-2581: a queued develop run must not deploy older code than the last develop deploy.
    def test_develop_older_than_last_deploy_is_skipped(self):
        newer = self.newer_commit()
        self.deploy(newer, created_at="2026-01-02T00:00:00Z")
        code, out = self.run_develop(self.dev_sha)
        self.assertEqual(code, 2, out)
        self.assertIn(f"develop already has newer code: {newer[:7]} is ahead of {self.dev_sha[:7]}", out)

    def test_develop_same_commit_redeploys(self):
        self.assertEqual(self.run_develop(self.dev_sha)[0], 0)

    def test_develop_newer_commit_deploys(self):
        newer = self.newer_commit()
        code, out = self.run_develop(newer)
        self.assertEqual(code, 0, out)
        self.assertIn(f"the last develop deploy {self.dev_sha[:7]} is not ahead", out)

    def test_develop_failed_newer_deploy_does_not_count(self):
        newer = self.newer_commit()
        self.deploy(newer, state="failure", created_at="2026-01-02T00:00:00Z")
        code, out = self.run_develop(self.dev_sha)
        self.assertEqual(code, 0, out)

    def test_develop_own_run_is_ignored(self):
        newer = self.newer_commit()
        rid = self.deploy(newer, created_at="2026-01-02T00:00:00Z")
        code, out = self.run_develop(self.dev_sha, run_id=str(rid))
        self.assertEqual(code, 0, out)

    def test_develop_diverged_commit_deploys(self):
        main_tip = self.newer_commit()
        self.deploy(main_tip, created_at="2026-01-02T00:00:00Z")
        self.git("checkout", "-q", "-b", "side", self.dev_sha)
        self.write("other.js", "side\n")
        self.commit("side")
        code, out = self.run_develop(self.sha())
        self.assertEqual(code, 0, out)

    def test_develop_api_error_warns_and_deploys(self):
        self.api_error = True
        code, out = self.run_develop(self.dev_sha)
        self.assertEqual(code, 0, out)
        self.assertIn("Develop order not checked", out)

    def e2e(self, state="success", created_at="2026-01-02T00:00:00Z", sha=None):
        self.deploy(sha or self.dev_sha, state, created_at, job="e2e-status")

    def test_version_only_diff_passes(self):
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_dependency_change_fails(self):
        self.write("package.json", PKG % ("1.2.3", "2.0.0"))
        self.commit("dep")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_lockfile_dependency_version_bump_fails(self):
        self.write_versions("1.2.3", "1.0.0", "9.9.9")
        self.commit("lock dep")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_version_other_than_release_fails(self):
        self.bump("1.2.4")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_bool_to_int_change_fails(self):
        self.bump()
        self.write("app.json", (APP % "1.2.3").replace("true", "1"))
        self.commit("tablet")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_int_to_float_change_fails(self):
        self.bump()
        self.write(
            "package.json",
            (PKG % ("1.2.3", "1.0.0")).replace('"retries": 1', '"retries": 1.0'),
        )
        self.commit("retries")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_source_change_fails(self):
        self.write("src.js", "two\n")
        self.commit("code")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_rename_into_changeset_fails(self):
        os.makedirs(os.path.join(self.repo, ".changeset"))
        self.git("mv", "critical.js", ".changeset/x.md")
        self.commit("hide")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_changelog_and_changeset_ignored(self):
        self.write("CHANGELOG.md", "# log\nmore\n")
        self.write(".changeset/a.md", "---\n---\n")
        self.commit("docs")
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_openwiki_merge_after_deploy_ignored(self):
        self.write("openwiki/index.md", "# wiki\n")
        self.write("openwiki/.last-update.json", "{}\n")
        self.commit("docs: update OpenWiki")
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_path_starting_with_openwiki_outside_the_folder_counts(self):
        self.write("openwiki.js", "code\n")
        self.commit("code")
        code, err = self.run_gate()
        self.assertEqual(code, 2)

    def test_not_on_main_fails(self):
        self.git("checkout", "-q", "-b", "side")
        self.write("src.js", "side\n")
        self.commit("side")
        code, err = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn("not on main: press the release button first", err)

    def test_tag_needs_no_ci_check_of_its_own(self):
        # CI runs in the release button before it deploys (INF-1983), so a tag whose
        # code equals a develop deploy was tested; the tag commit itself has no CI run.
        self.check_runs.clear()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)
        self.assertFalse([p for p in self.paths if "check-runs" in p])

    def test_no_develop_deploy_fails(self):
        self.runs.clear()
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"no develop deploy before {self.sha()[:7]}: press the release button first",
            err,
        )

    def test_develop_deploy_beyond_100_commits_fails(self):
        for i in range(100):
            self.write("src.js", f"n{i}\n")
            self.commit(f"c{i}")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("no develop deploy before", err)

    def test_newest_develop_deploy_is_used(self):
        self.write("src.js", "two\n")
        self.commit("code")
        second = self.sha()
        self.deploy(second)
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)
        self.write("src.js", "three\n")
        self.commit("more code")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {second[:7]}: press the release button first",
            err,
        )

    def test_code_after_develop_deploy_fails(self):
        self.write("src.js", "two\n")
        self.commit("code")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(
            f"code differs from the last develop deploy {self.dev_sha[:7]}: press the release button first",
            err,
        )

    def test_version_only_after_develop_deploy_passes(self):
        self.bump()
        self.write("CHANGELOG.md", "# log\n1.2.3\n")
        self.write(".changeset/a.md", "---\n---\n")
        self.commit("version")
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_missing_e2e_on_tested_commit_fails(self):
        self.bump()
        code, err = self.run_gate(require_e2e=True)
        self.assertEqual(code, 2)
        self.assertIn(
            f"{self.dev_sha[:7]} has no green develop e2e: press the release button first",
            err,
        )

    def test_second_parent_develop_status_ignored(self):
        self.runs.clear()
        self.git("checkout", "-q", "-b", "side")
        self.write("side.js", "side\n")
        self.commit("side")
        self.deploy(self.sha())
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "side")
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn(f"no develop deploy before {self.sha()[:7]}", err)

    def test_e2e_only_on_other_commit_fails(self):
        self.write("src.js", "two\n")
        self.commit("code")
        second = self.sha()
        self.deploy(second)
        self.e2e(sha=self.dev_sha)
        code, err = self.run_gate(require_e2e=True)
        self.assertEqual(code, 2)
        self.assertIn(f"{second[:7]} has no green develop e2e", err)

    def assert_no_develop_deploy(self):
        code, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("no develop deploy before", err)

    def test_e2e_job_on_tested_commit_passes(self):
        self.bump()
        self.e2e()
        code, err = self.run_gate(require_e2e=True)
        self.assertEqual(code, 0, err)

    def test_e2e_job_failed_fails(self):
        self.bump()
        self.e2e("failure")
        code, err = self.run_gate(require_e2e=True)
        self.assertEqual(code, 2)
        self.assertIn(
            f"{self.dev_sha[:7]} has no green develop e2e: press the release button first",
            err,
        )

    def test_e2e_job_not_required_without_flag(self):
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_non_dispatch_runs_ignored(self):
        for event in ("pull_request", "push", "schedule"):
            self.runs.clear()
            self.deploy(self.dev_sha, event=event)
            self.assert_no_develop_deploy()

    def test_other_workflow_path_ignored(self):
        self.runs.clear()
        self.deploy(self.dev_sha, path=".github/workflows/other.yml")
        self.assert_no_develop_deploy()

    def test_path_with_ref_suffix_counts(self):
        self.runs.clear()
        self.deploy(
            self.dev_sha, path=".github/workflows/release-candidate.yml@refs/heads/main"
        )
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_path_lookalikes_ignored(self):
        for path in (
            ".github/workflows/release-candidate.yml.bak",
            ".github/workflows/release-candidate.yml2",
            ".github/workflows/release-candidate.yml@"[:-1] + "x",
        ):
            self.runs.clear()
            self.deploy(self.dev_sha, path=path)
            self.assert_no_develop_deploy()

    def test_skipped_develop_status_job_does_not_count(self):
        self.runs.clear()
        self.deploy(self.dev_sha, "skipped")
        self.assert_no_develop_deploy()

    def test_run_on_other_branch_ignored(self):
        self.runs.clear()
        self.deploy(self.dev_sha, head_branch="feature")
        self.assert_no_develop_deploy()

    def test_run_head_sha_mismatch_ignored(self):
        self.runs.clear()
        self.deploy(self.dev_sha, head_sha="f" * 40)
        self.loose_runs = True
        self.assert_no_develop_deploy()

    def test_develop_job_failed_or_missing_not_tested(self):
        for state in ("failure", "skipped", None):
            self.runs.clear()
            self.deploy(self.dev_sha, state)
            self.assert_no_develop_deploy()
        self.runs.clear()
        self.deploy(self.dev_sha, job="plan")
        self.assert_no_develop_deploy()

    def test_failed_run_with_green_develop_job_counts(self):
        self.runs.clear()
        self.deploy(self.dev_sha, conclusion="failure")
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_rerun_uses_latest_attempt(self):
        self.runs.clear()
        rid = self.deploy(self.dev_sha, "failure")
        self.assert_no_develop_deploy()
        self.jobs[rid] = [{"name": "cd / develop-status", "conclusion": "success"}]
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)
        self.assertTrue(any("filter=latest" in p for p in self.paths), self.paths)

    def test_default_branch_other_than_main_honoured(self):
        self.default_branch = "trunk"
        self.runs[0]["head_branch"] = "main"
        self.assert_no_develop_deploy()
        self.runs[0]["head_branch"] = "trunk"
        self.bump()
        code, err = self.run_gate()
        self.assertEqual(code, 0, err)

    def test_api_error_fails_closed(self):
        self.api_error = True
        code, err = self.run_gate()
        self.assertEqual(code, 1)
        self.assertIn(
            f"could not verify develop deploys on {self.sha()[:7]}: press the release button first",
            err,
        )

    def test_forged_status_has_no_effect(self):
        self.runs.clear()
        self.assert_no_develop_deploy()
        self.assertEqual(self.status_reads, [])



    # INF-2151 D10: develop.yml runs prove a deploy by their target jobs, not status jobs.
    def press(self, jobs, sha=None, path=".github/workflows/develop.yml"):
        """Replace the setUp deploy with one new-style develop button run."""
        self.runs.clear()
        if "develop.yml" not in self.workflow_files:
            self.workflow_files = ["develop.yml", "release-candidate.yml"]
        rid = self.deploy(sha or self.dev_sha, path=path)
        self.jobs[rid] = [
            {
                "name": f"cd / {n.split('+')[0]}",
                "conclusion": c,
                # "app+deployed": the app job with its Deployed step green (the box was ticked);
                # a web job carries its Deploy step unless it is "web+test-only" (INF-2444).
                "steps": [{"name": "Deployed", "conclusion": "success"}] if n.endswith("+deployed")
                else [{"name": "Deploy", "conclusion": "success"}] if n.split("+")[0] == "web" and not n.endswith("+test-only")
                else [],
            }
            for n, c in jobs
        ]
        return rid

    def test_targets_prove_deploy(self):
        self.press([("plan", "success"), ("backend", "skipped"), ("app+deployed", "success"), ("web", "success")])
        self.assertEqual(self.run_gate()[0], 0)

    def test_old_file_name_with_new_jobs_counts(self):
        self.press([("plan", "success"), ("web", "success")], path=".github/workflows/release-candidate.yml")
        self.assertEqual(self.run_gate()[0], 0)

    def test_dry_run_does_not_count(self):
        self.press([("plan (dry run)", "success"), ("app", "success"), ("web", "success")])
        self.assert_no_develop_deploy()

    def test_e2e_build_alone_does_not_count(self):
        self.press([("plan", "success"), ("app", "success"), ("e2e / android", "success")])
        self.assert_no_develop_deploy()

    def test_ticked_app_alone_counts(self):
        self.press([("plan", "success"), ("backend", "skipped"), ("app+deployed", "success"), ("web", "skipped")])
        self.assertEqual(self.run_gate()[0], 0)

    # INF-2444: the app job is split per platform (`app / ios`, `app / android`).
    def test_split_app_job_counts(self):
        self.press([("plan", "success"), ("app / ios+deployed", "success"), ("app / android", "skipped")])
        self.assertEqual(self.run_gate()[0], 0)

    def test_split_test_only_build_does_not_count(self):
        self.press([("plan", "success"), ("app / ios", "success"), ("e2e / ios", "success")])
        self.assert_no_develop_deploy()

    def test_failed_split_app_job_does_not_count(self):
        self.press([("plan", "success"), ("app / ios+deployed", "success"), ("app / android", "failure")])
        self.assert_no_develop_deploy()

    def test_test_only_web_does_not_count(self):
        self.press([("plan", "success"), ("web+test-only", "success"), ("e2e / web", "success")])
        self.assert_no_develop_deploy()

    def test_failed_target_does_not_count(self):
        self.press([("plan", "success"), ("backend", "success"), ("web", "failure")])
        self.assert_no_develop_deploy()

    def test_failed_plan_does_not_count(self):
        self.press([("plan", "failure"), ("web", "skipped")])
        self.assert_no_develop_deploy()

    def test_storybook_alone_does_not_count(self):
        self.press([("plan", "success"), ("storybook", "success")])
        self.assert_no_develop_deploy()

    def test_e2e_jobs_prove_tested(self):
        self.press([("plan", "success"), ("app+deployed", "success"), ("e2e / android", "success"),
                    ("e2e / ios", "success"), ("e2e / web", "skipped")])
        self.assertEqual(self.run_gate(require_e2e=True)[0], 0)

    def test_failed_e2e_platform_fails(self):
        self.press([("plan", "success"), ("app+deployed", "success"), ("e2e / android", "success"),
                    ("e2e / ios", "failure")])
        code, err = self.run_gate(require_e2e=True)
        self.assertEqual(code, 2)
        self.assertIn("has no green develop e2e", err)

    def test_failed_build_leg_fails_e2e_proof(self):
        self.press([("plan", "success"), ("app / ios+deployed", "success"), ("app / android", "failure"),
                    ("e2e / ios", "success")])
        self.assertEqual(self.run_gate(require_e2e=True)[0], 2)

    # INF-2455: build / <p> and build / web run before e2e; a failed build fails both proofs.
    def test_gated_run_counts(self):
        self.press([("plan", "success"), ("build / ios", "success"), ("e2e / ios", "success"),
                    ("app / ios+deployed", "success"), ("build / web", "success"),
                    ("e2e / web", "success"), ("web", "success")])
        self.assertEqual(self.run_gate(require_e2e=True)[0], 0)

    def test_failed_build_job_fails_deploy_and_e2e_proof(self):
        self.press([("plan", "success"), ("build / ios", "success"), ("e2e / ios", "success"),
                    ("app / ios+deployed", "success"), ("build / android", "failure")])
        self.assertEqual(self.run_gate(require_e2e=True)[0], 2)
        self.assert_no_develop_deploy()

    def test_staged_web_alone_does_not_count(self):
        self.press([("plan", "success"), ("build / web", "success")])
        self.assert_no_develop_deploy()

    def test_only_existing_workflow_files_are_queried(self):
        self.workflow_files = ["develop.yml"]
        self.press([("plan", "success"), ("web", "success")])
        self.assertEqual(self.run_gate()[0], 0)
        self.assertFalse(any("release-candidate.yml/runs" in p for p in self.paths))


if __name__ == "__main__":
    unittest.main()
