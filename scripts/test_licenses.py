"""Tests for licenses (INF-2631). Run: python3 -m unittest scripts/test_licenses.py"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import licenses


def lock(**packages):
    return {"lockfileVersion": 3, "packages": {"": {"name": "app"}, **packages}}


NOTHING = lambda path: {}


class AllowedTest(unittest.TestCase):
    def test_plain_licences(self):
        self.assertTrue(licenses.allowed("MIT"))
        self.assertFalse(licenses.allowed("GPL-3.0-only"))

    def test_or_needs_one_side(self):
        # node-forge
        self.assertTrue(licenses.allowed("(BSD-3-Clause OR GPL-2.0)"))
        self.assertFalse(licenses.allowed("GPL-2.0 OR AGPL-3.0"))

    def test_and_needs_every_side(self):
        # @img/sharp-win32-x64
        self.assertTrue(licenses.allowed("Apache-2.0 AND LGPL-3.0-or-later AND MIT"))
        self.assertFalse(licenses.allowed("MIT AND GPL-3.0-only"))

    def test_and_binds_tighter_than_or(self):
        self.assertTrue(licenses.allowed("GPL-3.0-only OR MIT AND ISC"))
        self.assertFalse(licenses.allowed("(GPL-3.0-only OR MIT) AND SSPL-1.0"))

    def test_with_and_plus(self):
        self.assertTrue(licenses.allowed("Apache-2.0 WITH LLVM-exception"))
        self.assertFalse(licenses.allowed("GPL-2.0 WITH Classpath-exception-2.0"))
        self.assertTrue(licenses.allowed("LGPL-3.0-or-later+"))

    def test_unreadable(self):
        for bad in ["(MIT", "MIT OR", "AND MIT", "MIT ISC"]:
            with self.assertRaises(licenses.Unreadable, msg=bad):
                licenses.allowed(bad)


class DeclaredTest(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(licenses.declared({"license": "MIT"}), "MIT")
        self.assertEqual(licenses.declared({"license": {"type": "ISC"}}), "ISC")
        # exit@0.1.2's package.json
        self.assertEqual(
            licenses.declared({"licenses": [{"type": "MIT", "url": "x"}]}), "MIT"
        )
        self.assertEqual(
            licenses.declared({"licenses": [{"type": "MIT"}, {"type": "Apache-2.0"}]}),
            "MIT OR Apache-2.0",
        )
        self.assertEqual(licenses.declared({}), "")


class ProblemsTest(unittest.TestCase):
    def test_allowed_tree_passes(self):
        tree = lock(
            **{
                "node_modules/a": {"version": "1.0.0", "license": "MIT"},
                "node_modules/a/node_modules/b": {"version": "2.0.0", "license": "ISC"},
            }
        )
        self.assertEqual(licenses.problems(tree, NOTHING), [])

    def test_names_each_bad_package(self):
        tree = lock(
            **{
                "node_modules/gpl": {"version": "1.0.0", "license": "GPL-3.0-only"},
                "node_modules/odd": {"version": "1.0.0", "license": "SEE LICENSE IN x"},
                "node_modules/bare": {"version": "1.0.0"},
            }
        )
        self.assertEqual(
            licenses.problems(tree, NOTHING),
            [
                "bare@1.0.0: no licence",
                "gpl@1.0.0: GPL-3.0-only",
                "odd@1.0.0: unreadable licence 'SEE LICENSE IN x'",
            ],
        )

    def test_dev_packages_do_not_count_but_dev_optional_does(self):
        tree = lock(
            **{
                "node_modules/devtool": {
                    "version": "1",
                    "license": "GPL-3.0-only",
                    "dev": True,
                },
                "node_modules/native": {
                    "version": "1",
                    "license": "GPL-3.0-only",
                    "devOptional": True,
                },
            }
        )
        self.assertEqual(licenses.problems(tree, NOTHING), ["native@1: GPL-3.0-only"])

    def test_own_packages_and_workspace_links_are_exempt(self):
        tree = lock(
            **{
                "node_modules/@aramiworks/design-app": {"version": "3.0.0"},
                "node_modules/pkg": {"resolved": "packages/pkg", "link": True},
                "packages/pkg": {"name": "pkg", "version": "1.0.0"},
            }
        )
        self.assertEqual(licenses.problems(tree, NOTHING), [])

    def test_falls_back_to_the_installed_package(self):
        tree = lock(**{"node_modules/exit": {"version": "0.1.2"}})
        read = lambda path: (
            {"licenses": [{"type": "MIT"}]} if path == "node_modules/exit" else {}
        )
        self.assertEqual(licenses.problems(tree, read), [])


class HardeningTest(unittest.TestCase):
    def test_an_alias_under_our_scope_is_not_exempt(self):
        # "@aramiworks/x": "npm:gpl-pkg@1.0.0"
        tree = lock(
            **{
                "node_modules/@aramiworks/x": {
                    "name": "gpl-pkg",
                    "version": "1.0.0",
                    "license": "GPL-3.0-only",
                }
            }
        )
        self.assertEqual(
            licenses.problems(tree, NOTHING), ["@aramiworks/x@1.0.0: GPL-3.0-only"]
        )

    def test_the_installed_package_wins_over_the_lockfile(self):
        tree = lock(**{"node_modules/a": {"version": "1.0.0", "license": "MIT"}})
        read = lambda path: {"name": "a", "version": "1.0.0", "license": "AGPL-3.0"}
        self.assertEqual(licenses.problems(tree, read), ["a@1.0.0: AGPL-3.0"])

    def test_an_unknown_lockfile_format_fails_closed(self):
        for bad in [{"lockfileVersion": 1, "dependencies": {}}, {"lockfileVersion": 3}]:
            with self.assertRaises(licenses.Unreadable):
                licenses.problems(bad, NOTHING)


class MainTest(unittest.TestCase):
    def write(self, tree, installed=None):
        root = Path(tempfile.mkdtemp())
        (root / "package-lock.json").write_text(json.dumps(tree))
        for path, manifest in (installed or {}).items():
            (root / path).mkdir(parents=True)
            (root / path / "package.json").write_text(json.dumps(manifest))
        return str(root / "package-lock.json")

    def test_exit_codes(self):
        good = self.write(
            lock(**{"node_modules/exit": {"version": "0.1.2"}}),
            {"node_modules/exit": {"licenses": [{"type": "MIT"}]}},
        )
        self.assertEqual(licenses.main(["check", "--lockfile", good]), 0)
        bad = self.write(
            lock(**{"node_modules/x": {"version": "1", "license": "AGPL-3.0"}})
        )
        self.assertEqual(licenses.main(["check", "--lockfile", bad]), 1)
        v1 = self.write({"lockfileVersion": 1, "dependencies": {}})
        self.assertEqual(licenses.main(["check", "--lockfile", v1]), 1)


if __name__ == "__main__":
    unittest.main()
