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
H = "819ad65ea892500f3dc7cd7d7f070313acff70e6"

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


def build(
    platform="ANDROID",
    status="FINISHED",
    hash_=H,
    url="https://expo.dev/a/b.apk",
    sim=False,
    created="2026-11-01",
):
    return {
        "id": url,
        "platform": platform,
        "status": status,
        "fingerprint": {"hash": hash_},
        "artifacts": {"buildUrl": url},
        "isForIosSimulator": sim,
        "buildProfile": None,
        "createdAt": created,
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


class LookupTest(unittest.TestCase):
    def test_fingerprint_hash_from_json(self):
        self.assertEqual(
            cd_app.fingerprint_hash(json.dumps({"hash": H, "sources": []})), H
        )
        with self.assertRaisesRegex(
            cd_app.AppError, "no hash in fingerprint:generate output"
        ):
            cd_app.fingerprint_hash("{}")

    def test_has_build_needs_a_finished_build_of_this_platform_and_hash(self):
        self.assertTrue(cd_app.has_build([build()], "android", H))
        self.assertFalse(cd_app.has_build([build(status="ERRORED")], "android", H))
        self.assertFalse(cd_app.has_build([build(platform="IOS")], "android", H))
        self.assertFalse(cd_app.has_build([build(hash_="other")], "android", H))
        self.assertFalse(cd_app.has_build([], "android", H))

    def test_e2e_build_is_an_apk_or_a_simulator_build(self):
        aab = build(url="https://expo.dev/a/store.aab")
        apk_old = build(url="https://expo.dev/a/old.apk", created="2026-10-01")
        apk_new = build(url="https://expo.dev/a/new.apk", created="2026-11-02")
        self.assertEqual(
            cd_app.e2e_build_url([aab, apk_old, apk_new], "android", H),
            "https://expo.dev/a/new.apk",
        )
        self.assertIsNone(cd_app.e2e_build_url([aab], "android", H))
        ipa = build(platform="IOS", url="https://expo.dev/a/app.ipa")
        sim = build(platform="IOS", url="https://expo.dev/a/app.tar.gz", sim=True)
        self.assertIsNone(cd_app.e2e_build_url([ipa], "ios", H))
        self.assertEqual(
            cd_app.e2e_build_url([ipa, sim], "ios", H), "https://expo.dev/a/app.tar.gz"
        )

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
    def test_develop_with_a_build_publishes_the_ota_first(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android", H, [build()])
        self.assertEqual(names(steps), ["ota", "build develop", "upload develop"])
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
        self.assertEqual(
            steps[2].argv,
            [
                "eas",
                "upload",
                "--platform",
                "android",
                "--build-path",
                "/out/android/develop.apk",
                "--fingerprint",
                H,
                "--non-interactive",
            ],
        )
        self.assertTrue(steps[2].capture_url)

    def test_without_a_build_it_only_builds(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android", H, [build(hash_="old")])
        self.assertEqual(names(steps), ["build develop", "upload develop"])

    def test_develop_distributes_to_firebase(self):
        steps = cd_app.plan_platform(cfg(firebase_groups="testers"), EAS, "ios", H, [])
        self.assertEqual(
            names(steps), ["build develop", "firebase develop", "upload develop"]
        )
        fb = steps[1]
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
        self.assertTrue(steps[2].name == "upload develop" and not steps[2].fatal)

    def test_ios_internal_build_refreshes_ad_hoc_profile_with_an_asc_key(self):
        steps = cd_app.plan_platform(cfg(asc_key=True), EAS, "ios", H, [])
        self.assertIn("--refresh-ad-hoc-provisioning-profile", steps[0].argv)
        steps = cd_app.plan_platform(
            cfg(asc_key=True, environment="master"), EAS, "ios", H, []
        )
        self.assertNotIn("--refresh-ad-hoc-provisioning-profile", steps[0].argv)

    def test_sideload_apk_builds_the_apk_profile(self):
        steps = cd_app.plan_platform(cfg(sideload_apk=True), EAS, "android", H, [])
        self.assertEqual(
            names(steps),
            [
                "build develop",
                "build develop-apk",
                "upload develop",
            ],
        )
        self.assertEqual(steps[1].argv[-1], "/out/android/develop-apk.apk")
        steps = cd_app.plan_platform(cfg(sideload_apk=True), EAS, "ios", H, [])
        self.assertEqual(names(steps), ["build develop", "upload develop"])

    def test_master_submits_both_stores_and_sends_installable_builds_to_firebase(self):
        c = cfg(
            environment="master",
            message="v1.4.0",
            store_submit=True,
            firebase_groups="qa",
            sideload_apk=True,
        )
        steps = cd_app.plan_platform(c, EAS, "android", H, [build()])
        self.assertEqual(
            names(steps),
            [
                "ota",
                "build master",
                "build master-apk",
                "firebase master-apk",
                "submit",
                "upload master",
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
        steps = cd_app.plan_platform(c, EAS, "ios", H, [])
        self.assertEqual(
            names(steps), ["build master", "note", "submit", "upload master"]
        )
        self.assertIn("store-signed", steps[1].note)

    def test_master_android_aab_still_sends_an_apk_to_firebase(self):
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        steps = cd_app.plan_platform(c, EAS, "android", H, [])
        self.assertEqual(
            names(steps),
            [
                "build master",
                "build master-apk",
                "firebase master-apk",
                "upload master",
            ],
        )
        self.assertEqual(steps[2].argv[6], "/out/android/master-apk.apk")

    def test_master_internal_profile_is_preferred_over_apk(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
            "android": {"buildType": "apk"},
        }
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        steps = cd_app.plan_platform(c, eas, "android", H, [])
        self.assertEqual(
            names(steps),
            [
                "build master",
                "build master-internal",
                "firebase master-internal",
                "upload master",
            ],
        )
        self.assertEqual(steps[2].argv[6], "/out/android/master-internal.apk")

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
        steps = cd_app.plan_platform(c, eas, "ios", H, [])
        self.assertEqual(
            names(steps),
            [
                "build master",
                "build master-internal",
                "firebase master-internal",
                "submit",
                "upload master",
            ],
        )
        self.assertNotIn("--refresh-ad-hoc-provisioning-profile", steps[0].argv)
        self.assertIn("--refresh-ad-hoc-provisioning-profile", steps[1].argv)
        self.assertEqual(steps[2].argv[6], "/out/ios/master-internal.ipa")
        self.assertEqual(steps[3].argv[-2], "/out/ios/master.ipa")

    def test_master_ios_without_firebase_builds_no_internal_ipa(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {
            "extends": "master",
            "distribution": "internal",
        }
        c = cfg(environment="master", message="v1.4.0", store_submit=True)
        steps = cd_app.plan_platform(c, eas, "ios", H, [])
        self.assertEqual(names(steps), ["build master", "submit", "upload master"])

    def test_internal_profile_must_build_an_apk(self):
        eas = json.loads(json.dumps(EAS))
        eas["build"]["master-internal"] = {"extends": "master"}
        c = cfg(environment="master", message="v1.4.0", firebase_groups="qa")
        with self.assertRaisesRegex(cd_app.AppError, "master-internal must set"):
            cd_app.plan_platform(c, eas, "android", H, [])

    def test_master_android_aab_without_firebase_builds_no_apk(self):
        c = cfg(environment="master", message="v1.4.0")
        steps = cd_app.plan_platform(c, EAS, "android", H, [])
        self.assertEqual(names(steps), ["build master", "upload master"])

    def test_store_submit_on_develop_is_ignored(self):
        steps = cd_app.plan_platform(cfg(store_submit=True), EAS, "android", H, [])
        self.assertEqual(names(steps), ["build develop", "note", "upload develop"])
        self.assertIn("store_submit applies to master only", steps[1].note)

    def test_firebase_without_app_id_is_a_note(self):
        c = cfg(firebase_groups="testers", firebase_app_ids={"android": "", "ios": ""})
        steps = cd_app.plan_platform(c, EAS, "android", H, [])
        self.assertEqual(names(steps), ["build develop", "note", "upload develop"])
        self.assertIn("FIREBASE_APP_ID_ANDROID", steps[1].note)

    def test_e2e_reuses_an_existing_test_build(self):
        builds = [build(platform="IOS", url="https://expo.dev/a/app.tar.gz", sim=True)]
        steps = cd_app.plan_platform(cfg(e2e=True), EAS, "ios", H, builds)
        self.assertEqual(
            names(steps),
            ["ota", "build develop", "upload develop", "download e2e-develop"],
        )
        self.assertEqual(
            steps[-1].argv,
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "-o",
                "/out/ios/e2e/app.tar.gz",
                "https://expo.dev/a/app.tar.gz",
            ],
        )

    def test_e2e_builds_and_uploads_a_missing_test_build(self):
        steps = cd_app.plan_platform(
            cfg(e2e=True, environment="master", message="v1.4.0"), EAS, "android", H, []
        )
        self.assertEqual(
            names(steps),
            ["build master", "upload master", "build e2e-master", "upload e2e-master"],
        )
        # The suite runs the local file; the upload only lets later e2e-only runs reuse
        # the build, so an EAS quota or GraphQL failure must not fail the platform.
        self.assertFalse(steps[3].fatal)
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
        steps = cd_app.plan_platform(cfg(e2e=True), EAS, "android", H, [])
        self.assertEqual(
            names(steps), ["build develop", "upload develop", "copy develop for e2e"]
        )
        self.assertEqual(
            steps[-1].argv,
            ["cp", "/out/android/develop.apk", "/out/android/e2e/app.apk"],
        )
        self.assertEqual(steps[-1].output, "/out/android/e2e/app.apk")

    def test_e2e_reuses_sideload_apk(self):
        c = cfg(e2e=True, environment="master", message="v1.4.0", sideload_apk=True)
        steps = cd_app.plan_platform(c, EAS, "android", H, [])
        self.assertEqual(
            names(steps),
            [
                "build master",
                "build master-apk",
                "upload master",
                "copy master-apk for e2e",
            ],
        )
        self.assertEqual(
            steps[-1].argv,
            ["cp", "/out/android/master-apk.apk", "/out/android/e2e/app.apk"],
        )

    def test_e2e_without_release_still_builds(self):
        steps = cd_app.plan_platform(cfg(app=False, e2e=True), EAS, "android", H, [])
        self.assertEqual(names(steps), ["build e2e-develop", "upload e2e-develop"])

    def test_e2e_aab_without_sideload_still_downloads(self):
        c = cfg(e2e=True, environment="master", message="v1.4.0")
        steps = cd_app.plan_platform(c, EAS, "android", H, [build()])
        self.assertEqual(
            names(steps),
            ["ota", "build master", "upload master", "download e2e-master"],
        )

    def test_e2e_ios_unchanged(self):
        steps = cd_app.plan_platform(
            cfg(e2e=True, sideload_apk=True), EAS, "ios", H, []
        )
        self.assertEqual(
            names(steps),
            [
                "build develop",
                "upload develop",
                "build e2e-develop",
                "upload e2e-develop",
            ],
        )

    def test_e2e_only_skips_the_release(self):
        steps = cd_app.plan_platform(
            cfg(app=False, e2e=True), EAS, "android", H, [build()]
        )
        self.assertEqual(names(steps), ["download e2e-develop"])

    def test_platform_only_in_e2e_gets_only_the_test_build(self):
        steps = cd_app.plan_platform(
            cfg(platforms=["android"], e2e=True), EAS, "ios", H, []
        )
        self.assertEqual(names(steps), ["build e2e-develop", "upload e2e-develop"])

    def test_missing_e2e_profile_fails(self):
        eas = {"build": {"develop": {}}}
        with self.assertRaisesRegex(
            cd_app.AppError, "eas.json has no build profile e2e-develop"
        ):
            cd_app.plan_platform(cfg(e2e=True), eas, "android", H, [])

    def test_run_apk_needs_no_e2e_profile(self):
        eas = {"build": {"develop": {"android": {"buildType": "apk"}}}}
        steps = cd_app.plan_platform(cfg(e2e=True), eas, "android", H, [])
        self.assertEqual(
            names(steps), ["build develop", "upload develop", "copy develop for e2e"]
        )
        self.assertEqual(steps[-1].output, "/out/android/e2e/app.apk")

    def test_downloaded_build_needs_no_e2e_profile(self):
        eas = {"build": {"develop": {}}}
        steps = cd_app.plan_platform(
            cfg(app=False, e2e=True), eas, "android", H, [build()]
        )
        self.assertEqual(names(steps), ["download e2e-develop"])
        self.assertEqual(steps[-1].output, "/out/android/e2e/app.apk")

    def test_downloaded_ios_build_needs_no_e2e_profile(self):
        eas = {"build": {"develop": {}}}
        sim = build(platform="IOS", url="https://expo.dev/a/b.tar.gz", sim=True)
        steps = cd_app.plan_platform(cfg(app=False, e2e=True), eas, "ios", H, [sim])
        self.assertEqual(names(steps), ["download e2e-develop"])
        self.assertEqual(steps[-1].output, "/out/ios/e2e/app.tar.gz")


class DryRunTest(unittest.TestCase):
    """The CLI in --dry-run with fixture lookups prints the plan and runs nothing."""

    def run_cli(self, builds):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            (root / "builds.json").write_text(json.dumps(builds))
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
                    "--fingerprint",
                    "android=" + H,
                    "--builds-json",
                    "android=" + str(root / "builds.json"),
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

    def test_build_exists(self):
        r = self.run_cli([build()])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("fingerprint develop " + H + " (given)", r.stdout)
        self.assertIn(
            "decision: a finished build of this fingerprint exists: OTA, then build",
            r.stdout,
        )
        self.assertIn("[dry run] doppler run -- eas update --channel develop", r.stdout)
        self.assertIn("[dry run] cp ", r.stdout)
        self.assertNotIn("curl -fsSL", r.stdout)

    def test_no_build(self):
        r = self.run_cli([])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(
            "decision: no finished build of this fingerprint: build only", r.stdout
        )
        self.assertNotIn("eas update", r.stdout)
        self.assertIn("[dry run] cp ", r.stdout)
        self.assertNotIn("--profile e2e-develop", r.stdout)


class FailureTest(unittest.TestCase):
    def test_a_failing_platform_fails_after_the_other_finishes(self):
        calls = []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "build develop" and len(calls) == 1 else 0

        c = cfg()
        failed = cd_app.run_platforms(
            c,
            EAS,
            ["android", "ios"],
            fingerprints=lambda p: (H, "other"),
            list_builds=lambda p, h: [],
            runner=runner,
            log=lambda *_: None,
        )
        self.assertEqual(failed, ["android"])
        self.assertEqual(calls, ["build develop", "build develop", "upload develop"])

    def run_android(self, runner, logs, pauses, c=None):
        return cd_app.run_platforms(
            c or cfg(),
            EAS,
            ["android"],
            fingerprints=lambda p: (H, "other"),
            list_builds=lambda p, h: [],
            runner=runner,
            log=logs.append,
            pause=pauses.append,
        )

    def test_a_failed_upload_is_retried(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return (
                1
                if step.name == "upload develop" and calls.count("upload develop") == 1
                else 0
            )

        self.assertEqual(self.run_android(runner, logs, pauses), [])
        self.assertEqual(
            calls[:3], ["build develop", "upload develop", "upload develop"]
        )
        self.assertEqual(pauses, [cd_app.RETRY_PAUSE_SECONDS])
        self.assertTrue(
            any("upload develop failed (exit 1), retrying" in line for line in logs)
        )

    def test_retries_are_bounded(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "upload develop" else 0

        failed = self.run_android(runner, logs, pauses, cfg(firebase_groups="testers"))
        self.assertEqual(failed, [])
        self.assertEqual(calls.count("upload develop"), 1 + cd_app.NETWORK_RETRIES)
        self.assertIn("firebase develop", calls)  # distribution ran before the upload
        self.assertTrue(
            any("upload develop failed" in l and "continuing" in l for l in logs)
        )

    def test_a_failed_build_is_not_retried(self):
        calls, logs, pauses = [], [], []

        def runner(step):
            calls.append(step.name)
            return 1 if step.name == "build develop" else 0

        self.assertEqual(self.run_android(runner, logs, pauses), ["android"])
        self.assertEqual(calls, ["build develop"])
        self.assertEqual(pauses, [])

    def test_only_uploads_and_firebase_retry(self):
        c = cfg(
            environment="master",
            store_submit=True,
            firebase_groups="qa",
            sideload_apk=True,
        )
        steps = cd_app.plan_platform(c, EAS, "android", H, [build()])
        retried = {s.name for s in steps if s.retries}
        self.assertEqual(
            retried,
            {s.name for s in steps if s.name.startswith(("upload ", "firebase "))},
        )
        self.assertTrue(any(n.startswith("upload ") for n in retried))
        self.assertTrue(any(n.startswith("firebase ") for n in retried))
        self.assertTrue(
            all(
                s.retries == 0
                for s in steps
                if s.name in ("ota", "submit") or s.name.startswith("build ")
            )
        )


class SharedFingerprintTest(unittest.TestCase):
    """R15: builds carry no environment, so develop and master must not share a fingerprint."""

    def test_check_distinct(self):
        cd_app.check_distinct(H, "f" * 40)
        with self.assertRaisesRegex(
            cd_app.AppError,
            "develop and master share fingerprint "
            + H
            + ": builds can't be told apart",
        ):
            cd_app.check_distinct(H, H)

    def test_equal_fingerprints_fail_the_platform_before_any_command(self):
        calls, listed, logs = [], [], []
        failed = cd_app.run_platforms(
            cfg(e2e=True),
            EAS,
            ["android", "ios"],
            fingerprints=lambda p: (H, H) if p == "android" else (H, "other"),
            list_builds=lambda p, h: listed.append(p) or [build()],
            runner=lambda step: calls.append(step.name) or 0,
            log=logs.append,
        )
        self.assertEqual(failed, ["android"])
        self.assertEqual(listed, ["ios"])
        self.assertTrue(all(not n.startswith("ota") for n in calls))
        self.assertEqual(
            calls,
            [
                "build develop",
                "upload develop",
                "build e2e-develop",
                "upload e2e-develop",
            ],
        )
        self.assertIn(
            "::error::android: develop and master share fingerprint "
            + H
            + ": builds can't be told apart",
            logs,
        )

    def test_different_fingerprints_plan_normally(self):
        calls = []
        failed = cd_app.run_platforms(
            cfg(),
            EAS,
            ["android"],
            fingerprints=lambda p: (H, "other"),
            list_builds=lambda p, h: [build()],
            runner=lambda step: calls.append(step.name) or 0,
            log=lambda *_: None,
        )
        self.assertEqual(failed, [])
        self.assertEqual(calls, ["ota", "build develop", "upload develop"])

    def run_cli(self, *extra):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            (root / "builds.json").write_text(json.dumps([build()]))
            return subprocess.run(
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
                    "--out",
                    str(root / "out"),
                    "--fingerprint",
                    "android=" + H,
                    "--builds-json",
                    "android=" + str(root / "builds.json"),
                    *extra,
                ],
                cwd=root,
                capture_output=True,
                text=True,
                env={"PATH": "/nonexistent"},
            )

    def test_dry_run_prints_both_hashes(self):
        r = self.run_cli("--other-fingerprint", "android=" + "e" * 40)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("fingerprint develop " + H + " (given)", r.stdout)
        self.assertIn("fingerprint master " + "e" * 40 + " (given)", r.stdout)
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(
            "[dry run] eas fingerprint:generate -p android -e master --json", r.stdout
        )
        self.assertIn(
            "fingerprint master <fingerprint-android-master> (not computed: no EXPO_TOKEN)",
            r.stdout,
        )

    def test_dry_run_with_equal_hashes_fails(self):
        r = self.run_cli("--other-fingerprint", "android=" + H)
        self.assertEqual(r.returncode, 1)
        self.assertIn(
            "develop and master share fingerprint "
            + H
            + ": builds can't be told apart",
            r.stdout,
        )
        self.assertNotIn("[dry run] doppler", r.stdout)
        self.assertNotIn("build:list", r.stdout)


class ModesTest(unittest.TestCase):
    """The app job's `modes` output carries each release platform's outcome."""

    def run_modes(self, builds):
        modes = {}
        cd_app.run_platforms(
            cfg(),
            EAS,
            ["android", "ios"],
            fingerprints=lambda p: (H, "other"),
            list_builds=lambda p, h: builds if p == "android" else [],
            runner=lambda step: 0,
            log=lambda *_: None,
            modes=modes,
        )
        return modes

    def test_ota_then_build_or_build_only(self):
        modes = self.run_modes([build()])
        self.assertEqual(modes, {"android": "OTA + build", "ios": "build only"})

    def test_e2e_only_platforms_have_no_mode(self):
        modes = {}
        cd_app.run_platforms(
            cfg(platforms=["android"], e2e=True),
            EAS,
            ["android", "ios"],
            fingerprints=lambda p: (H, "other"),
            list_builds=lambda p, h: [],
            runner=lambda step: 0,
            log=lambda *_: None,
            modes=modes,
        )
        self.assertEqual(modes, {"android": "build only"})

    def test_format_modes(self):
        self.assertEqual(
            cd_app.format_modes({"android": "OTA + build", "ios": "build only"}),
            "android=OTA + build,ios=build only",
        )
        self.assertEqual(cd_app.format_modes({}), "")

    def test_cli_writes_modes_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "eas.json").write_text(json.dumps(EAS))
            (root / "builds.json").write_text(json.dumps([build()]))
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
                    "--fingerprint",
                    "android=" + H,
                    "--builds-json",
                    "android=" + str(root / "builds.json"),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                env={"PATH": "/nonexistent", "GITHUB_OUTPUT": str(out)},
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("modes=android=OTA + build\n", out.read_text())


if __name__ == "__main__":
    unittest.main()


class EasUploadOffTest(unittest.TestCase):
    """eas_upload: false (aramiclaw): builds reach testers through Firebase only."""

    def test_no_upload_step_on_any_path(self):
        cases = [
            cfg(),
            cfg(e2e=True, environment="master", message="v1.4.0"),
            cfg(firebase_groups="develop"),
        ]
        for c in cases:
            c.eas_upload = False
            for platform in ("android", "ios"):
                with self.subTest(env=c.environment, platform=platform, e2e=c.e2e):
                    steps = cd_app.plan_platform(c, EAS, platform, H, [])
                    uploads = [s.name for s in steps if s.name.startswith("upload ")]
                    self.assertEqual(uploads, [])
                    self.assertTrue(any(s.name.startswith("build ") for s in steps))

    def test_builds_still_run(self):
        c = cfg(e2e=True, environment="master", message="v1.4.0")
        c.eas_upload = False
        steps = cd_app.plan_platform(c, EAS, "android", H, [])
        self.assertEqual(names(steps), ["build master", "build e2e-master"])

    def test_default_keeps_uploads(self):
        steps = cd_app.plan_platform(cfg(), EAS, "android", H, [])
        self.assertIn("upload develop", names(steps))

    def test_cli_accepts_the_flag(self):
        import subprocess, sys as _sys

        out = subprocess.run(
            [_sys.executable, cd_app.__file__, "run", "--help"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertIn("--eas-upload", out)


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
                for s in cd_app.plan_platform(c, EAS, platform, H, [])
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
        steps = cd_app.plan_platform(cfg(), EAS, "android", H, [])
        self.assertTrue(
            all(not s.tmpdir for s in steps if not s.name.startswith("build "))
        )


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
            lambda p: ("a" * 40, "b" * 40),
            lambda p, h: [],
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
            lambda p: ("a" * 40, "b" * 40),
            lambda p, h: [],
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
                    "--fingerprint",
                    f"android={H}",
                    "--other-fingerprint",
                    f"android={'b' * 40}",
                    "--builds-json",
                    "android=/dev/null",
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
            out = json.dumps({"versionCode": gets.pop(0)})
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
            lambda p: ("a" * 40, "b" * 40),
            lambda p, h: [],
            runner,
            log.append,
            android_floor=boom,
        )
        self.assertEqual(failed, ["android"])
        self.assertEqual(order.count("build master"), 1)  # iOS built, Android did not
