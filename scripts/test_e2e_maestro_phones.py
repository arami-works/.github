"""Tests for e2e-maestro.yml's native jobs: phones only (INF-2540 D3, D4).

The device-picking and input-checking steps run as written in the workflow, with a stub
`adb` on PATH; the iOS step's devicectl classifier runs on fixture JSON and a profile.
"""

import os
import plistlib
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github/workflows/e2e-maestro.yml"
TEXT = WORKFLOW.read_text()
LINES = TEXT.splitlines()


def _job_start(job: str) -> int:
    return LINES.index(f"  {job}:")


def _step(job: str, name: str) -> str:
    """The `run: |` block of step `name` in `job`, dedented."""
    start = _job_start(job)
    i = next(
        n for n in range(start, len(LINES)) if LINES[n].strip() == f"- name: {name}"
    )
    i = next(n for n in range(i, len(LINES)) if LINES[n].strip() == "run: |")
    indent = len(LINES[i]) - len(LINES[i].lstrip()) + 2
    out = []
    for line in LINES[i + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        out.append(line[indent:])
    return "\n".join(out)


def _heredoc(block: str) -> str:
    """The Python heredoc (<<'PY' ... PY) inside a run block."""
    lines = block.splitlines()
    i = next(n for n, line in enumerate(lines) if "<<'PY'" in line)
    j = next(n for n in range(i + 1, len(lines)) if lines[n] == "PY")
    return "\n".join(lines[i + 1 : j])


STUB_ADB = r"""#!/usr/bin/env bash
# FAKE_DEVICES: "serial:state" words; FAKE_NOT_BOOTED: serials whose boot is not complete.
serial=""
if [ "$1" = "-s" ]; then serial=$2; shift 2; fi
state_of() {
  for d in $FAKE_DEVICES; do
    if [ "${d%%:*}" = "$1" ]; then echo "${d#*:}"; return; fi
  done
}
case "$1" in
  start-server) exit 0 ;;
  devices)
    echo "List of devices attached"
    for d in $FAKE_DEVICES; do printf '%s\t%s\n' "${d%%:*}" "${d#*:}"; done
    ;;
  get-state)
    s=$(state_of "$serial")
    if [ "$s" = "device" ]; then echo device; else echo "error: device $s" >&2; exit 1; fi
    ;;
  shell)
    case "$*" in
      *sys.boot_completed*)
        case " $FAKE_NOT_BOOTED " in *" $serial "*) echo 0 ;; *) echo 1 ;; esac ;;
      *ro.product.model*) echo "Pixel 8" ;;
    esac
    ;;
esac
exit 0
"""


class Sandbox:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.bin = root / "bin"
        self.bin.mkdir()
        adb = self.bin / "adb"
        adb.write_text(STUB_ADB)
        adb.chmod(0o755)
        self.home = root / "android"
        self.locks = self.home / "locks"
        self.github_env = root / "github_env"
        self.github_env.write_text("")
        self.root = root

    def env(self, **extra: str) -> dict:
        env = {
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "ANDROID_USER_HOME": str(self.home),
            "GITHUB_ENV": str(self.github_env),
            "GITHUB_REPOSITORY": "arami-works/app",
            "GITHUB_RUN_ID": "42",
            "LOCK_MAX_AGE_MIN": "60",
            "E2E_PHONE_POLL_SECONDS": "0.2",
            "FAKE_DEVICES": "",
            "FAKE_NOT_BOOTED": "",
        }
        env.update(extra)
        return env

    def close(self):
        self.tmp.cleanup()


PICK_ANDROID = _step("android", "Pick Android device")


class PickAndroidDeviceTest(unittest.TestCase):
    def setUp(self):
        self.box = Sandbox()
        self.addCleanup(self.box.close)

    def run_pick(self, timeout: float = 60, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", "-eo", "pipefail", "-c", PICK_ANDROID],
            env=self.box.env(**env),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

    def test_free_phone_is_selected(self):
        r = self.run_pick(FAKE_DEVICES="R5CT:device")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        written = self.box.github_env.read_text()
        self.assertIn("E2E_DEVICE=R5CT", written)
        self.assertIn("E2E_REAL_DEVICE=1", written)
        self.assertIn(f"E2E_PHONE_LOCK={self.box.locks}/R5CT.lock", written)
        self.assertTrue((self.box.locks / "R5CT.lock").is_dir())

    def test_none_attached_fails_at_once(self):
        r = self.run_pick()
        self.assertEqual(r.returncode, 1)
        self.assertIn("::error::No usable Android phone: none attached", r.stdout)

    def test_emulator_is_never_a_target(self):
        r = self.run_pick(FAKE_DEVICES="emulator-5554:device")
        self.assertEqual(r.returncode, 1)
        self.assertIn("No usable Android phone: none attached", r.stdout)

    def test_unusable_phones_name_the_reason(self):
        for devices, booted, reason in (
            ("R5CT:unauthorized", "", "unauthorized (R5CT)"),
            ("R5CT:offline", "", "offline (R5CT)"),
            ("R5CT:device", "R5CT", "not booted (R5CT)"),
            ("A:unauthorized B:offline", "", "unauthorized (A); offline (B)"),
        ):
            with self.subTest(devices=devices):
                r = self.run_pick(FAKE_DEVICES=devices, FAKE_NOT_BOOTED=booted)
                self.assertEqual(r.returncode, 1)
                self.assertIn(f"::error::No usable Android phone: {reason}", r.stdout)
                self.assertEqual(self.box.github_env.read_text(), "")

    def start_pick(self, **env: str) -> subprocess.Popen:
        proc = subprocess.Popen(
            ["bash", "-eo", "pipefail", "-c", PICK_ANDROID],
            env=self.box.env(**env),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.addCleanup(proc.stdout.close)
        return proc

    def test_held_phone_is_waited_for(self):
        lock = self.box.locks / "R5CT.lock"
        lock.mkdir(parents=True)
        (lock / "owner").write_text("arami-works/other run 7\n")
        proc = self.start_pick(FAKE_DEVICES="R5CT:device")
        first = proc.stdout.readline()
        self.assertEqual(
            first.strip(),
            "Waiting for R5CT: another job holds it (arami-works/other run 7)",
        )
        (lock / "owner").unlink()
        lock.rmdir()
        rest = proc.stdout.read()
        self.assertEqual(proc.wait(timeout=60), 0, rest)
        self.assertIn("E2E_DEVICE=R5CT", self.box.github_env.read_text())

    def test_held_phone_keeps_waiting(self):
        (self.box.locks / "R5CT.lock").mkdir(parents=True)
        proc = self.start_pick(FAKE_DEVICES="R5CT:device")
        try:
            for _ in range(3):
                self.assertIn("Waiting for R5CT", proc.stdout.readline())
            self.assertIsNone(proc.poll())
        finally:
            proc.kill()
            proc.wait()
        self.assertEqual(self.box.github_env.read_text(), "")

    def test_stale_lock_is_cleared(self):
        lock = self.box.locks / "R5CT.lock"
        lock.mkdir(parents=True)
        old = time.time() - 20 * 60
        os.utime(lock, (old, old))
        r = self.run_pick(FAKE_DEVICES="R5CT:device", LOCK_MAX_AGE_MIN="0")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Clearing a stale lock on R5CT", r.stdout)


PICK_IOS = _step("ios", "Pick iOS device")
CLASSIFY_IOS = _heredoc(PICK_IOS)


def _device(udid="00008110", **over):
    d = {
        "hardwareProperties": {"udid": udid, "platform": "iOS", "reality": "physical"},
        "connectionProperties": {"pairingState": "paired", "tunnelState": "connected"},
        "deviceProperties": {
            "name": "Studio iPhone",
            "bootState": "booted",
            "developerModeStatus": "enabled",
        },
    }
    for key, value in over.items():
        section, field = key.split("__")
        d[section][field] = value
    return d


class ClassifyIPhoneTest(unittest.TestCase):
    def classify(self, devices, provisioned=("00008110",)) -> str:
        import json

        with tempfile.TemporaryDirectory() as d:
            dev = Path(d, "devices.json")
            dev.write_text(json.dumps({"result": {"devices": devices}}))
            prof = Path(d, "profile.plist")
            prof.write_bytes(plistlib.dumps({"ProvisionedDevices": list(provisioned)}))
            r = subprocess.run(
                ["python3", "-I", "-", str(dev), str(prof), "e2e-app-ios-device"],
                input=CLASSIFY_IOS,
                capture_output=True,
                text=True,
                check=True,
            )
            return r.stdout.strip()

    def test_usable_iphone(self):
        self.assertEqual(self.classify([_device()]), "ok 00008110")

    def test_reasons(self):
        for over, reason in (
            (
                {"connectionProperties__pairingState": "unpaired"},
                "not paired (Studio iPhone)",
            ),
            (
                {"connectionProperties__tunnelState": "unavailable"},
                "unavailable (Studio iPhone)",
            ),
            ({"deviceProperties__bootState": "shutdown"}, "not booted (Studio iPhone)"),
            (
                {"deviceProperties__developerModeStatus": "disabled"},
                "Developer Mode off (Studio iPhone)",
            ),
        ):
            with self.subTest(reason=reason):
                self.assertEqual(self.classify([_device(**over)]), f"skip {reason}")

    def test_not_in_profile(self):
        self.assertEqual(
            self.classify([_device()], provisioned=("OTHER",)),
            "skip UDID 00008110 not in the provisioning profile of e2e-app-ios-device",
        )

    def test_simulators_and_other_platforms_are_ignored(self):
        self.assertEqual(
            self.classify([_device(hardwareProperties__reality="virtual")]), ""
        )
        self.assertEqual(
            self.classify([_device(hardwareProperties__platform="watchOS")]), ""
        )


class PickIOSDeviceTest(unittest.TestCase):
    def test_no_device_ipa_fails_at_once(self):
        for outcome in ("failure", "success"):
            with self.subTest(download=outcome), tempfile.TemporaryDirectory() as d:
                r = subprocess.run(
                    ["bash", "-eo", "pipefail", "-c", PICK_IOS],
                    env={
                        "PATH": os.environ["PATH"],
                        "APP_DIR": d,
                        "ARTIFACT": "e2e-app-ios-device",
                        "DOWNLOAD": outcome,
                        "RUNNER_TEMP": d,
                    },
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                )
                self.assertEqual(r.returncode, 1)
                self.assertIn(
                    "::error::No usable iPhone: no device IPA in e2e-app-ios-device",
                    r.stdout,
                )

    def test_none_connected_message(self):
        self.assertIn(
            'echo "::error::No usable iPhone: ${reasons:-none connected}"', PICK_IOS
        )


ANDROID_OK = {
    "RUNNER_OS": "macOS",
    "PREFER_REAL": "true",
    "API_LEVEL": "34",
    "ARCH": "",
    "PROFILE": "pixel_6",
}
IOS_OK = {
    "RUNNER_OS": "macOS",
    "APP_ARTIFACT": "e2e-app",
    "PREFER_REAL": "true",
    "RUNTIME": "",
}


class CheckInputsTest(unittest.TestCase):
    def run_check(self, job: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", "-eo", "pipefail", "-c", _step(job, "Check runner and inputs")],
            env={"PATH": os.environ["PATH"], **env},
            capture_output=True,
            text=True,
            check=False,
        )

    def test_defaults_pass_quietly(self):
        for job, env in (("android", ANDROID_OK), ("ios", IOS_OK)):
            with self.subTest(job=job):
                r = self.run_check(job, **env)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("::warning::", r.stdout)

    def test_linux_runner_fails(self):
        for job, env in (("android", ANDROID_OK), ("ios", IOS_OK)):
            with self.subTest(job=job):
                r = self.run_check(job, **{**env, "RUNNER_OS": "Linux"})
                self.assertEqual(r.returncode, 1)
                self.assertIn("::error::", r.stdout)
                self.assertIn("Linux is not supported", r.stdout)

    def test_ios_needs_app_artifact(self):
        r = self.run_check("ios", **{**IOS_OK, "APP_ARTIFACT": ""})
        self.assertEqual(r.returncode, 1)
        self.assertIn("::error::The ios job needs app-artifact", r.stdout)

    def test_deprecated_inputs_warn(self):
        for job, env, name in (
            (
                "android",
                {**ANDROID_OK, "PREFER_REAL": "false"},
                "android-prefer-real-device",
            ),
            ("android", {**ANDROID_OK, "ARCH": "x86_64"}, "android-arch"),
            ("android", {**ANDROID_OK, "API_LEVEL": "35"}, "android-api-level"),
            ("ios", {**IOS_OK, "PREFER_REAL": "false"}, "ios-prefer-real-device"),
            ("ios", {**IOS_OK, "RUNTIME": "iOS-17-0"}, "ios-runtime"),
        ):
            with self.subTest(name=name, env=env):
                r = self.run_check(job, **env)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertIn("::warning::", r.stdout)
                self.assertIn(name, r.stdout)


class NoSimulatorTest(unittest.TestCase):
    def test_no_simulator_or_emulator_paths(self):
        for needle in (
            "simctl",
            "android-emulator-runner",
            "emulator -avd",
            "avdmanager",
            "sdkmanager",
            "Boot emulator",
            "Boot simulator",
            "Delete simulator",
            "using a simulator",
            "booting the emulator",
        ):
            with self.subTest(needle=needle):
                self.assertNotIn(needle, TEXT)

    def test_deprecated_inputs_are_still_declared(self):
        for name in (
            "android-prefer-real-device",
            "ios-prefer-real-device",
            "android-api-level",
            "android-arch",
            "android-profile",
            "ios-runtime",
        ):
            with self.subTest(name=name):
                self.assertRegex(
                    TEXT,
                    rf'(?m)^      {name}:\n        description: "Deprecated and ignored',
                )

    def test_ios_installs_only_the_device_ipa(self):
        ios = "\n".join(LINES[_job_start("ios") : _job_start("web")])
        self.assertIn("name: ${{ inputs.app-artifact }}-ios-device", ios)
        self.assertNotIn("name: ${{ inputs.app-artifact }}-ios\n", ios)
        self.assertNotIn("- name: Build\n", ios)


if __name__ == "__main__":
    unittest.main()
