"""Tests for cd_app. Run: python3 -m unittest scripts/test_cd_app.py"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cd_app  # noqa: E402

SCRIPT = Path(__file__).resolve().parent / "cd_app.py"

EAS = {
    "cli": {"appVersionSource": "remote"},
    "build": {
        "develop": {
            "distribution": "internal",
            "channel": "develop",
            "autoIncrement": True,
            "android": {"buildType": "apk"},
        },
        "develop-apk": {"extends": "develop"},
        "e2e-develop": {
            "extends": "develop",
            "android": {"buildType": "apk"},
            "ios": {"simulator": True},
        },
        "master": {"distribution": "store", "channel": "master", "autoIncrement": True},
        "master-apk": {
            "extends": "master",
            "autoIncrement": False,
            "android": {"buildType": "apk"},
        },
        "e2e-master": {
            "extends": "master",
            "distribution": "internal",
            "android": {"buildType": "apk"},
            "ios": {"simulator": True},
        },
    },
    "submit": {
        "master": {"android": {"serviceAccountKeyPath": "./play-service-account.json"}}
    },
}


# EAS plus an installable master-internal: iOS e2e needs an IPA an iPhone can install,
# and master is store-signed (INF-2540 D8).
EAS_INTERNAL = json.loads(json.dumps(EAS))
EAS_INTERNAL["build"]["master-internal"] = {
    "extends": "master",
    "distribution": "internal",
    "android": {"buildType": "apk"},
}


def cfg(**kw):
    base = dict(
        environment="develop",
        message="1.4.0+0123456",
        platforms=["android", "ios"],
        app=True,
        e2e=False,
        e2e_platforms=["android", "ios"],
        store_submit=False,
        firebase_groups="",
        sideload_apk=False,
        out="/out",
        asc_key=False,
        firebase_app_ids={"android": "1:111:android:aa", "ios": "1:111:ios:bb"},
    )
    base.update(kw)
    return cd_app.Config(**base)


def names(steps):
    return [s.name for s in steps]


class ProfileTest(unittest.TestCase):
    def test_extends_merges_platform_keys(self):
        p = cd_app.resolve_profile(EAS, "e2e-master")
        self.assertEqual(p["channel"], "master")
        self.assertEqual(p["distribution"], "internal")
        self.assertEqual(p["android"], {"buildType": "apk"})
        self.assertNotIn("extends", p)

    def test_missing_profile_fails(self):
        with self.assertRaisesRegex(
            cd_app.AppError, "eas.json has no build profile e2e-staging"
        ):
            cd_app.resolve_profile(EAS, "e2e-staging")

    def test_extends_cycle_fails(self):
        with self.assertRaisesRegex(cd_app.AppError, "extends cycle"):
            cd_app.resolve_profile(
                {"build": {"a": {"extends": "b"}, "b": {"extends": "a"}}}, "a"
            )

    def test_artifact_ext(self):
        self.assertEqual(
            cd_app.artifact_ext(cd_app.resolve_profile(EAS, "develop"), "android"),
            "apk",
        )
        self.assertEqual(
            cd_app.artifact_ext(cd_app.resolve_profile(EAS, "master"), "android"), "aab"
        )
        self.assertEqual(
            cd_app.artifact_ext(cd_app.resolve_profile(EAS, "master"), "ios"), "ipa"
        )
        self.assertEqual(
            cd_app.artifact_ext(cd_app.resolve_profile(EAS, "e2e-develop"), "ios"),
            "tar.gz",
        )

    def test_submit_key_path(self):
        self.assertEqual(
            cd_app.submit_key_path(EAS, "master"), "./play-service-account.json"
        )
        self.assertEqual(cd_app.submit_key_path(EAS, "develop"), "")


class OrderTest(unittest.TestCase):
    def test_platform_order(self):
        self.assertEqual(
            cd_app.platform_order(["ios", "android"], ["android"], True),
            ["ios", "android"],
        )
        self.assertEqual(
            cd_app.platform_order(["android"], ["android", "ios", "web"], True),
            ["android", "ios"],
        )
        self.assertEqual(
            cd_app.platform_order(["android"], ["ios"], False), ["android"]
        )


class PlanTest(unittest.TestCase):
    def test_develop_publishes_the_ota_then_builds(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android")
        self.assertEqual(names(steps), ["ota", "build develop"])
        self.assertEqual(
            steps[0].argv,
            [
                "doppler",
                "run",
                "--",
                "eas",
                "update",
                "--channel",
                "develop",
                "--environment",
                "preview",
                "--platform",
                "android",
                "--message",
                "1.4.0+0123456",
                "--non-interactive",
            ],
        )
        self.assertEqual(
            steps[1].argv,
            [
                "doppler",
                "run",
                "--",
                "eas",
                "build",
                "--local",
                "--platform",
                "android",
                "--profile",
                "develop",
                "--non-interactive",
                "--output",
                "/out/android/develop.apk",
            ],
        )

    def test_every_release_publishes_the_ota_before_any_build(self):
        """INF-2403: no lookup decides it; the fingerprint runtime version keeps an update
        to matching installs."""
        cases = [
            cfg(),
            cfg(environment="master", message="v1.4.0", store_submit=True),
            cfg(firebase_groups="testers", sideload_apk=True, e2e=True),
        ]
        for c in cases:
            for platform in ("android", "ios"):
                with self.subTest(env=c.environment, platform=platform):
                    n = names(cd_app.plan_platform(c, EAS, platform))
                    self.assertEqual(n[0], "ota")
                    self.assertEqual(n.count("ota"), 1)

    def test_no_step_uploads_or_looks_up_builds(self):
        cases = [
            cfg(),
            cfg(e2e=True, environment="master", message="v1.4.0"),
            cfg(firebase_groups="develop", sideload_apk=True, e2e=True),
            cfg(app=False, e2e=True),
        ]
        for c in cases:
            for platform in ("android", "ios"):
                with self.subTest(env=c.environment, platform=platform, app=c.app):
                    for s in cd_app.plan_platform(c, EAS_INTERNAL, platform):
                        argv = " ".join(s.argv or [])
                        self.assertNotIn("eas upload", argv)
                        self.assertNotIn("build:list", argv)
                        self.assertNotIn("fingerprint:generate", argv)
                        self.assertNotIn("curl", argv)

    def test_develop_distributes_to_firebase(self):
        steps = cd_app.plan_platform(cfg(firebase_groups="testers"), EAS, "ios")
        self.assertEqual(names(steps), ["ota", "build develop", "firebase develop"])
        fb = steps[2]
        self.assertEqual(
            fb.argv[:8],
            [
                "env",
                "npm_config_cache=/out/ios/npm-cache",
                "npx",
                "--yes",
                "firebase-tools@15.8.0",
                "appdistribution:distribute",
                "/out/ios/develop.ipa",
                "--app",
            ],
        )
        self.assertEqual(
            fb.argv[8:12], ["1:111:ios:bb", "--groups", "testers", "--release-notes"]
        )

    def test_ios_internal_build_refreshes_ad_hoc_profile_with_an_asc_key(self):
        steps = cd_app.plan_platform(cfg(asc_key=True), EAS, "ios")
        self.assertIn("--refresh-ad-hoc-provisioning-profile", steps[1].argv)
        steps = cd_app.plan_platform(
            cfg(asc_key=True, environment="master"), EAS, "ios"
        )
        self.assertNotIn("--refresh-ad-hoc-provisioning-profile", steps[1].argv)

    def test_sideload_apk_builds_the_apk_profile(self):
        steps = cd_app.plan_platform(cfg(sideload_apk=True), EAS, "android")
        self.assertEqual(names(steps), ["ota", "build develop", "build develop-apk"])
        self.assertEqual(steps[2].argv[-1], "/out/android/develop-apk.apk")
        steps = cd_app.plan_platform(cfg(sideload_apk=True), EAS, "ios")
        self.assertEqual(names(steps), ["ota", "build develop"])

    def test_master_submits_both_stores_and_sends_installable_builds_to_firebase(self):
        c = cfg(
            environment="master",
            message="v1.4.0",
            store_submit=True,
            firebase_groups="qa",
            sideload_apk=True,
        )
        steps = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(
            names(steps),
            [
                "ota",
                "build master",
                "build master-apk",
                "firebase master-apk",
                "submit",
                "store notes",
            ],
        )
        self.assertEqual(
            steps[0].argv[5:9], ["--channel", "master", "--environment", "production"]
        )
        self.assertEqual(
            steps[4].argv,
            [
                "eas",
                "submit",
                "--platform",
                "android",
                "--profile",
                "master",
                "--path",
                "/out/android/master.aab",
                "--non-interactive",
            ],
        )
        steps = cd_app.plan_platform(c, EAS, "ios")
        self.assertEqual(
            names(steps), ["ota", "build master", "note", "submit", "store notes"]
        )
        self.assertIn("store-signed", steps[2].note)

    def test_store_notes_follow_submit_on_master_and_only_warn(self):
        """INF-2538: What's new comes after eas submit; develop has neither."""
        c = cfg(environment="master", message="v1.4.0", store_submit=True)
        for platform in ("android", "ios"):
            steps = cd_app.plan_platform(c, EAS, platform)
            self.assertEqual(names(steps)[-2:], ["submit", "store notes"])
            notes = steps[-1]
            self.assertFalse(notes.fatal)
            self.assertEqual(notes.phase, "publish")
            self.assertTrue(notes.argv[1].endswith("/store_notes.py"))
            self.assertEqual(
                notes.argv[2:],
                [platform, "--environment", "master", "--eas-json", "eas.json"],
            )
        steps = cd_app.plan_platform(cfg(store_submit=True), EAS, "android")
        self.assertNotIn("store notes", names(steps))

    def test_master_android_aab_still_sends_an_apk_to_firebase(self):
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        steps = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(
            names(steps),
            ["ota", "build master", "build master-apk", "firebase master-apk"],
        )
        self.assertEqual(steps[3].argv[6], "/out/android/master-apk.apk")

    def test_master_internal_profile_is_preferred_over_apk(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
            "android": {"buildType": "apk"},
        }
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        steps = cd_app.plan_platform(c, eas, "android")
        self.assertEqual(
            names(steps),
            [
                "ota",
                "build master",
                "build master-internal",
                "firebase master-internal",
            ],
        )
        self.assertEqual(steps[3].argv[6], "/out/android/master-internal.apk")

    def test_master_ios_store_build_sends_the_internal_ipa_to_firebase(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
            "android": {"buildType": "apk"},
        }
        c = cfg(
            environment="master",
            message="v1.4.0",
            store_submit=True,
            firebase_groups="qa",
            asc_key=True,
        )
        steps = cd_app.plan_platform(c, eas, "ios")
        self.assertEqual(
            names(steps),
            [
                "ota",
                "build master",
                "build master-internal",
                "firebase master-internal",
                "submit asc key",
                "submit",
                "store notes",
            ],
        )
        self.assertNotIn("--refresh-ad-hoc-provisioning-profile", steps[1].argv)
        self.assertIn("--refresh-ad-hoc-provisioning-profile", steps[2].argv)
        self.assertEqual(steps[3].argv[6], "/out/ios/master-internal.ipa")
        self.assertEqual(steps[5].argv[-2], "/out/ios/master.ipa")

    def test_master_ios_without_firebase_builds_no_internal_ipa(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
        }
        c = cfg(environment="master", message="v1.4.0", store_submit=True)
        steps = cd_app.plan_platform(c, eas, "ios")
        self.assertEqual(names(steps), ["ota", "build master", "submit", "store notes"])

    def test_internal_profile_must_build_an_apk(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {"extends": "master"}
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        with self.assertRaisesRegex(cd_app.AppError, "master-internal must set"):
            cd_app.plan_platform(c, eas, "android")

    def test_master_android_aab_without_firebase_builds_no_apk(self):
        c = cfg(environment="master", message="v1.4.0")
        steps = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(names(steps), ["ota", "build master"])

    def test_store_submit_on_develop_is_ignored(self):
        steps = cd_app.plan_platform(cfg(store_submit=True), EAS, "android")
        self.assertEqual(names(steps), ["ota", "build develop", "note"])
        self.assertIn("store_submit applies to master only", steps[2].note)

    def test_firebase_without_app_id_is_a_note(self):
        c = cfg(firebase_groups="testers", firebase_app_ids={"android": "", "ios": ""})
        steps = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(names(steps), ["ota", "build develop", "note"])
        self.assertIn("FIREBASE_APP_ID_ANDROID", steps[2].note)

    def test_e2e_without_a_run_apk_builds_the_test_build(self):
        steps = cd_app.plan_platform(
            cfg(e2e=True, environment="master", message="v1.4.0"), EAS, "android"
        )
        self.assertEqual(names(steps), ["ota", "build master", "build e2e-master"])
        self.assertEqual(
            steps[2].argv[-5:],
            [
                "--profile",
                "e2e-master",
                "--non-interactive",
                "--output",
                "/out/android/e2e/app.apk",
            ],
        )

    def test_e2e_reuses_main_apk_built_this_run(self):
        steps = cd_app.plan_platform(cfg(e2e=True), EAS, "android")
        self.assertEqual(names(steps), ["ota", "build develop", "copy develop for e2e"])
        self.assertEqual(
            steps[-1].argv,
            ["cp", "/out/android/develop.apk", "/out/android/e2e/app.apk"],
        )
        self.assertEqual(steps[-1].output, "/out/android/e2e/app.apk")

    def test_e2e_reuses_sideload_apk(self):
        c = cfg(e2e=True, environment="master", message="v1.4.0", sideload_apk=True)
        steps = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(
            names(steps),
            ["ota", "build master", "build master-apk", "copy master-apk for e2e"],
        )
        self.assertEqual(
            steps[-1].argv,
            ["cp", "/out/android/master-apk.apk", "/out/android/e2e/app.apk"],
        )

    def test_e2e_without_release_builds_the_test_build(self):
        steps = cd_app.plan_platform(cfg(app=False, e2e=True), EAS, "android")
        self.assertEqual(names(steps), ["build e2e-develop"])

    def test_e2e_ios_reuses_an_installable_release_ipa(self):
        # INF-2540 D3: no simulator build; develop is internal, so its IPA installs.
        steps = cd_app.plan_platform(cfg(e2e=True, sideload_apk=True), EAS, "ios")
        self.assertEqual(names(steps), ["ota", "build develop", "copy ipa for e2e"])
        self.assertEqual(
            steps[-1].argv, ["cp", "/out/ios/develop.ipa", steps[-1].output]
        )
        self.assertEqual(steps[-1].output, "/out/ios/e2e-device/app.ipa")

    def test_e2e_ios_gets_the_firebase_ipa_for_a_phone(self):
        c = cfg(e2e=True, firebase_groups="qa")
        steps = cd_app.plan_platform(c, EAS, "ios")
        self.assertEqual(
            names(steps),
            ["ota", "build develop", "firebase develop", "copy ipa for e2e"],
        )
        self.assertEqual(
            steps[-1].argv, ["cp", "/out/ios/develop.ipa", steps[-1].output]
        )

    def test_e2e_master_ios_gets_the_internal_ipa_for_a_phone(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
        }
        c = cfg(environment="master", message="v1.4.0", e2e=True, firebase_groups="qa")
        steps = cd_app.plan_platform(c, eas, "ios")
        self.assertEqual(names(steps).count("build master-internal"), 1)
        self.assertEqual(steps[-1].name, "copy ipa for e2e")
        self.assertEqual(steps[-1].argv[1], "/out/ios/master-internal.ipa")

    def test_e2e_master_ios_without_firebase_builds_the_internal_ipa(self):
        # INF-2540 D8: e2e alone is reason enough to build <env>-internal.
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
        }
        c = cfg(environment="master", message="v1.4.0", e2e=True)
        steps = cd_app.plan_platform(c, eas, "ios")
        self.assertEqual(
            names(steps),
            ["ota", "build master", "build master-internal", "copy ipa for e2e"],
        )
        self.assertEqual(steps[-1].argv[1], "/out/ios/master-internal.ipa")

    def test_e2e_ios_without_an_installable_profile_fails(self):
        c = cfg(environment="master", message="v1.4.0", e2e=True)
        with self.assertRaisesRegex(
            cd_app.AppError, "no installable master-internal profile"
        ):
            cd_app.plan_platform(c, EAS, "ios")

    def test_e2e_ios_ignores_a_simulator_internal_profile(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
            "ios": {"simulator": True},
        }
        c = cfg(environment="master", message="v1.4.0", e2e=True)
        with self.assertRaises(cd_app.AppError):
            cd_app.plan_platform(c, eas, "ios")

    def test_e2e_ios_does_not_build_or_publish_in_the_publish_phase(self):
        c = cfg(e2e=True, phase="publish")
        self.assertNotIn("copy ipa for e2e", names(cd_app.plan_platform(c, EAS, "ios")))

    def test_platform_only_in_e2e_gets_only_the_test_build(self):
        steps = cd_app.plan_platform(cfg(platforms=["android"], e2e=True), EAS, "ios")
        self.assertEqual(names(steps), ["build develop", "copy ipa for e2e"])
        self.assertEqual(steps[0].output, "/out/ios/develop.ipa")

    def test_missing_e2e_profile_fails(self):
        eas = {"build": {"develop": {}}}
        with self.assertRaisesRegex(
            cd_app.AppError, "eas.json has no build profile e2e-develop"
        ):
            cd_app.plan_platform(cfg(e2e=True), eas, "android")

    def test_run_apk_needs_no_e2e_profile(self):
        eas = {"build": {"develop": {"android": {"buildType": "apk"}}}}
        steps = cd_app.plan_platform(cfg(e2e=True), eas, "android")
        self.assertEqual(names(steps), ["ota", "build develop", "copy develop for e2e"])
        self.assertEqual(steps[-1].output, "/out/android/e2e/app.apk")


