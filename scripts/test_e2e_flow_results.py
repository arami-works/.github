"""Tests for e2e-maestro.yml's "Flow results" step (INF-2558).

The step runs as written in each job against fixture JUnit reports laid out the way the
suite writes them: <artifact-path>/smoke/report.xml for the smoke stage, report.xml for
the rest, and attempt-1/ for a first attempt that was retried.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_e2e_maestro_phones import LINES, _job_start, _step

JOBS = ("android", "ios", "web")
STEPS = {job: _step(job, "Flow results") for job in JOBS}


def _report(*cases: tuple[str, str, str]) -> str:
    body = []
    for name, result, secs in cases:
        inner = {
            "failed": '<failure message="Element not found: id=&quot;tab-index&quot;"/>',
            "error": "<error/>",
            "skipped": "<skipped/>",
        }.get(result, "")
        body.append(
            f'<testcase id="{name}" name="{name}" time="{secs}">{inner}</testcase>'
        )
    return f'<?xml version="1.0"?><testsuites><testsuite name="x">{"".join(body)}</testsuite></testsuites>'


def _run(job: str, files: dict[str, str]) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as d:
        art = Path(d) / "e2e"
        for rel, text in files.items():
            (art / rel).parent.mkdir(parents=True, exist_ok=True)
            (art / rel).write_text(text)
        summary = Path(d) / "summary.md"
        env = {
            **os.environ,
            "E2E_ARTIFACTS": str(art),
            "GITHUB_STEP_SUMMARY": str(summary),
        }
        proc = subprocess.run(
            ["bash", "-euo", "pipefail", "-c", STEPS[job]],
            env=env,
            check=False,
            capture_output=True,
            text=True,
        )
        return (
            proc.returncode,
            proc.stdout + proc.stderr,
            summary.read_text() if summary.exists() else "",
        )


class TestFlowResults(unittest.TestCase):
    def test_identical_in_every_job_but_the_title(self):
        norm = {job: STEPS[job].replace(f"({job})", "(P)") for job in JOBS}
        self.assertEqual(norm["android"], norm["ios"])
        self.assertEqual(norm["android"], norm["web"])

    def test_runs_after_redaction_and_before_uploads(self):
        for job in JOBS:
            start = _job_start(job)
            names = [
                line.strip()[len("- name: ") :]
                for line in LINES[start:]
                if line.strip().startswith("- name: ")
            ]
            names = names[: names.index("Upload artifacts") + 1]
            self.assertLess(
                names.index("Redact test account"), names.index("Flow results"), job
            )
            self.assertLess(
                names.index("Flow results"), names.index("Upload reports"), job
            )

    def test_staged_run_with_a_retry(self):
        files = {
            "smoke/attempt-1/report.xml": _report(("launch", "error", "3")),
            "smoke/report.xml": _report(("launch", "passed", "12.4")),
            "report.xml": _report(
                ("sign-out", "failed", "40"),
                ("profile", "passed", "8"),
                ("legacy", "skipped", "0"),
            ),
        }
        code, out, summary = _run("ios", files)
        self.assertEqual(code, 0, out)
        self.assertIn("### e2e flows (ios)", summary)
        self.assertIn("2 passed, 1 failed, 1 skipped.", summary)
        self.assertIn("| smoke | launch | passed | 12s |", summary)
        self.assertIn(
            "| smoke (first attempt, retried) | launch | failed | 3s |", summary
        )
        self.assertIn("| suite | sign-out | failed | 40s |", summary)
        self.assertIn("| suite | legacy | skipped | 0s |", summary)

    def test_no_report(self):
        code, _, summary = _run("android", {"build-android.log": "boom"})
        self.assertEqual(code, 0)
        self.assertIn("No JUnit report", summary)

    def test_missing_artifact_dir(self):
        code, _, summary = _run("web", {})
        self.assertEqual(code, 0)
        self.assertIn("No JUnit report", summary)

    def test_unreadable_report_never_fails_the_step(self):
        code, _, summary = _run("android", {"report.xml": "<testsuites><testcase"})
        self.assertEqual(code, 0)
        self.assertIn("| suite | report.xml | unreadable |", summary)

    def test_pipe_in_a_flow_name_keeps_the_table(self):
        code, _, summary = _run(
            "web", {"report.xml": _report(("a | b", "passed", "1"))}
        )
        self.assertEqual(code, 0)
        self.assertIn("| suite | a / b | passed | 1s |", summary)

    def test_skips_app_bundles(self):
        files = {
            "report.xml": _report(("one", "passed", "1")),
            "Starlog.app/report.xml": _report(("bogus", "failed", "1")),
        }
        _, _, summary = _run("ios", files)
        self.assertNotIn("bogus", summary)
        self.assertIn("1 passed, 0 failed", summary)


if __name__ == "__main__":
    unittest.main()
