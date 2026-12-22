"""Tests for publish_check (INF-2601). Run: python3 -m unittest scripts/test_publish_check.py"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import publish_check


def pkg(name, version, **extra):
    return {"name": name, "version": version, **extra}


PUBLIC = {"publishConfig": {"access": "public"}}


WS = {"package.json": pkg("monorepo", "0.0.0", private=True, workspaces=["packages/*"])}


class PublishableTest(unittest.TestCase):
    def test_every_public_npmjs_package_counts_bumped_or_not(self):
        head = {
            **WS,
            "packages/a/package.json": pkg("@x/a", "1.1.0", **PUBLIC),
            "packages/b/package.json": pkg("@x/b", "0.1.0", **PUBLIC),
            "packages/tool/package.json": pkg("tool", "1.0.0"),
        }
        self.assertEqual(publish_check.publishable(head), ["@x/a", "@x/b", "tool"])

    def test_only_workspace_packages_count(self):
        head = {
            **WS,
            "packages/a/package.json": pkg("@x/a", "1.0.0", **PUBLIC),
            "fixtures/app/package.json": pkg("fixture-app", "1.0.0"),
            "packages/a/test/fixture/package.json": pkg("nested", "1.0.0"),
        }
        self.assertEqual(publish_check.publishable(head), ["@x/a"])

    def test_without_workspaces_only_the_root_counts(self):
        head = {
            "package.json": pkg("tool", "1.0.0"),
            "fixtures/app/package.json": pkg("fixture-app", "1.0.0"),
        }
        self.assertEqual(publish_check.publishable(head), ["tool"])
        private = {**head, "package.json": pkg("repo", "1.0.0", private=True)}
        self.assertEqual(publish_check.publishable(private), [])

    def test_skips_private_restricted_and_other_registries(self):
        head = {
            "package.json": pkg("monorepo", "0.0.0", private=True, workspaces=["*"]),
            "gh/package.json": pkg(
                "@x/gh",
                "1.0.0",
                publishConfig={"registry": "https://npm.pkg.github.com"},
            ),
            "restricted/package.json": pkg("@x/r", "1.0.0"),
            "noversion/package.json": {"name": "@x/n", **PUBLIC},
        }
        self.assertEqual(publish_check.publishable(head), [])


class MissingTest(unittest.TestCase):
    def test_names_packages_the_registry_does_not_know(self):
        known = {"@x/a"}
        self.assertEqual(
            publish_check.missing(["@x/a", "@x/b"], lambda n: n in known), ["@x/b"]
        )


class CliTest(unittest.TestCase):
    def test_fails_naming_the_unpublished_package(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            git = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
            (repo / "package.json").write_text(json.dumps(WS["package.json"]))
            (repo / "packages/a").mkdir(parents=True)
            (repo / "packages/a/package.json").write_text(
                json.dumps(pkg("@aramiworks/expo-config", "0.1.0", **PUBLIC))
            )
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "base"], check=True)
            (repo / "packages/new").mkdir(parents=True)
            (repo / "packages/new/package.json").write_text(
                json.dumps(
                    pkg("@aramiworks/never-published-inf-2601", "0.1.0", **PUBLIC)
                )
            )
            subprocess.run([*git, "add", "-A"], check=True)
            subprocess.run([*git, "commit", "-q", "-m", "head"], check=True)
            r = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).parent / "publish_check.py"),
                ],
                cwd=d,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(
            "@aramiworks/never-published-inf-2601 has never been published", r.stdout
        )


if __name__ == "__main__":
    unittest.main()
