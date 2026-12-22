"""Tests for ota_guard. Run: python3 -m unittest scripts/test_ota_guard.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ota_guard

SCRIPT = Path(__file__).resolve().parent / "ota_guard.py"


def changeset(*lines):
    return "---\n" + "\n".join(lines) + "\n---\n\nSummary.\n"


def fingerprint(hash_, **sources):
    return {
        "hash": hash_,
        "sources": [{"key": k, "hash": v} for k, v in sources.items()],
    }


def run(*args, stdin=""):
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class LevelTest(unittest.TestCase):
    def test_highest_bump_for_the_package(self):
        sets = [
            changeset('"app": patch'),
            changeset("app: minor"),
            changeset('"other": major'),
        ]
        self.assertEqual(ota_guard.changeset_level("app", sets), "minor")

    def test_patch_only(self):
        self.assertEqual(
            ota_guard.changeset_level("app", [changeset('"app": patch')]), "patch"
        )

    def test_empty_changeset_is_none(self):
        self.assertEqual(ota_guard.changeset_level("app", ["---\n---\n"]), "none")

    def test_no_changesets_is_none(self):
        self.assertEqual(ota_guard.changeset_level("app", []), "none")

    def test_cli_skips_readme(self):
        with tempfile.TemporaryDirectory() as d:
            readme = Path(d, "README.md")
            readme.write_text(changeset('"app": major'))
            patch = Path(d, "fix.md")
            patch.write_text(changeset('"app": patch'))
            r = run("level", "--package", "app", str(readme), str(patch))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "patch")


class BaseTagTest(unittest.TestCase):
    TAGS = (
        "refs/tags/v1.8.0",
        "refs/tags/v1.8.3",
        "refs/tags/v1.9.0",
        "refs/tags/v1.9.1",
        "refs/tags/v1.9.2-rc.0",
        "refs/tags/v1.10.0",
    )

    def test_newest_patch_of_the_same_major_minor_below(self):
        self.assertEqual(ota_guard.base_tag("1.9.3", self.TAGS), "v1.9.1")

    def test_first_patch_compares_with_the_store_release(self):
        self.assertEqual(ota_guard.base_tag("1.9.1", self.TAGS), "v1.9.0")

    def test_store_release_has_no_base(self):
        self.assertEqual(ota_guard.base_tag("1.10.0", self.TAGS), "")

    def test_no_release_of_that_major_minor_yet(self):
        self.assertEqual(ota_guard.base_tag("2.0.1", self.TAGS), "")

    def test_prerelease_tags_are_ignored(self):
        self.assertEqual(ota_guard.base_tag("1.9.3", ["v1.9.2-rc.0"]), "")

    def test_cli_writes_the_tag(self):
        r = run("base-tag", "--version", "1.8.4", stdin="\n".join(self.TAGS))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "tag=v1.8.3")


class CompareTest(unittest.TestCase):
    def test_same_hash_passes(self):
        a = fingerprint("aaa", **{"package.json": "1"})
        self.assertEqual(ota_guard.compare(a, a), (True, []))

    def test_lists_changed_added_and_removed_sources(self):
        a = fingerprint("aaa", **{"app.json": "1", "plugins/x": "2", "gone": "3"})
        b = fingerprint("bbb", **{"app.json": "1", "plugins/x": "9", "new": "4"})
        self.assertEqual(ota_guard.compare(a, b), (False, ["gone", "new", "plugins/x"]))

    def test_npm_scripts_alone_pass(self):
        # Expo hashes package.json scripts when android/ios use `expo run:*`; none ship in the binary.
        a = fingerprint("aaa", **{"app.json": "1", "packageJson:scripts": "1"})
        b = fingerprint("bbb", **{"app.json": "1", "packageJson:scripts": "2"})
        self.assertEqual(ota_guard.compare(a, b), (True, []))
        c = fingerprint("ccc", **{"app.json": "1"})
        self.assertEqual(ota_guard.compare(a, c), (True, []))

    def test_npm_scripts_are_left_out_of_a_real_change(self):
        a = fingerprint("aaa", **{"app.json": "1", "packageJson:scripts": "1"})
        b = fingerprint("bbb", **{"app.json": "2", "packageJson:scripts": "2"})
        self.assertEqual(ota_guard.compare(a, b), (False, ["app.json"]))

    def test_expo_config_code_alone_passes(self):
        # app.config.ts loads @aramiworks/expo-config's build/; the resolved config is hashed as
        # expoConfig, so a code change with no effect on it is not native (INF-2592 D5).
        lib = "node_modules/@aramiworks/expo-config/build/app-env.js"
        a = fingerprint("aaa", **{"expoConfig": "1", lib: "1", "gone/build/x.js": "1"})
        b = fingerprint("bbb", **{"expoConfig": "1", lib: "2", "gone/build/x.js": "1"})
        self.assertEqual(ota_guard.compare(a, b), (True, []))
        c = fingerprint("ccc", **{"expoConfig": "1", "gone/build/x.js": "1"})
        self.assertEqual(ota_guard.compare(a, c), (True, []))

    def test_expo_config_plugins_and_resolved_config_still_count(self):
        lib = "node_modules/@aramiworks/expo-config/build/app-env.js"
        plugin = "node_modules/@aramiworks/expo-config/plugins/gradle-memory/index.js"
        a = fingerprint("aaa", **{"expoConfig": "1", lib: "1", plugin: "1"})
        b = fingerprint("bbb", **{"expoConfig": "2", lib: "2", plugin: "2"})
        self.assertEqual(ota_guard.compare(a, b), (False, ["expoConfig", plugin]))

    def test_cli_says_scripts_were_ignored(self):
        r = self._cli(
            fingerprint("aaa", **{"packageJson:scripts": "1"}),
            fingerprint("bbb", **{"packageJson:scripts": "2"}),
        )
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("ignored: packageJson:scripts", r.stdout)

    def _cli(self, base, head, *extra):
        with tempfile.TemporaryDirectory() as d:
            pa, pb = Path(d, "base.json"), Path(d, "head.json")
            pa.write_text(json.dumps(base))
            pb.write_text(json.dumps(head))
            return run("compare", str(pa), str(pb), *extra)

    def test_cli_passes_on_equal(self):
        a = fingerprint("aaa", x="1")
        r = self._cli(a, a)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("unchanged", r.stdout)

    def test_cli_fails_with_sources_and_hint(self):
        r = self._cli(
            fingerprint("aaa", x="1"), fingerprint("bbb", x="2"), "--hint", "bump minor"
        )
        self.assertEqual(r.returncode, 1)
        self.assertIn("changed: x", r.stdout)
        self.assertIn("bump minor", r.stdout)


if __name__ == "__main__":
    unittest.main()
