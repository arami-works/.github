"""Tests for e2e-maestro.yml's "Run Maestro suite" steps (INF-2540 D5, D6).

The steps run as written in the workflow, with a stub `maestro` (android) or
`maestro-runner` (ios) on PATH that fails or passes as each test asks.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_e2e_maestro_phones import TEXT, _step

ANDROID = _step("android", "Run Maestro suite")
IOS = _step("ios", "Run Maestro suite")

# FAKE_RUNS: one outcome per call (pass, assert, infra, both, other); past the
# end every call passes. Each call's arguments go to $CALLS, one line per call.
STUB = r"""#!/usr/bin/env bash
echo "$*" >> "$CALLS"
n=$(wc -l < "$CALLS" | tr -d ' ')
read -r -a runs <<< "$FAKE_RUNS"
case "${runs[$((n - 1))]:-pass}" in
  pass) echo "all flows passed" ;;
  assert) echo '  ╰─ Element not found: id="settings-sign-out"'; exit 1 ;;
  infra) echo 'Failed to start XCTest driver: timed out after 600s'; exit 1 ;;
  both) echo 'adb: error: device offline'; echo 'Assertion is false: id="tab-index" is visible'; exit 1 ;;
  *) echo 'something odd happened'; exit 1 ;;
esac
"""


def _flow(tags: str = "") -> str:
    return f"appId: ${{MAESTRO_APP_ID}}\n{tags}---\n- launchApp\n"


class Box:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in ("maestro", "maestro-runner"):
            stub = self.bin / name
            stub.write_text(STUB)
            stub.chmod(0o755)
        self.flows = self.root / ".maestro"
        self.flows.mkdir()
        self.artifacts = self.root / ".e2e"
        self.calls = self.root / "calls"

    def write(self, rel: str, text: str):
        path = self.flows / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run(self, script: str, **extra: str) -> subprocess.CompletedProcess:
        (self.root / "temp").mkdir(exist_ok=True)
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "HOME": str(self.root),
            "RUNNER_TEMP": str(self.root / "temp"),
            "ANDROID_USER_HOME": str(self.root / "android"),
            "E2E_ARTIFACTS": str(self.artifacts),
            "E2E_DEVICE": "R5CT",
            "E2E_IPA": str(self.root / "app.ipa"),
            "CALLS": str(self.calls),
            "COMMAND": "",
            "FLOWS": str(self.flows),
            "TAGS": "",
            "TEAM_ID": "GN753HPX64",
            "FAKE_RUNS": "",
        }
        env.update(extra)
        return subprocess.run(
            ["bash", "-eo", "pipefail", "-c", script],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def call_lines(self) -> list[str]:
        return self.calls.read_text().splitlines() if self.calls.exists() else []

    def close(self):
        self.tmp.cleanup()


class SuiteTest(unittest.TestCase):
    def setUp(self):
        self.box = Box()
        self.addCleanup(self.box.close)

    def run_android(self, **env: str) -> subprocess.CompletedProcess:
        return self.box.run(ANDROID, **env)

    def smoke_and_other(self):
        self.box.write("sign-in.yaml", _flow("tags:\n  - smoke\n"))
        self.box.write("profile.yaml", _flow("tags:\n  - profile\n"))

    # Smoke first (D6)

    def test_smoke_then_rest(self):
        self.smoke_and_other()
        r = self.run_android()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        calls = self.box.call_lines()
        self.assertEqual(len(calls), 2)
        self.assertIn("--include-tags smoke", calls[0])
        self.assertIn(f"{self.box.artifacts}/smoke/report.xml", calls[0])
        self.assertIn("--exclude-tags smoke", calls[1])
        self.assertIn(f"{self.box.artifacts}/report.xml", calls[1])

    def test_failed_smoke_skips_the_rest(self):
        self.smoke_and_other()
        r = self.run_android(FAKE_RUNS="assert")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 1)
        self.assertIn("smoke flows failed; the other 1 flows did not run", r.stdout)

    def test_no_smoke_tags_runs_one_stage_with_a_warning(self):
        self.box.write("a.yaml", _flow())
        self.box.write("b.yaml", _flow("tags:\n  - profile\n"))
        r = self.run_android()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("::warning::no smoke flows", r.stdout)
        calls = self.box.call_lines()
        self.assertEqual(len(calls), 1)
        self.assertNotIn("tags", calls[0])

    def test_only_smoke_flows_run_once(self):
        self.box.write("a.yaml", _flow("tags: [smoke, auth]\n"))
        r = self.run_android()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(self.box.call_lines()), 1)

    def test_include_tags_runs_one_stage(self):
        self.smoke_and_other()
        r = self.run_android(TAGS="smoke")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        calls = self.box.call_lines()
        self.assertEqual(len(calls), 1)
        self.assertIn("--include-tags smoke", calls[0])
        self.assertNotIn("exclude", calls[0])

    def test_test_command_runs_once_without_maestro(self):
        self.smoke_and_other()
        r = self.run_android(COMMAND='echo custom > "$E2E_ARTIFACTS/custom"')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.box.call_lines(), [])
        self.assertTrue((self.box.artifacts / "custom").exists())

    def test_config_flow_globs_are_honoured(self):
        # starlog's layout: config.yaml picks flows/*.yaml; subflows are not flows.
        self.box.write(
            "config.yaml",
            "flows:\n  - flows/*.yaml\nexecutionOrder:\n  flowsOrder:\n    - login\n",
        )
        self.box.write("flows/login.yaml", _flow("tags:\n  - smoke\n"))
        self.box.write("subflows/sign-in.yaml", _flow())
        r = self.run_android()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(self.box.call_lines()), 1)

    # Retry only after infra errors (D5)

    def test_assertion_is_not_retried(self):
        self.box.write("a.yaml", _flow())
        r = self.run_android(FAKE_RUNS="assert")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 1)
        self.assertIn("failed on an assertion; not retried", r.stdout)

    def test_infra_error_is_retried_once(self):
        self.box.write("a.yaml", _flow())
        r = self.run_android(FAKE_RUNS="infra pass")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(self.box.call_lines()), 2)
        self.assertIn("::warning::e2e hit an infra error", r.stdout)
        first = (self.box.artifacts / "attempt-1/suite.log").read_text()
        self.assertIn("XCTest driver", first)
        self.assertIn(
            "all flows passed", (self.box.artifacts / "suite.log").read_text()
        )

    def test_second_infra_error_fails(self):
        self.box.write("a.yaml", _flow())
        r = self.run_android(FAKE_RUNS="infra infra")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 2)

    def test_one_retry_per_job(self):
        self.smoke_and_other()
        r = self.run_android(FAKE_RUNS="infra pass infra")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 3)
        self.assertIn("again after its one retry", r.stdout)

    def test_assertion_wins_over_infra(self):
        self.box.write("a.yaml", _flow())
        r = self.run_android(FAKE_RUNS="both")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 1)
        self.assertIn("failed on an assertion", r.stdout)

    def test_unknown_failure_is_not_retried(self):
        self.box.write("a.yaml", _flow())
        r = self.run_android(FAKE_RUNS="other")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(len(self.box.call_lines()), 1)
        self.assertIn("no known infra error", r.stdout)

    def test_test_command_failure_is_classified(self):
        r = self.run_android(COMMAND="echo 'Element not found: id=x'; exit 1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("failed on an assertion", r.stdout)

    # iOS

    def test_ios_passes_maestro_vars_and_stages(self):
        self.smoke_and_other()
        r = self.box.run(IOS, MAESTRO_APP_ID="so.arami.app")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        calls = self.box.call_lines()
        self.assertEqual(len(calls), 2)
        self.assertIn("-e MAESTRO_APP_ID", calls[0])
        self.assertIn("--include-tags smoke", calls[0])
        self.assertIn("--test-output-dir", calls[1])
        self.assertIn("--exclude-tags smoke", calls[1])

    def test_ios_infra_error_is_retried(self):
        self.box.write("a.yaml", _flow())
        r = self.box.run(IOS, FAKE_RUNS="infra pass")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(self.box.call_lines()), 2)


class SharedLibTest(unittest.TestCase):
    def test_both_jobs_carry_the_same_suite_lib(self):
        def lib(block: str) -> str:
            start = block.index("# >>> suite lib")
            return block[start : block.index("# <<< suite lib")]

        self.assertEqual(lib(ANDROID), lib(IOS))
        self.assertEqual(TEXT.count("# >>> suite lib"), 2)

    def test_old_retry_is_gone(self):
        self.assertNotIn("retrying once on it", TEXT)
        self.assertNotIn("E2E_TEST_SCRIPT", TEXT)


if __name__ == "__main__":
    unittest.main()
