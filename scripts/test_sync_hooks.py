"""Tests for scripts/sync_hooks.py (INF-2373)."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "sync_hooks.py"


def run(templates: Path, kind: str, repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--templates",
            str(templates),
            "--kind",
            kind,
            "--repo",
            str(repo),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


class SyncHooksTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.templates = base / "templates"
        self.repo = base / "repo"
        self.repo.mkdir()
        husky = self.templates / "npm" / ".husky"
        husky.mkdir(parents=True)
        (husky / "pre-commit").write_text("#!/bin/sh\nexit 0\n")
        (husky / "pre-commit").chmod(0o755)
        (self.templates / "npm" / ".lintstagedrc.json").write_text("{}\n")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_copies_new_files_with_mode(self) -> None:
        r = run(self.templates, "npm", self.repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            sorted(r.stdout.split()), [".husky/pre-commit", ".lintstagedrc.json"]
        )
        hook = self.repo / ".husky" / "pre-commit"
        self.assertEqual(hook.read_text(), "#!/bin/sh\nexit 0\n")
        self.assertTrue(os.access(hook, os.X_OK))

    def test_identical_prints_nothing(self) -> None:
        run(self.templates, "npm", self.repo)
        r = run(self.templates, "npm", self.repo)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")

    def test_overwrites_drifted_file(self) -> None:
        run(self.templates, "npm", self.repo)
        (self.repo / ".lintstagedrc.json").write_text('{"x": 1}\n')
        r = run(self.templates, "npm", self.repo)
        self.assertEqual(r.stdout.split(), [".lintstagedrc.json"])
        self.assertEqual((self.repo / ".lintstagedrc.json").read_text(), "{}\n")

    def test_restores_lost_exec_bit(self) -> None:
        run(self.templates, "npm", self.repo)
        (self.repo / ".husky" / "pre-commit").chmod(0o644)
        r = run(self.templates, "npm", self.repo)
        self.assertEqual(r.stdout.split(), [".husky/pre-commit"])
        self.assertTrue(os.access(self.repo / ".husky" / "pre-commit", os.X_OK))

    def test_leaves_other_files_alone(self) -> None:
        (self.repo / "package.json").write_text('{"name": "x"}\n')
        (self.repo / ".husky").mkdir()
        (self.repo / ".husky" / "post-merge").write_text("keep\n")
        run(self.templates, "npm", self.repo)
        self.assertEqual((self.repo / "package.json").read_text(), '{"name": "x"}\n')
        self.assertEqual((self.repo / ".husky" / "post-merge").read_text(), "keep\n")

    def test_unknown_kind_exits_2(self) -> None:
        r = run(self.templates, "nope", self.repo)
        self.assertEqual(r.returncode, 2)
        self.assertIn("nope", r.stderr)


if __name__ == "__main__":
    unittest.main()
