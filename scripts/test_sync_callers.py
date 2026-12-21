"""Tests for sync_callers.py (INF-2534)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sync_callers

SCRIPT = Path(__file__).parent / "sync_callers.py"
ROOT = Path(__file__).parent.parent


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.callers = base / "callers"
        self.callers.mkdir()
        (self.callers / "pr.yml").write_text("name: PR\n")
        (self.callers / "e2e-check.yml").write_text("name: E2E check\n")
        (self.callers / "title.yml").write_text("name: Title\n")
        (self.callers / "ota-rollback.yml").write_text("name: Rollback\n")
        (self.callers / "develop.yml").write_text("name: Develop\n")
        self.repo = base / "repo"
        (self.repo / ".github" / "workflows").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def wf(self, name):
        return self.repo / ".github" / "workflows" / name

    def test_copies_missing_and_different_files(self):
        self.wf("pr.yml").write_text("name: PR\n    with:\n      types_path: x\n")
        changed = sync_callers.sync(self.callers, self.repo)
        self.assertEqual(
            changed,
            [
                ".github/workflows/pr.yml",
                ".github/workflows/e2e-check.yml",
                ".github/workflows/title.yml",
                ".github/workflows/ota-rollback.yml",
            ],
        )
        self.assertEqual(self.wf("pr.yml").read_text(), "name: PR\n")
        self.assertEqual(self.wf("e2e-check.yml").read_text(), "name: E2E check\n")

    def test_in_sync_changes_nothing(self):
        sync_callers.sync(self.callers, self.repo)
        self.assertEqual(sync_callers.sync(self.callers, self.repo), [])

    def test_leaves_other_workflows_alone(self):
        self.wf("develop.yml").write_text("name: Mine\n")
        sync_callers.sync(self.callers, self.repo)
        self.assertEqual(self.wf("develop.yml").read_text(), "name: Mine\n")

    def test_missing_template_fails(self):
        (self.callers / "e2e-check.yml").unlink()
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--callers",
                str(self.callers),
                "--repo",
                str(self.repo),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("missing template", r.stderr)

    def test_cli_prints_changed_paths(self):
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--callers",
                str(self.callers),
                "--repo",
                str(self.repo),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout.split(),
            [
                ".github/workflows/pr.yml",
                ".github/workflows/e2e-check.yml",
                ".github/workflows/title.yml",
                ".github/workflows/ota-rollback.yml",
            ],
        )


class TemplateTest(unittest.TestCase):
    """The shipped template takes no per-app inputs (INF-2534 D1)."""

    def test_pr_template_has_no_per_app_inputs(self):
        text = (ROOT / "fixtures" / "callers" / "pr.yml").read_text()
        for name in (
            "typecheck_command",
            "check_command",
            "types_path",
            "build_command",
            "node_version",
        ):
            self.assertNotIn(name, text)


if __name__ == "__main__":
    unittest.main()
