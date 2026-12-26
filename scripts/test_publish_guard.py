"""Tests for publish_guard (INF-2628). Run: python3 -m unittest scripts/test_publish_guard.py"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import publish_guard

# foundation's Release run 51753323275, as `changeset publish` printed it.
STAGED = """\
🦋 changeset v3.1.0

These packages will be published as they were not found in the registry:
@aramiworks/app-updates@0.5.0
@aramiworks/i18n@0.2.0
@aramiworks/monitoring@0.1.1
6 packages are already published
\x1b[1G\x1b[J◇  Successfully published:
@aramiworks/app-updates@0.5.0
@aramiworks/i18n@0.2.0
\x1b[?25h
Some packages failed to publish:
@aramiworks/monitoring@0.1.1
└ E409: 409 Conflict - PUT https://registry.npmjs.org/@aramiworks%2fmonitoring - Cannot publish over previously staged version "0.1.1".
\x1b[?25l◒  Creating git tags...
\x1b[1G\x1b[J◇  Created git tags.
\x1b[?25h🦋 Exited with code 1
"""

AUTH = """\
Some packages failed to publish:
@x/a@1.0.0
└ E409: 409 Conflict - Cannot publish over previously published version "1.0.0".
@x/b@2.0.0
└ E404: 404 Not Found - PUT https://registry.npmjs.org/@x%2fb
🦋 Exited with code 1
"""

WS = {"name": "monorepo", "private": True, "workspaces": ["packages/*"]}


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FailuresTest(unittest.TestCase):
    def test_reads_the_failed_list_of_a_real_run(self):
        [failure] = publish_guard.failures(STAGED)
        self.assertEqual(
            (failure.name, failure.version), ("@aramiworks/monitoring", "0.1.1")
        )
        self.assertTrue(failure.conflict)

    def test_each_package_gets_its_own_reason(self):
        a, b = publish_guard.failures(AUTH)
        self.assertTrue(a.conflict)
        self.assertFalse(b.conflict)
        self.assertIn("E404", b.reason)

    def test_unscoped_package(self):
        [f] = publish_guard.failures(
            "Some packages failed to publish:\ntool@1.2.3\n└ E409: previously published\n"
        )
        self.assertEqual((f.name, f.version), ("tool", "1.2.3"))

    def test_a_package_without_a_reason_is_no_conflict(self):
        [f] = publish_guard.failures("Some packages failed to publish:\n@x/a@1.0.0\n")
        self.assertFalse(f.conflict)

    def test_no_failed_list(self):
        self.assertEqual(publish_guard.failures("npm error code ENEEDAUTH\n"), [])


class TagNameTest(unittest.TestCase):
    def test_workspace_package(self):
        self.assertEqual(publish_guard.tag_name("@x/a", "1.0.0", WS), "@x/a@1.0.0")

    def test_single_package(self):
        self.assertEqual(
            publish_guard.tag_name("tool", "1.0.0", {"name": "tool"}), "v1.0.0"
        )


HEAD = "8250c567bbbcd77c6dd2af61065387fc051da109"
LIVE = lambda n, v: HEAD
MISSING = lambda n, v: None


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.tags = []
        self.out = Path(tempfile.mkdtemp()) / "changesets-output.ndjson"

    def guard(
        self, code, output, lookup, has_tag=lambda tag: False, wait=600, head=HEAD
    ):
        return publish_guard.guard(
            code,
            output,
            WS,
            wait=wait,
            interval=15,
            head=head,
            lookup=lookup,
            has_tag=has_tag,
            make_tag=self.tags.append,
            output_file=str(self.out),
            sleep=self.clock.sleep,
            clock=self.clock,
        )

    def events(self):
        if not self.out.exists():
            return []
        return [json.loads(line) for line in self.out.read_text().splitlines()]

    def test_success_passes_untouched(self):
        self.assertEqual(self.guard(0, STAGED, MISSING), 0)
        self.assertEqual(self.tags, [])

    def test_staged_version_that_goes_live_from_this_commit_passes_and_is_tagged(self):
        # Live on the third check, as monitoring@0.1.1 went live 80 s after the failure.
        checks = []

        def live(name, version):
            checks.append(name)
            return HEAD if len(checks) >= 3 else None

        self.assertEqual(self.guard(1, STAGED, live), 0)
        self.assertEqual(self.tags, ["@aramiworks/monitoring@0.1.1"])
        self.assertEqual(
            self.events(),
            [
                {
                    "type": "git-tag",
                    "tag": "@aramiworks/monitoring@0.1.1",
                    "packageName": "@aramiworks/monitoring",
                }
            ],
        )
        self.assertEqual(self.clock.now, 30)

    def test_a_version_built_from_another_commit_stays_red(self):
        # What really happened: npm's monitoring@0.1.1 came from the Version PR's head.
        other = lambda n, v: "23edc7d294813911a8d4c6f6ef27009e02d9e3f2"
        self.assertEqual(self.guard(1, STAGED, other), 1)
        self.assertEqual(self.tags, [])
        self.assertEqual(self.events(), [])

    def test_a_version_without_git_head_stays_red(self):
        self.assertEqual(self.guard(1, STAGED, lambda n, v: ""), 1)
        self.assertEqual(self.tags, [])

    def test_an_unknown_head_stays_red(self):
        self.assertEqual(self.guard(1, STAGED, LIVE, head=""), 1)
        self.assertEqual(self.tags, [])

    def test_an_existing_tag_is_not_made_again_but_still_recorded(self):
        self.assertEqual(self.guard(1, STAGED, LIVE, has_tag=lambda t: True), 0)
        self.assertEqual(self.tags, [])
        self.assertEqual(len(self.events()), 1)

    def test_a_version_that_never_goes_live_stays_red(self):
        self.assertEqual(self.guard(1, STAGED, MISSING, wait=60), 1)
        self.assertEqual(self.tags, [])
        self.assertEqual(self.events(), [])
        self.assertEqual(self.clock.now, 60)

    def test_any_other_failure_stays_red_without_waiting(self):
        self.assertEqual(self.guard(1, AUTH, LIVE), 1)
        self.assertEqual(self.tags, [])
        self.assertEqual(self.clock.now, 0)

    def test_unreadable_output_keeps_the_exit_code(self):
        self.assertEqual(self.guard(2, "npm error code ENEEDAUTH\n", LIVE), 2)


class MainTest(unittest.TestCase):
    def test_passes_the_command_through(self):
        self.assertEqual(
            publish_guard.main(["--", sys.executable, "-c", "print('hi')"]), 0
        )

    def test_keeps_a_failure_it_cannot_read(self):
        code = publish_guard.main(
            ["--", sys.executable, "-c", "import sys; sys.exit(3)"]
        )
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()
