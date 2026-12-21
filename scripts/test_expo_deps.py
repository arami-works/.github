"""Tests for expo_deps.py (INF-2571)."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import expo_deps

SCRIPT = pathlib.Path(__file__).with_name("expo_deps.py")

CHECK_OUTPUT = textwrap.dedent("""\
    Skipped checking dependencies: react-native-keyboard-controller. These dependencies are listed in expo.install.exclude in package.json.
    The following packages should be updated for best compatibility with the installed expo version:
      @sentry/react-native@8.39.0 - expected version: ~7.11.0
      expo@57.0.33 - expected version: ~57.0.34
      expo-updates@57.0.28 - expected version: ~57.0.29
      react-native-reanimated@4.1.0 - expected version: ~4.2.1
    Your project may not work correctly until you install the expected versions of the packages.
""")

PKG = {
    "name": "app",
    "version": "1.0.0",
    "dependencies": {"expo": "~57.0.33"},
    "devDependencies": {"jest": "^30.0.0"},
}
LOCK = {
    "name": "app",
    "version": "1.0.0",
    "packages": {
        "": {"name": "app", "version": "1.0.0", "dependencies": {"expo": "~57.0.33"}},
        "node_modules/expo": {"version": "57.0.33"},
    },
}


def bumped(doc, version):
    doc = json.loads(json.dumps(doc))
    doc["version"] = version
    if "packages" in doc:
        doc["packages"][""]["version"] = version
    return doc


class JudgeTest(unittest.TestCase):
    def test_patch_drift_only_warns(self):
        _, warnings = expo_deps.judge(CHECK_OUTPUT)
        self.assertIn("expo@57.0.33, Expo expects ~57.0.34", warnings)
        self.assertIn("expo-updates@57.0.28, Expo expects ~57.0.29", warnings)
        self.assertEqual(len(warnings), 2)

    def test_major_and_minor_drift_fail(self):
        errors, _ = expo_deps.judge(CHECK_OUTPUT)
        self.assertEqual(
            errors,
            [
                "@sentry/react-native@8.39.0, Expo expects ~7.11.0",
                "react-native-reanimated@4.1.0, Expo expects ~4.2.1",
            ],
        )

    def test_other_lines_ignored(self):
        self.assertEqual(expo_deps.judge("Dependencies are up to date\n"), ([], []))

    def test_unparsable_version_fails(self):
        errors, _ = expo_deps.judge("  foo@latest - expected version: ~1.2.0\n")
        self.assertEqual(errors, ["foo@latest, Expo expects ~1.2.0"])


class ChangedTest(unittest.TestCase):
    def test_version_bump_is_no_dependency_change(self):
        self.assertFalse(
            expo_deps.deps_changed(
                PKG, bumped(PKG, "1.1.0"), LOCK, bumped(LOCK, "1.1.0")
            )
        )

    def test_dependency_range_change(self):
        head = json.loads(json.dumps(PKG))
        head["dependencies"]["expo"] = "~57.0.34"
        self.assertTrue(expo_deps.deps_changed(PKG, head, LOCK, LOCK))

    def test_dev_dependency_added(self):
        head = json.loads(json.dumps(PKG))
        head["devDependencies"]["eslint"] = "^9.0.0"
        self.assertTrue(expo_deps.deps_changed(PKG, head, LOCK, LOCK))

    def test_lockfile_only_change(self):
        head = json.loads(json.dumps(LOCK))
        head["packages"]["node_modules/expo"]["version"] = "57.0.34"
        self.assertTrue(expo_deps.deps_changed(PKG, PKG, LOCK, head))

    def test_missing_lockfile(self):
        self.assertFalse(expo_deps.deps_changed(PKG, PKG, None, None))
        self.assertTrue(expo_deps.deps_changed(PKG, PKG, None, LOCK))


class CheckTest(unittest.TestCase):
    """End to end in a git repo with a stub npx."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.repo = root / "repo"
        self.app = self.repo / "app"
        self.app.mkdir(parents=True)
        bin_dir = root / "bin"
        bin_dir.mkdir()
        npx = bin_dir / "npx"
        npx.write_text(
            '#!/bin/sh\necho ran >> "$CALLS"\nprintf "%s" "$FAKE_OUT"\nexit "${FAKE_CODE:-0}"\n'
        )
        npx.chmod(0o755)
        self.calls = root / "calls"
        self.env = dict(
            os.environ,
            PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            CALLS=str(self.calls),
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@example.com",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@example.com",
        )
        self.git("init", "-q", "-b", "main")
        self.write(PKG, LOCK)
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD").strip()

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
            env=self.env,
        ).stdout

    def write(self, pkg, lock):
        (self.app / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")
        (self.app / "package-lock.json").write_text(json.dumps(lock, indent=2) + "\n")

    def commit(self, pkg, lock):
        self.write(pkg, lock)
        self.git("commit", "-qam", "head")

    def run_check(self, out="", code=0):
        env = dict(self.env, FAKE_OUT=out, FAKE_CODE=str(code))
        return subprocess.run(
            [sys.executable, str(SCRIPT), "check", "--base", self.base],
            cwd=self.app,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_version_pr_skips_expo(self):
        self.commit(bumped(PKG, "1.1.0"), bumped(LOCK, "1.1.0"))
        r = self.run_check(CHECK_OUTPUT, 1)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("no dependency changed", r.stdout)
        self.assertFalse(self.calls.exists())

    def test_dependency_change_with_patch_drift_passes(self):
        head = json.loads(json.dumps(PKG))
        head["dependencies"]["zod"] = "^4.0.0"
        self.commit(head, LOCK)
        out = "  expo@57.0.33 - expected version: ~57.0.34\n"
        r = self.run_check(out, 1)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("::warning title=expo-deps::expo@57.0.33", r.stdout)
        self.assertTrue(self.calls.exists())

    def test_dependency_change_with_minor_drift_fails(self):
        head = json.loads(json.dumps(PKG))
        head["dependencies"]["react-native-reanimated"] = "~4.1.0"
        self.commit(head, LOCK)
        r = self.run_check(CHECK_OUTPUT, 1)
        self.assertEqual(r.returncode, 1)
        self.assertIn(
            "::error title=expo-deps::react-native-reanimated@4.1.0", r.stdout
        )

    def test_expo_failing_without_a_package_fails(self):
        head = json.loads(json.dumps(PKG))
        head["dependencies"]["zod"] = "^4.0.0"
        self.commit(head, LOCK)
        r = self.run_check("Error: Cannot find module 'expo'\n", 1)
        self.assertEqual(r.returncode, 1)
        self.assertIn("without listing a package", r.stdout)

    def test_clean_check_passes(self):
        head = json.loads(json.dumps(PKG))
        head["dependencies"]["zod"] = "^4.0.0"
        self.commit(head, LOCK)
        r = self.run_check("Dependencies are up to date\n", 0)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class WorkflowTest(unittest.TestCase):
    def test_ci_runs_the_script(self):
        text = (
            pathlib.Path(__file__).parents[1] / ".github/workflows/ci.yml"
        ).read_text()
        self.assertIn("scripts/expo_deps.py", text)
        self.assertNotIn('"cmd": "npx --no-install expo install --check"', text)


if __name__ == "__main__":
    unittest.main()
