"""Tests for ota_rollback.py (INF-2560). Run: python3 -m unittest scripts/test_ota_rollback.py"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ota_rollback as r


def row(group, message, runtime, platforms, embedded=False):
    return {
        "branch": "develop",
        "message": f'"{message}" (6 hours ago by someone)',
        "runtimeVersion": runtime,
        "isRollBackToEmbedded": embedded,
        "group": group,
        "platforms": platforms,
    }


# Newest first, as `eas update:list --json` prints it (shape read from starlog on 2026-12-21).
LISTING = {
    "name": "develop",
    "currentPage": [
        row("a3", "1.12.1+ccc", "1.12", "android"),
        row("i3", "1.12.1+ccc", "1.12", "ios"),
        row("a2", "1.12.0+bbb", "1.12", "android"),
        row("i1", "1.11.1+aaa", "1.11", "ios"),
        row("a1", "1.11.1+aaa", "1.11", "android"),
    ],
}


def updates(listing=LISTING):
    return r.parse_updates(listing)


class Parse(unittest.TestCase):
    def test_strips_list_decoration(self):
        self.assertEqual(
            r.message_of('"1.12.0+4d2f30b" (6 hours ago by cheunjm)'), "1.12.0+4d2f30b"
        )

    def test_keeps_plain_message(self):
        self.assertEqual(r.message_of("v1.11.0"), "v1.11.0")

    def test_message_with_parentheses_inside_quotes(self):
        self.assertEqual(
            r.message_of('"rollback: 1.12.0+bbb (group a2)" (1 minute ago by bot)'),
            "rollback: 1.12.0+bbb (group a2)",
        )

    def test_group_with_both_platforms(self):
        u = r.parse_updates({"currentPage": [row("g", "m", "1.1", "android, ios")]})[0]
        self.assertEqual(u.platforms, ("android", "ios"))


class Pick(unittest.TestCase):
    def test_republishes_previous_same_runtime(self):
        p = r.pick(updates(), "android")
        self.assertEqual((p.action, p.group, p.runtime), ("republish", "a2", "1.12"))
        self.assertEqual(p.bad, "1.12.1+ccc")
        self.assertTrue(p.message.startswith("rollback: 1.12.0+bbb"))

    def test_first_update_of_runtime_rolls_back_to_embedded(self):
        # iOS has only one 1.12 update; the next older one is 1.11, another runtime.
        p = r.pick(updates(), "ios")
        self.assertEqual((p.action, p.runtime), ("embedded", "1.12"))

    def test_previous_embedded_rollback_means_embedded(self):
        listing = {
            "currentPage": [
                row("b", "1.2.1", "1.2", "ios"),
                row("e", "", "1.2", "ios", embedded=True),
            ]
        }
        self.assertEqual(r.pick(r.parse_updates(listing), "ios").action, "embedded")

    def test_stops_when_newest_already_is_a_rollback(self):
        listing = {
            "currentPage": [
                row("r", "rollback: 1.12.0+bbb (group a2)", "1.12", "android"),
                *LISTING["currentPage"],
            ]
        }
        p = r.pick(r.parse_updates(listing), "android")
        self.assertEqual(p.action, "stop")
        self.assertIn("already is a rollback", p.reason)

    def test_stops_when_newest_is_embedded_rollback(self):
        listing = {
            "currentPage": [
                row("e", "", "1.12", "android", embedded=True),
                *LISTING["currentPage"],
            ]
        }
        self.assertEqual(r.pick(r.parse_updates(listing), "android").action, "stop")

    def test_stops_without_updates(self):
        self.assertEqual(r.pick([], "ios").action, "stop")

    def test_named_group_goes_further_back(self):
        listing = {
            "currentPage": [
                row("r", "rollback: x", "1.12", "android"),
                *LISTING["currentPage"],
            ]
        }
        p = r.pick(r.parse_updates(listing), "android", group="a1")
        self.assertEqual((p.action, p.group, p.runtime), ("republish", "a1", "1.11"))

    def test_named_group_must_hold_the_platform(self):
        p = r.pick(updates(), "android", group="i1")
        self.assertEqual(p.action, "stop")
        self.assertIn("has no android update", p.reason)

    def test_named_group_cannot_be_the_newest(self):
        self.assertEqual(r.pick(updates(), "android", group="a3").action, "stop")


class Commands(unittest.TestCase):
    def test_republish(self):
        argv = r.command(r.pick(updates(), "android"), "develop")
        self.assertEqual(argv[:3], ["update:republish", "--group", "a2"])
        self.assertIn("--non-interactive", argv)
        self.assertEqual(argv[argv.index("--platform") + 1], "android")

    def test_embedded(self):
        argv = r.command(r.pick(updates(), "ios"), "develop")
        self.assertEqual(argv[0], "update:roll-back-to-embedded")
        self.assertEqual(argv[argv.index("--branch") + 1], "develop")
        self.assertEqual(argv[argv.index("--runtime-version") + 1], "1.12")
        self.assertTrue(argv[argv.index("--message") + 1].startswith("rollback:"))


class Stripped(unittest.TestCase):
    def test_keeps_only_project_fields(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src.json"
            src.write_text(
                json.dumps(
                    {
                        "expo": {
                            "name": "Starlog",
                            "slug": "starlog",
                            "owner": "aramiworks",
                            "plugins": ["expo-router"],
                            "extra": {"eas": {"projectId": "p1"}, "router": {}},
                        }
                    }
                )
            )
            out = Path(d) / "out"
            out.mkdir()
            r.stripped_project(src, out)
            expo = json.loads((out / "app.json").read_text())["expo"]
            self.assertEqual(
                expo,
                {
                    "name": "Starlog",
                    "slug": "starlog",
                    "owner": "aramiworks",
                    "extra": {"eas": {"projectId": "p1"}},
                },
            )
            self.assertTrue((out / "package.json").exists())

    def test_missing_project_id_fails(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "a.json"
            src.write_text(json.dumps({"expo": {"slug": "s", "owner": "o"}}))
            with self.assertRaisesRegex(r.RollbackError, "extra.eas.projectId"):
                r.stripped_project(src, Path(d))


class Channel(unittest.TestCase):
    def test_single_branch(self):
        data = {
            "currentPage": {
                "name": "develop",
                "updateBranches": [{"name": "develop", "updateGroups": []}],
            }
        }
        self.assertEqual(r.channel_branch(data, "develop"), "develop")

    def test_rollout_refused(self):
        data = {"currentPage": {"updateBranches": [{"name": "a"}, {"name": "b"}]}}
        with self.assertRaisesRegex(r.RollbackError, "mid-rollout"):
            r.channel_branch(data, "develop")


class FakeEas:
    def __init__(self, listing=LISTING, fail_on=None):
        self.calls = []
        self.listing = listing
        self.fail_on = fail_on

    def __call__(self, argv, cwd):
        self.calls.append(argv)
        sub = argv[3]  # after "npx --yes eas-cli@X"
        self.cwd_app = json.loads((Path(cwd) / "app.json").read_text())
        if sub == "channel:view":
            out = {"currentPage": {"updateBranches": [{"name": "develop"}]}}
        elif sub == "update:list":
            out = self.listing
        else:
            return subprocess.CompletedProcess(
                argv, 1 if sub == self.fail_on else 0, ""
            )
        return subprocess.CompletedProcess(argv, 0, json.dumps(out))


class Run(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.app = Path(self.dir.name) / "app.json"
        self.app.write_text(
            json.dumps(
                {
                    "expo": {
                        "slug": "s",
                        "owner": "o",
                        "extra": {"eas": {"projectId": "p"}},
                    }
                }
            )
        )
        self.summary = Path(self.dir.name) / "summary.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(self.summary)

    def tearDown(self):
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        self.dir.cleanup()

    def publishes(self, eas):
        return [c[3] for c in eas.calls if c[3] not in ("channel:view", "update:list")]

    def test_both_platforms(self):
        eas = FakeEas()
        self.assertEqual(
            r.rollback("develop", ["android", "ios"], self.app, run=eas), 0
        )
        self.assertEqual(
            self.publishes(eas), ["update:republish", "update:roll-back-to-embedded"]
        )
        self.assertIn("OTA rollback (develop)", self.summary.read_text())

    def test_dry_run_publishes_nothing(self):
        eas = FakeEas()
        self.assertEqual(
            r.rollback("develop", ["android", "ios"], self.app, dry_run=True, run=eas),
            0,
        )
        self.assertEqual(self.publishes(eas), [])
        self.assertIn("dry run", self.summary.read_text())

    def test_one_stop_publishes_nothing(self):
        listing = {
            "currentPage": [
                row("r", "rollback: x", "1.12", "ios"),
                *LISTING["currentPage"],
            ]
        }
        eas = FakeEas(listing)
        self.assertEqual(
            r.rollback("develop", ["android", "ios"], self.app, run=eas), 1
        )
        self.assertEqual(self.publishes(eas), [])
        self.assertIn("nothing published", self.summary.read_text())

    def test_failed_publish_fails(self):
        eas = FakeEas(fail_on="update:republish")
        self.assertEqual(r.rollback("develop", ["android"], self.app, run=eas), 1)
        self.assertIn("FAILED", self.summary.read_text())

    def test_bad_platform(self):
        with self.assertRaises(r.RollbackError):
            r.rollback("develop", ["web"], self.app, run=FakeEas())

    def test_main_reports_error(self):
        self.assertEqual(
            r.main(
                [
                    "--environment",
                    "develop",
                    "--app-json",
                    str(Path(self.dir.name) / "none.json"),
                ]
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
