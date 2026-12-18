"""Tests for the `Require e2e updates with app changes` step of e2e-check.yml (INF-2412).

The step's shell runs as written in the workflow, in throwaway repos with a branch `feat`
cut from `main` (standing in for `origin/<base>`), with the inputs' defaults as env.
"""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/e2e-check.yml"
STEP = "Require e2e updates with app changes"
INPUTS = ("source_paths", "ignore_paths", "native_paths", "web_paths")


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
SCRIPT = _block(LINES, next(i for i, line in enumerate(LINES) if STEP in line))
DEFAULTS = {n.upper(): _default(TEXT, n) for n in INPUTS}


def run(files: list[str], body: str = "", **env: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as d:
        git = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
        subprocess.run(
            [*git, "commit", "-q", "--allow-empty", "-m", "base"], check=True
        )
        subprocess.run(
            [*git, "update-ref", "refs/remotes/origin/main", "HEAD"], check=True
        )
        subprocess.run([*git, "checkout", "-q", "-b", "feat"], check=True)
        for f in files:
            p = Path(d, f)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("x\n")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run(
            [*git, "commit", "-q", "--allow-empty", "-m", "change"], check=True
        )
        # No remote here: `git fetch` is a no-op, origin/main is the ref set above.
        script = 'git() { [ "$1" = fetch ] && return 0; command git "$@"; }\n' + SCRIPT
        full_env = {
            **os.environ,
            **DEFAULTS,
            "BASE_REF": "main",
            "PR_BODY": body,
            "PR_DRAFT": "true",
            **env,
        }
        return subprocess.run(
            ["bash", "-e", "-c", script],
            cwd=d,
            env=full_env,
            capture_output=True,
            check=False,
            text=True,
        )


class E2ECheckTest(unittest.TestCase):
    def assertPasses(self, files, body="", **env):
        r = run(files, body, **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def assertFails(self, files, body="", **env):
        r = run(files, body, **env)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def test_no_app_change_passes(self):
        out = self.assertPasses(["docs/a.md", ".github/workflows/x.yml"])
        self.assertIn("No app source changed", out)

    def test_tests_and_stories_need_no_update(self):
        self.assertPasses(
            [
                "src/a.test.ts",
                "src/b.stories.tsx",
                "src/p/Screen.states.tsx",
                "src/storybook/fixtures.ts",
                "src/x/__tests__/y.ts",
            ]
        )

    def test_app_change_without_e2e_fails_on_both(self):
        out = self.assertFails(["src/a.ts"])
        self.assertIn("iOS and Android (Maestro): this PR changes the app", out)
        self.assertIn("Web (Playwright): this PR changes the app", out)

    def test_app_change_with_both_passes(self):
        self.assertPasses(["app/a.tsx", ".maestro/flows/a.yaml", "e2e/web/a.spec.ts"])

    def test_native_only_fails_on_web(self):
        out = self.assertFails(["app/a.tsx", ".maestro/subflows/a.yaml"])
        self.assertIn("iOS and Android (Maestro): updated.", out)
        self.assertIn("Web (Playwright): this PR changes the app", out)

    def test_web_waiver_with_native_update_passes(self):
        self.assertPasses(
            ["app/a.tsx", ".maestro/flows/a.yaml"], "e2e-web: none — native-only screen"
        )

    def test_both_waived(self):
        self.assertPasses(
            ["src/a.ts"], "## Summary\r\n\r\ne2e: none — refactor, same behavior\r\n"
        )

    def test_waiver_forms(self):
        for body in (
            "- `e2e`: none – copy only",
            "* e2e: None - copy only",
            "E2E: none: copy only",
        ):
            with self.subTest(body=body):
                self.assertPasses(["src/a.ts"], body)

    def test_waiver_needs_a_reason(self):
        self.assertFails(["src/a.ts"], "e2e: none")
        self.assertFails(["src/a.ts"], "e2e: none — ")

    def test_waiver_must_start_the_line(self):
        self.assertFails(["src/a.ts"], "we said e2e: none — later")

    def test_native_waiver_leaves_web_checked(self):
        out = self.assertFails(["src/a.ts"], "e2e-native: none — web-only change")
        self.assertIn("iOS and Android (Maestro): no update, waived", out)
        self.assertIn("Web (Playwright): this PR changes the app", out)

    def test_native_check_off(self):
        out = self.assertPasses(["src/a.ts", "e2e/web/a.spec.ts"], NATIVE_PATHS="")
        self.assertIn("check off for this repo", out)

    # Local e2e before ready (INF-2455): non-draft PRs need `e2e: passed locally (...)`.
    FULL = ("app/a.tsx", ".maestro/flows/a.yaml", "e2e/web/a.spec.ts")

    def test_ready_without_local_line_fails(self):
        out = self.assertFails(list(self.FULL), PR_DRAFT="false")
        self.assertIn("e2e: passed locally", out)
        self.assertIn("ios, android, web", out)

    def test_ready_with_local_line_passes(self):
        self.assertPasses(
            list(self.FULL), "e2e: passed locally (ios, android, web)", PR_DRAFT="false"
        )

    def test_ready_line_missing_a_platform_names_it(self):
        out = self.assertFails(
            list(self.FULL), "e2e: passed locally (iOS, web)", PR_DRAFT="false"
        )
        self.assertIn("android", out.split("passed locally")[-1])

    def test_draft_needs_no_local_line(self):
        self.assertPasses(list(self.FULL))

    def test_waiver_covers_local_line(self):
        self.assertPasses(
            ["app/a.tsx", ".maestro/flows/a.yaml"],
            "e2e-web: none — native only\ne2e: passed locally (ios, android)",
            PR_DRAFT="false",
        )
        self.assertPasses(["src/a.ts"], "e2e: none — refactor", PR_DRAFT="false")

    def test_platform_off_not_required(self):
        self.assertPasses(
            ["src/a.ts", "e2e/web/a.spec.ts"],
            "- `e2e: passed locally (web)`",
            NATIVE_PATHS="",
            PR_DRAFT="false",
        )

    def test_no_app_change_ready_passes(self):
        self.assertPasses(["docs/a.md"], PR_DRAFT="false")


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
