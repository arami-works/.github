"""Tests for e2e-check.yml.

The coverage step (INF-2496) runs as written in the workflow, in throwaway apps, with the
inputs' defaults as env. The diff rule and the PR-body waiver are gone (INF-2540 D7).
"""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/e2e-check.yml"
INPUTS = ("native_paths", "web_paths")


def _block(lines: list[str], start: int) -> str:
    """The `run: |` block that follows line `start`, dedented."""
    i = next(n for n in range(start, len(lines)) if lines[n].strip() == "run: |")
    indent = len(lines[i]) - len(lines[i].lstrip()) + 2
    out = []
    for line in lines[i + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        out.append(line[indent:])
    return "\n".join(out)


def _default(text: str, name: str) -> str:
    m = re.search(
        rf"^      {name}:\n(?:        .*\n)*?        default: (.*)$", text, re.MULTILINE
    )
    assert m, f"no default for {name}"
    raw = m.group(1).strip()
    if raw[0] in "'\"":
        quote = raw[0]
        raw = raw[1:-1]
        if quote == "'":
            raw = raw.replace("''", "'")
    return raw


TEXT = WORKFLOW.read_text()
LINES = TEXT.splitlines()
DEFAULTS = {n.upper(): _default(TEXT, n) for n in INPUTS}


class NoDiffRuleTest(unittest.TestCase):
    """INF-2540 D7: app changes need no flow change, and the PR body is not read."""

    def test_diff_rule_step_is_gone(self):
        self.assertNotIn("Require e2e updates", TEXT)
        self.assertNotIn("pull_request.body", TEXT)

    def test_old_inputs_are_still_accepted(self):
        for name in ("source_paths", "ignore_paths"):
            with self.subTest(name=name):
                self.assertRegex(
                    TEXT, rf"(?m)^      {name}:\n        description: \"Deprecated"
                )
                self.assertNotIn(f"inputs.{name}", TEXT)


COVERAGE_STEP = "Every testID has an e2e flow"
COVERAGE = _block(
    LINES, next(i for i, line in enumerate(LINES) if COVERAGE_STEP in line)
)


def run_coverage(files: dict[str, str], **env: str) -> subprocess.CompletedProcess:
    """Runs the coverage step in a throwaway app holding `files` (path -> content)."""
    with tempfile.TemporaryDirectory() as d:
        for f, content in files.items():
            p = Path(d, f)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
        return subprocess.run(
            ["bash", "-e", "-c", COVERAGE],
            cwd=d,
            env={
                **os.environ,
                "NATIVE_PATHS": DEFAULTS["NATIVE_PATHS"],
                "WEB_PATHS": DEFAULTS["WEB_PATHS"],
                **env,
            },
            capture_output=True,
            check=False,
            text=True,
        )


SCREEN = {"src/Home.tsx": '<View testID="home-screen" /><Row testID={`row-${id}`} />'}
NATIVE = {
    ".maestro/flows/home.yaml": "- assertVisible:\n    id: home-screen\n- tapOn:\n    id: row-1\n"
}
WEB = {"e2e/web/home.spec.ts": 'getByTestId("home-screen"); getByTestId("row-1");'}


class E2ECoverageTest(unittest.TestCase):
    """INF-2496: every testID in app/ and src/ is reached by both suites or listed as uncovered."""

    def passes(self, files, **env):
        r = run_coverage(files, **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def fails(self, files, **env):
        r = run_coverage(files, **env)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_covered_on_both_passes(self):
        out = self.passes({**SCREEN, **NATIVE, **WEB})
        self.assertIn("2 of 2 testIDs reached", out)

    def test_missing_on_web_names_the_id(self):
        out = self.fails({**SCREEN, **NATIVE})
        self.assertIn('Web (Playwright): no e2e step reaches testID "home-screen"', out)
        self.assertIn('testID "row-"', out)
        self.assertNotIn("iOS and Android (Maestro): no e2e step", out)

    def test_uncovered_entry_with_reason_passes(self):
        listed = {"e2e/uncovered.json": '{"web": {"home-screen": "x", "row-": "y"}}'}
        out = self.passes({**SCREEN, **NATIVE, **listed})
        self.assertIn("0 of 2 testIDs reached, 2 listed as uncovered", out)

    def test_stale_entry_fails(self):
        listed = {"e2e/uncovered.json": '{"native": {"gone-id": "old"}}'}
        out = self.fails({**SCREEN, **NATIVE, **WEB, **listed})
        self.assertIn('"gone-id" is listed as uncovered but no longer exists', out)

    def test_tests_stories_and_mocks_are_not_the_app(self):
        files = {
            "src/a.test.tsx": '<V testID="t1" />',
            "src/b.stories.tsx": '<V testID="t2" />',
            "src/p/S.states.tsx": '<V testID="t3" />',
            "src/__mocks__/m.ts": '{ testID: "t4" }',
            "src/storybook/f.tsx": '<V testID="t5" />',
        }
        self.assertIn("No testIDs", self.passes(files))

    def test_platform_off(self):
        out = self.passes({**SCREEN, **WEB}, NATIVE_PATHS="")
        self.assertIn("iOS and Android (Maestro): check off for this repo.", out)

    def test_object_style_testid(self):
        out = self.fails({"app/x.tsx": 'const p = { testID: "sheet" };'})
        self.assertIn('testID "sheet"', out)


if __name__ == "__main__":
    unittest.main()