class DryRunTest(unittest.TestCase):
    """The CLI in --dry-run prints the plan and runs nothing."""

    def run_cli(self, *extra):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "run",
                    "--dry-run",
                    "--environment",
                    "develop",
                    "--message",
                    "1.4.0+0123456",
                    "--platforms",
                    "android",
                    "--e2e",
                    "true",
                    "--e2e-platforms",
                    "android",
                    "--firebase-groups",
                    "testers",
                    "--out",
                    str(root / "out"),
                    *extra,
                ],
                cwd=root,
                capture_output=True,
                text=True,
                env={
                    "PATH": "/nonexistent",
                    "FIREBASE_APP_ID_ANDROID": "1:111:android:aa",
                },
            )
            self.assertFalse(
                (root / "out").exists() and any((root / "out").rglob("*.apk"))
            )
            return r

    def test_prints_the_ota_then_the_build(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[dry run] doppler run -- eas update --channel develop", r.stdout)
        self.assertLess(
            r.stdout.index("eas update"), r.stdout.index("eas build --local")
        )
        self.assertIn("[dry run] cp ", r.stdout)
        for absent in ("eas upload", "build:list", "fingerprint:generate", "curl"):
            self.assertNotIn(absent, r.stdout)

    def test_eas_upload_flag_still_parses(self):
        """aramiclaw, starlog and giveandtake still pass eas_upload: false."""
        r = self.run_cli("--eas-upload", "false")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("eas update", r.stdout)


class FailureTest(unittest.TestCase):
    def test_a_failing_platform_fails_after_the_other_finishes(self):
        calls = []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "build develop" and len(calls) == 2 else 0

        failed = cd_app.run_platforms(
            cfg(),
            EAS,
            ["android", "ios"],
            runner=runner,
            log=lambda *_: None,
        )
        self.assertEqual(failed, ["android"])
        self.assertEqual(calls, ["ota", "build develop", "ota", "build develop"])

    def run_android(self, runner, logs, pauses, c=None):
        return cd_app.run_platforms(
            c or cfg(),
            EAS,
            ["android"],
            runner=runner,
            log=logs.append,
            pause=pauses.append,
        )

    def test_a_failed_firebase_distribute_is_retried(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return (
                1
                if step.name == "firebase develop"
                and calls.count("firebase develop") == 1
                else 0
            )

        c = cfg(firebase_groups="testers")
        self.assertEqual(self.run_android(runner, logs, pauses, c), [])
        self.assertEqual(
            calls, ["ota", "build develop", "firebase develop", "firebase develop"]
        )
        self.assertEqual(pauses, [cd_app.RETRY_PAUSE_SECONDS])
        self.assertTrue(
            any("firebase develop failed (exit 1), retrying" in line for line in logs)
        )

    def test_retries_are_bounded(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "firebase develop" else 0

        failed = self.run_android(runner, logs, pauses, cfg(firebase_groups="testers"))
        self.assertEqual(failed, ["android"])
        self.assertEqual(calls.count("firebase develop"), 1 + cd_app.NETWORK_RETRIES)

    def test_a_failed_build_is_not_retried(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "build develop" else 0

        self.assertEqual(self.run_android(runner, logs, pauses), ["android"])
        self.assertEqual(calls, ["ota", "build develop"])
        self.assertEqual(pauses, [])

    def test_only_the_ota_and_firebase_retry(self):
        c = cfg(
            environment="master",
            store_submit=True,
            firebase_groups="qa",
            sideload_apk=True,
        )
        steps = cd_app.plan_platform(c, EAS, "android")
        retried = {s.name for s in steps if s.retries}
        self.assertEqual(retried, {"ota", "firebase master-apk"})

    def test_a_failed_ota_is_retried(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "ota" and calls.count("ota") == 1 else 0

        self.assertEqual(self.run_android(runner, logs, pauses), [])
        self.assertEqual(calls, ["ota", "ota", "build develop"])
        self.assertEqual(pauses, [cd_app.RETRY_PAUSE_SECONDS])

    def test_an_ota_that_keeps_failing_only_warns_and_the_build_goes_on(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "ota" else 0

        c = cfg(firebase_groups="testers")
        self.assertEqual(self.run_android(runner, logs, pauses, c), [])
        self.assertEqual(calls.count("ota"), 1 + cd_app.NETWORK_RETRIES)
        self.assertEqual(calls[-2:], ["build develop", "firebase develop"])
        self.assertTrue(any("ota failed (exit 1); continuing" in line for line in logs))


class ModesTest(unittest.TestCase):
    """The app job's `modes` output carries each release platform's mode."""

    def test_every_release_platform_is_ota_and_build(self):
        modes = {}
        cd_app.run_platforms(
            cfg(),
            EAS,
            ["android", "ios"],
            runner=lambda step: 0,
            log=lambda *_: None,
            modes=modes,
        )
        self.assertEqual(modes, {"android": "OTA + build", "ios": "OTA + build"})

    def test_e2e_only_platforms_have_no_mode(self):
        modes = {}
        cd_app.run_platforms(
            cfg(platforms=["android"], e2e=True),
            EAS,
            ["android", "ios"],
            runner=lambda step: 0,
            log=lambda *_: None,
            modes=modes,
        )
        self.assertEqual(modes, {"android": "OTA + build"})

    def test_format_modes(self):
        self.assertEqual(
            cd_app.format_modes({"android": "OTA + build", "ios": "OTA + build"}),
            "android=OTA + build,ios=OTA + build",
        )
        self.assertEqual(cd_app.format_modes({}), "")

    def test_cli_writes_modes_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            out = root / "gh_output"
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "run",
                    "--dry-run",
                    "--environment",
                    "develop",
                    "--message",
                    "m",
                    "--platforms",
                    "android",
                    "--out",
                    str(root / "out"),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                env={"PATH": "/nonexistent", "GITHUB_OUTPUT": str(out)},
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("modes=android=OTA + build\n", out.read_text())


class FreshTmpdirTest(unittest.TestCase):
    """INF-2236: Metro's cache lives in os.tmpdir() and ignores EXPO_PUBLIC_* values, so each
    local build gets its own empty TMPDIR; otherwise a master build reuses develop's bundle."""

    def test_every_local_build_has_its_own_tmpdir(self):
        c = cfg(
            e2e=True, environment="master", message="v1.4.0", firebase_groups="master"
        )
        for platform in ("android", "ios"):
            builds = [
                s
                for s in cd_app.plan_platform(c, EAS_INTERNAL, platform)
                if s.name.startswith("build ")
            ]
            self.assertTrue(builds)
            dirs = [s.tmpdir for s in builds]
            self.assertTrue(all(dirs), dirs)
            self.assertEqual(len(set(dirs)), len(dirs))
            for s in builds:
                self.assertEqual(Path(s.tmpdir).parent, Path(s.output).parent)

    def test_runner_empties_the_tmpdir_and_passes_it(self):
        with tempfile.TemporaryDirectory() as root:
            tmp = Path(root) / "tmp-master"
            tmp.mkdir()
            (tmp / "metro-cache").mkdir()
            (tmp / "metro-cache" / "stale").write_text("develop")
            out = Path(root) / "seen"
            step = cd_app.Step(
                "build master",
                [
                    sys.executable,
                    "-c",
                    (
                        "import os,sys,tempfile;"
                        "open(sys.argv[1],'w').write(tempfile.gettempdir()+'|'+str(os.listdir(tempfile.gettempdir())))"
                    ),
                    str(out),
                ],
                tmpdir=str(tmp),
            )
            self.assertEqual(cd_app.real_runner(step), 0)
            seen_dir, listing = out.read_text().split("|")
            self.assertEqual(Path(seen_dir).resolve(), tmp.resolve())
            self.assertEqual(listing, "[]")

    def test_other_steps_keep_the_environment(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android")
        self.assertTrue(
            all(not s.tmpdir for s in steps if not s.name.startswith("build "))
        )


class XcodeArchiveCleanupTest(unittest.TestCase):
    """INF-2443: `eas build --local` on iOS leaves an .xcarchive in Xcode's Archives folder;
    90 of them (20 GiB) filled the Studio's disk. Each iOS device build deletes the archives
    it made once it exits (the Sentry dSYM upload runs inside the build)."""

    def make_archive(self, root, day, name):
        a = Path(root) / day / f"{name}.xcarchive"
        (a / "Products").mkdir(parents=True)
        (a / "Info.plist").write_text("x")
        return a

    def run_step(self, root, code):
        script = (
            "import pathlib,sys;"
            "a=pathlib.Path(sys.argv[1])/'2026-12-16'/'App 16-12-2026, 10.00.xcarchive';"
            "(a/'dSYMs').mkdir(parents=True);"
            f"sys.exit({code})"
        )
        step = cd_app.Step(
            "build master", [sys.executable, "-c", script, root], clean_archives=True
        )
        with mock.patch.object(cd_app, "XCODE_ARCHIVES", Path(root)):
            return cd_app.real_runner(step)

    def test_only_ios_device_builds_clean_archives(self):
        c = cfg(
            e2e=True, environment="master", message="v1.4.0", firebase_groups="master"
        )
        for platform in ("android", "ios"):
            for s in cd_app.plan_platform(c, EAS_INTERNAL, platform):
                if not s.name.startswith("build "):
                    self.assertFalse(s.clean_archives, s.name)
                    continue
                expected = platform == "ios" and s.output.endswith(".ipa")
                self.assertEqual(s.clean_archives, expected, (platform, s.name))
        ios = [
            s
            for s in cd_app.plan_platform(c, EAS_INTERNAL, "ios")
            if s.name.startswith("build ") and s.output.endswith(".ipa")
        ]
        self.assertTrue(ios)

    def test_runner_deletes_the_archives_the_build_made(self):
        with tempfile.TemporaryDirectory() as root:
            old = self.make_archive(root, "2026-12-01", "Other 01-12-2026, 09.00")
            self.assertEqual(self.run_step(root, 0), 0)
            self.assertTrue(old.exists())
            self.assertFalse((Path(root) / "2026-12-16").exists())

    def test_runner_deletes_them_when_the_build_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(self.run_step(root, 3), 3)
            self.assertFalse((Path(root) / "2026-12-16").exists())

    def test_runner_copes_without_an_archives_folder(self):
        with tempfile.TemporaryDirectory() as root:
            missing = str(Path(root) / "none")
            self.assertEqual(self.run_step(missing, 0), 0)
            self.assertFalse((Path(missing) / "2026-12-16").exists())


class VersionFloorTest(unittest.TestCase):
    def ensure(self, remote, version="1.5.0", reread=None):
        """Runs the guard; returns (result, values passed to set_remote). `reread` is the
        counter after the set (default: the set value took)."""
        state = {"value": remote}
        calls = []

        def set_remote(v):
            calls.append(v)
            state["value"] = v if reread is None else reread

        result = cd_app.ensure_android_version_floor(
            cfg(), EAS, "master", version, lambda: state["value"], set_remote
        )
        return result, calls

    def test_version_floor(self):
        self.assertEqual(cd_app.version_floor("1.5.0"), 1_005_000)
        self.assertEqual(cd_app.version_floor("2.0.3"), 2_000_000)
        self.assertEqual(cd_app.version_floor("1.4.12"), 1_004_000)

    def test_version_floor_rejects_a_non_version(self):
        with self.assertRaises(cd_app.AppError):
            cd_app.version_floor("next")

    def test_raises_counter_below_floor(self):
        result, calls = self.ensure(1_004_007)
        self.assertEqual(calls, [1_005_000])
        self.assertEqual(result, 1_005_000)

    def test_leaves_counter_at_or_above_floor(self):
        result, calls = self.ensure(1_005_002)
        self.assertEqual(calls, [])
        self.assertIsNone(result)

    def test_leaves_counter_exactly_at_floor(self):
        self.assertEqual(self.ensure(1_005_000)[1], [])

    def test_fails_when_still_below_floor(self):
        with self.assertRaisesRegex(
            cd_app.AppError, "eas build:version:set -p android -e master"
        ):
            self.ensure(1_004_007, reread=1_004_007)

    def test_failure_names_the_floor(self):
        with self.assertRaisesRegex(cd_app.AppError, "1005000"):
            self.ensure(1_004_007, reread=1_004_007)


class VersionFloorRunTest(unittest.TestCase):
    def run_it(self, floor, platforms=("ios", "android"), c=None):
        log, order = [], []

        def runner(step):
            order.append(step.name)
            return 0

        def floor_fn():
            order.append("floor")
            floor()

        failed = cd_app.run_platforms(
            c or cfg(environment="master", platforms=list(platforms)),
            EAS,
            list(platforms),
            runner,
            log.append,
            android_floor=floor_fn,
        )
        return failed, order, log

    def test_floor_runs_once_before_the_first_android_build(self):
        failed, order, _ = self.run_it(lambda: None)
        self.assertEqual(failed, [])
        self.assertEqual(order.count("floor"), 1)
        # iOS goes first in this run: its build comes before the floor, Android's after it
        builds = [i for i, n in enumerate(order) if n == "build master"]
        self.assertEqual(len(builds), 2)
        self.assertLess(builds[0], order.index("floor"))
        self.assertLess(order.index("floor"), builds[1])

    def test_floor_failure_fails_android_without_building(self):
        def boom():
            raise cd_app.AppError("floor not applied")

        failed, order, log = self.run_it(boom, platforms=("android",))
        self.assertEqual(failed, ["android"])
        self.assertNotIn("build master", order)
        self.assertTrue(any("floor not applied" in line for line in log))

    def test_no_floor_without_an_android_release(self):
        _, order, _ = self.run_it(lambda: None, platforms=("ios",))
        self.assertNotIn("floor", order)

    def test_floor_off_by_default(self):
        failed = cd_app.run_platforms(
            cfg(environment="master", platforms=["android"]),
            EAS,
            ["android"],
            lambda s: 0,
            lambda line: None,
        )
        self.assertEqual(failed, [])


class VersionFloorDryRunTest(unittest.TestCase):
    def test_dry_run_prints_floor_steps_before_the_build(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            eas = root / "eas.json"
            eas.write_text(json.dumps(EAS))
            bin_dir = root / "bin"
            bin_dir.mkdir()
            fake_npx = bin_dir / "npx"
            fake_npx.write_text(
                "#!/bin/sh\n"
                'echo \'{"version":"1.5.0","extra":{"eas":{"projectId":"pid"}},'
                '"android":{"package":"so.arami.app"}}\'\n'
            )
            fake_npx.chmod(0o755)
            env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
            env.pop("EXPO_TOKEN", None)
            out = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "run",
                    "--environment",
                    "master",
                    "--message",
                    "t",
                    "--platforms",
                    "android",
                    "--android-version-floor",
                    "true",
                    "--dry-run",
                    "--eas-json",
                    str(eas),
                ],
                capture_output=True,
                check=False,
                text=True,
                cwd=root,
                env=env,
            )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        text = out.stdout
        self.assertIn("versionCode floor 1005000", text)
        self.assertIn("eas build:version:get -p android -e master", text)
        self.assertIn("eas build:version:set -p android -e master", text)
        self.assertIn("appId pid, so.arami.app, storeVersion 1.5.0", text)
        self.assertLess(
            text.index("build:version:get"), text.index("eas build --local")
        )


EXPO_CONFIG = json.dumps(
    {
        "version": "1.5.0",
        "extra": {"eas": {"projectId": "pid"}},
        "android": {"package": "so.arami.app"},
    }
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


class VersionFloorLivePathTest(unittest.TestCase):
    """The non-dry path of make_android_floor with subprocess.run and urlopen mocked."""

    def run_floor(self, counters, answer=None, eas_code=0, urlopen_error=None):
        """counters: successive versionCode values eas build:version:get prints."""
        gets = list(counters)
        requests = []

        def fake_run(argv, **kw):
            if argv[0] == "npx":
                return subprocess.CompletedProcess(argv, 0, stdout=EXPO_CONFIG)
            if eas_code:
                raise subprocess.CalledProcessError(eas_code, argv)
            value = gets.pop(0)
            out = "{}" if value is None else json.dumps({"versionCode": value})
            return subprocess.CompletedProcess(argv, 0, stdout=out)

        def fake_urlopen(req, timeout=None):
            requests.append(req)
            if urlopen_error:
                raise urlopen_error
            return FakeResponse(answer or {"data": {}})

        env = {"EXPO_TOKEN": "tok-123"}
        with (
            mock.patch.dict(os.environ, env),
            mock.patch.object(cd_app.subprocess, "run", fake_run),
            mock.patch.object(cd_app.urllib.request, "urlopen", fake_urlopen),
            mock.patch("sys.stdout"),
        ):
            cd_app.make_android_floor(cfg(environment="master"), EAS, False)()
        return requests

    def test_sends_a_named_user_agent(self):
        # Expo's Cloudflare front answers Python-urllib's default agent with HTTP 403
        # (error 1010), so the floor step never reached the API (INF-2085).
        req = self.run_floor(["1004007", 1_005_000])[0]
        agent = req.get_header("User-agent") or ""
        self.assertTrue(agent.startswith("arami-works-cd/"), agent)

    def test_sets_the_floor_with_the_mutation_and_bearer_token(self):
        reqs = self.run_floor(["1004007", 1_005_000])
        self.assertEqual(len(reqs), 1)
        req = reqs[0]
        self.assertEqual(req.full_url, "https://api.expo.dev/graphql")
        self.assertEqual(req.get_header("Authorization"), "Bearer tok-123")
        body = json.loads(req.data)
        self.assertIn(
            "createAppVersion(appVersionInput: $appVersionInput)", body["query"]
        )
        self.assertIn("mutation CreateAppVersionMutation", body["query"])
        self.assertEqual(
            body["variables"]["appVersionInput"],
            {
                "appId": "pid",
                "platform": "ANDROID",
                "applicationIdentifier": "so.arami.app",
                "storeVersion": "1.5.0",
                "buildVersion": "1005000",
            },
        )

    def test_versioncode_is_parsed_from_the_json_output(self):
        # "1005002" (a string) and 1005002 (an int) both parse; at or above the floor: no POST
        self.assertEqual(self.run_floor([1_005_002]), [])
        self.assertEqual(self.run_floor(["1005002"]), [])

    def test_a_new_app_without_a_counter_gets_the_floor(self):
        # A new app's `eas build:version:get` prints `{}`: no counter yet, so set the floor.
        reqs = self.run_floor([None, 1_005_000])
        self.assertEqual(len(reqs), 1)
        body = json.loads(reqs[0].data)
        self.assertEqual(
            body["variables"]["appVersionInput"]["buildVersion"], "1005000"
        )

    def test_graphql_errors_are_an_app_error(self):
        with self.assertRaisesRegex(cd_app.AppError, "rejected.*boom"):
            self.run_floor([1_004_000], answer={"errors": [{"message": "boom"}]})

    def test_non_object_answer_is_an_app_error(self):
        for answer in ([{"errors": []}], "ok", 7):
            with self.subTest(answer=answer):
                with self.assertRaisesRegex(cd_app.AppError, "not a JSON object"):
                    self.run_floor([1_004_000], answer=answer)

    def test_http_error_is_an_app_error_without_the_token(self):
        err = urllib.error.HTTPError("u", 401, "Unauthorized", {}, io.BytesIO(b""))
        with self.assertRaises(cd_app.AppError) as ctx:
            self.run_floor([1_004_000], urlopen_error=err)
        self.assertIn("HTTP 401", str(ctx.exception))
        self.assertIn("eas build:version:set -p android -e master", str(ctx.exception))
        self.assertNotIn("tok-123", str(ctx.exception))

    def test_network_error_is_an_app_error(self):
        err = urllib.error.URLError("no route")
        with self.assertRaisesRegex(cd_app.AppError, "GraphQL call failed"):
            self.run_floor([1_004_000], urlopen_error=err)

    def test_eas_non_zero_exit_is_an_app_error(self):
        with self.assertRaisesRegex(cd_app.AppError, "exited 1.*build:version:set"):
            self.run_floor([], eas_code=1)

    def test_floor_failure_fails_android_only(self):
        def boom():
            raise cd_app.AppError("floor failed")

        log, order = [], []

        def runner(step):
            order.append(step.name)
            return 0

        failed = cd_app.run_platforms(
            cfg(environment="master", platforms=["ios", "android"]),
            EAS,
            ["ios", "android"],
            runner,
            log.append,
            android_floor=boom,
        )
        self.assertEqual(failed, ["android"])
        self.assertEqual(order.count("build master"), 1)  # iOS built, Android did not


class SubmitAscKeyTest(unittest.TestCase):
    """INF-2414: eas submit (iOS) reads the ASC key only from the submit profile."""

    def test_ios_submit_fills_the_key_first_when_the_run_has_one(self):
        c = cfg(environment="master", message="v1.4.0", store_submit=True, asc_key=True)
        steps = cd_app.plan_platform(c, EAS, "ios")
        self.assertEqual(names(steps)[-3:], ["submit asc key", "submit", "store notes"])
        argv = steps[-3].argv
        i = argv.index("submit-asc-key")
        self.assertEqual(argv[i : i + 3], ["submit-asc-key", "--environment", "master"])

    def test_no_fill_without_a_key_or_on_android(self):
        c = cfg(environment="master", message="v1.4.0", store_submit=True)
        self.assertNotIn("submit asc key", names(cd_app.plan_platform(c, EAS, "ios")))
        c = cfg(environment="master", message="v1.4.0", store_submit=True, asc_key=True)
        self.assertNotIn(
            "submit asc key", names(cd_app.plan_platform(c, EAS, "android"))
        )

    def test_fill_writes_the_three_fields(self):
        eas = json.loads(json.dumps(EAS))
        status = cd_app.fill_asc_key(eas, "master", "/tmp/k.p8", "KID", "ISS")
        self.assertEqual(status, "filled")
        self.assertEqual(
            eas["submit"]["master"]["ios"],
            {
                "ascApiKeyPath": "/tmp/k.p8",
                "ascApiKeyId": "KID",
                "ascApiKeyIssuerId": "ISS",
            },
        )
        self.assertEqual(
            eas["submit"]["master"]["android"]["serviceAccountKeyPath"],
            "./play-service-account.json",
        )

    def test_fill_keeps_a_key_the_profile_already_names(self):
        eas = {"submit": {"master": {"ios": {"ascAppId": "1", "ascApiKeyId": "OWN"}}}}
        self.assertEqual(cd_app.fill_asc_key(eas, "master", "/k", "KID", "ISS"), "kept")
        self.assertEqual(eas["submit"]["master"]["ios"]["ascApiKeyId"], "OWN")

    def test_fill_needs_a_path_and_key_id(self):
        eas = {"submit": {"master": {"ios": {"ascAppId": "1"}}}}
        self.assertEqual(
            cd_app.fill_asc_key(eas, "master", "", "KID", "ISS"), "missing"
        )
        self.assertEqual(cd_app.fill_asc_key(eas, "master", "/k", "", "ISS"), "missing")
        self.assertEqual(eas, {"submit": {"master": {"ios": {"ascAppId": "1"}}}})

    def test_cli_rewrites_eas_json_from_the_environment(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "eas.json"
            path.write_text(
                json.dumps({"submit": {"master": {"ios": {"ascAppId": "1"}}}})
            )
            env = {
                "EXPO_ASC_API_KEY_PATH": "/k.p8",
                "EXPO_ASC_KEY_ID": "KID",
                "EXPO_ASC_ISSUER_ID": "ISS",
            }
            with (
                mock.patch.dict(os.environ, env),
                mock.patch("sys.stdout", new=io.StringIO()),
            ):
                rc = cd_app.main(
                    [
                        "submit-asc-key",
                        "--environment",
                        "master",
                        "--eas-json",
                        str(path),
                    ]
                )
            self.assertEqual(rc, 0)
            text = path.read_text()
            self.assertTrue(text.endswith("}\n"))
            ios = json.loads(text)["submit"]["master"]["ios"]
            self.assertEqual(ios["ascApiKeyPath"], "/k.p8")
            self.assertEqual(ios["ascAppId"], "1")


class SentryTest(unittest.TestCase):
    """INF-2430: OTA source maps go to Sentry when the app uses it and the token is set."""

    UPLOAD = (
        "doppler",
        "run",
        "--",
        "env",
        "SENTRY_URL=https://sentry.io/",
        "npx",
        "--yes",
        "@sentry/expo-upload-sourcemaps",
        "dist",
    )

    def app_dir(self, deps):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        Path(tmp.name, "package.json").write_text(json.dumps({"dependencies": deps}))
        return tmp.name

    def test_enabled_needs_the_token_and_the_dependency(self):
        with_sentry = self.app_dir({"@sentry/react-native": "~8.39.0"})
        without = self.app_dir({"expo": "~57.0.0"})
        token = {"SENTRY_AUTH_TOKEN": "t"}
        self.assertTrue(cd_app.sentry_enabled(with_sentry, token))
        self.assertFalse(cd_app.sentry_enabled(with_sentry, {}))
        self.assertFalse(cd_app.sentry_enabled(with_sentry, {"SENTRY_AUTH_TOKEN": ""}))
        self.assertFalse(cd_app.sentry_enabled(without, token))

    def test_enabled_is_false_without_a_readable_package_json(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.assertFalse(cd_app.sentry_enabled(tmp.name, {"SENTRY_AUTH_TOKEN": "t"}))
        Path(tmp.name, "package.json").write_text("{not json")
        self.assertFalse(cd_app.sentry_enabled(tmp.name, {"SENTRY_AUTH_TOKEN": "t"}))

    def test_uploads_right_after_each_ota(self):
        steps = cd_app.plan_platform(cfg(sentry=True), EAS, "ios")
        self.assertEqual(names(steps)[:3], ["ota", "sourcemaps", "build develop"])
        upload = steps[1]
        self.assertEqual(upload.argv, list(self.UPLOAD))
        self.assertFalse(upload.fatal)
        self.assertEqual(upload.retries, cd_app.NETWORK_RETRIES)

    def test_a_failed_native_upload_never_fails_the_build(self):
        """The Sentry plugin's Xcode/Gradle upload exits non-zero on failure unless allowed."""
        self.assertEqual(
            cd_app.sentry_build_env(True), {"SENTRY_ALLOW_FAILURE": "true"}
        )

    def test_native_upload_is_off_when_sentry_is_not_set_up(self):
        self.assertEqual(
            cd_app.sentry_build_env(False),
            {"SENTRY_ALLOW_FAILURE": "true", "SENTRY_DISABLE_AUTO_UPLOAD": "true"},
        )

    def test_no_upload_without_sentry(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android")
        self.assertNotIn("sourcemaps", names(steps))

    def test_a_failed_upload_only_warns_and_the_build_goes_on(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "sourcemaps" else 0

        failed = cd_app.run_platforms(
            cfg(sentry=True),
            EAS,
            ["android"],
            runner=runner,
            log=logs.append,
            pause=pauses.append,
        )
        self.assertEqual(failed, [])
        self.assertEqual(
            calls,
            ["ota", "sourcemaps", "sourcemaps", "sourcemaps", "build develop"],
        )


if __name__ == "__main__":
    unittest.main()


class PhaseTest(unittest.TestCase):
    """INF-2455: `build` builds and stages e2e builds, `publish` sends what was built."""

    def test_build_phase_publishes_nothing(self):
        c = cfg(
            phase="build",
            platforms=["ios"],
            e2e=True,
            e2e_platforms=["ios"],
            firebase_groups="testers",
        )
        steps = names(cd_app.plan_platform(c, EAS, "ios"))
        self.assertNotIn("ota", steps)
        self.assertFalse(any(s.startswith("firebase") for s in steps))
        self.assertIn("build develop", steps)
        self.assertNotIn("build e2e-develop", steps)  # no simulator build (INF-2540 D3)
        self.assertIn("copy ipa for e2e", steps)

    def test_publish_phase_builds_nothing(self):
        c = cfg(
            phase="publish",
            platforms=["ios"],
            e2e=True,
            e2e_platforms=["ios"],
            firebase_groups="testers",
        )
        steps = names(cd_app.plan_platform(c, EAS, "ios"))
        self.assertEqual(steps, ["ota", "firebase develop"])

    def test_publish_phase_submits_the_built_store_build(self):
        c = cfg(
            phase="publish",
            environment="master",
            platforms=["android"],
            store_submit=True,
        )
        plan = cd_app.plan_platform(c, EAS, "android")
        self.assertEqual(names(plan), ["ota", "submit", "store notes"])
        self.assertIn("/out/android/master.aab", plan[-2].argv)

    def test_all_phase_keeps_the_old_order(self):
        c = cfg(platforms=["ios"], firebase_groups="testers")
        self.assertEqual(
            names(cd_app.plan_platform(c, EAS, "ios")),
            ["ota", "build develop", "firebase develop"],
        )

    def test_build_job_builds_only_its_own_platform(self):
        # D7: `--platforms ios` with e2e must not build the Android e2e build.
        self.assertEqual(cd_app.platform_order(["ios"], ["ios"], True), ["ios"])

    def test_cli_build_and_publish_subcommands(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            outs = {}
            for cmd in ("build", "publish"):
                r = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        cmd,
                        "--dry-run",
                        "--environment",
                        "develop",
                        "--message",
                        "m",
                        "--platforms",
                        "android",
                        "--e2e",
                        "true",
                        "--out",
                        str(root / "out"),
                    ],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    env={"PATH": "/nonexistent"},
                    check=False,
                )
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                outs[cmd] = r.stdout
            self.assertNotIn("eas update", outs["build"])
            self.assertIn("eas build --local", outs["build"])
            self.assertIn("eas update", outs["publish"])
            self.assertNotIn("eas build --local", outs["publish"])
