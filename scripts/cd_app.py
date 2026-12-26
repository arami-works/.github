#!/usr/bin/env python3
"""The app step of cd.yml, per platform (INF-1983 D44, D45). Stdlib only.

  cd_app.py run --environment develop|master --message MSG --platforms android,ios
                [--app true] [--e2e false] [--e2e-platforms android,ios]
                [--store-submit false] [--firebase-groups ''] [--sideload-apk false]
                [--out DIR] [--eas-json eas.json] [--dry-run] [--android-version-floor false]
  cd_app.py build|publish <same options as run>   (INF-2455: split around e2e)
  cd_app.py submit-key-path --environment master [--eas-json eas.json]
  cd_app.py submit-asc-key --environment master [--eas-json eas.json]

Per platform, in this order:
  1. with --app: publish the OTA (`doppler run -- eas update --channel <env> --environment
     preview|production`). The runtime version is the app version's major.minor (INF-2473),
     so an update reaches installs of the same major.minor; the plan job's OTA guard keeps a
     patch from changing the native side (INF-2475); when the app uses Sentry and SENTRY_AUTH_TOKEN is set, its source maps
     are uploaded right after (INF-2430). Then `eas build --local` (profile <env>); with --sideload-apk on Android
     also profile <env>-internal, or the legacy <env>-apk (also built when --firebase-groups
     is set and <env> is an AAB: Firebase only ever gets an APK, the AAB only the store);
     on iOS, when <env> is store-signed and --firebase-groups is set, the ad hoc
     <env>-internal profile when eas.json has one (an installable IPA for Firebase, the
     store IPA for TestFlight, INF-2404); then distribute: Firebase App Distribution (--firebase-groups) and, on master,
     `eas submit` (--store-submit), then store_notes.py fills "What's new" (non-fatal,
     INF-2538). No build is uploaded to EAS: testers get builds from
     Firebase, and the OTA needs no build on record;
  2. with --e2e: on Android, an APK this run's release part built (<env>, else
     <env>-internal) is copied, otherwise profile e2e-<env> is built, into <out>/android/e2e/
     (artifact e2e-app-android). On iOS, an IPA an iPhone can install (the Firebase IPA,
     else <env> or <env>-internal when not store-signed) goes to <out>/ios/e2e-device/
     (artifact e2e-app-ios-device); with none, the platform fails naming the profile
     (INF-2540 D8). There is no simulator build.
With --android-version-floor, before the first Android build the remote versionCode counter is
raised to major*1000000 + minor*1000 of the app version when it is below (INF-2085 D38), so a
store build decodes back to major.minor; it never lowers the counter.
`build` runs only the build and e2e-staging steps below and `publish` only the OTA, Sentry
maps, Firebase and store submit, on the builds a `build` left in --out (INF-2455: cd.yml runs
e2e between them, so nothing reaches testers or stores before it passed); `run` does both.
A failing platform fails the run only after the other platform finished.

--dry-run prints every command and runs none.
--eas-upload is accepted for old callers and ignored.

Environment: EXPO_TOKEN (also the bearer token of the versionCode floor's GraphQL call), FIREBASE_APP_ID_ANDROID (or FIREBASE_APP_ID), FIREBASE_APP_ID_IOS,
EXPO_ASC_API_KEY_PATH (set when an App Store Connect key is present: internal iOS builds
then refresh their ad hoc profile), GITHUB_STEP_SUMMARY.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

EAS_ENVIRONMENT = {"develop": "preview", "master": "production"}
FIREBASE_TOOLS = "firebase-tools@15.8.0"
PLATFORMS = ("android", "ios")
SENTRY_URL = "https://sentry.io/"
# Network-only steps that are safe to repeat (OTA publish, Firebase distribute) get this many
# retries, RETRY_PAUSE_SECONDS apart, so a blip does not throw away a 30-minute build.
NETWORK_RETRIES = 2
RETRY_PAUSE_SECONDS = 30
# Where Xcode (fastlane gym, under `eas build --local`) leaves each iOS archive (INF-2443).
XCODE_ARCHIVES = Path.home() / "Library" / "Developer" / "Xcode" / "Archives"


class AppError(Exception):
    pass


@dataclass
class Config:
    environment: str
    message: str
    platforms: list
    app: bool
    e2e: bool
    e2e_platforms: list
    store_submit: bool
    firebase_groups: str
    sideload_apk: bool
    out: str
    asc_key: bool
    firebase_app_ids: dict = field(default_factory=dict)
    eas_json: str = "eas.json"
    sentry: bool = (
        False  # upload OTA source maps to Sentry after each publish (INF-2430)
    )
    # INF-2455: "build" builds and stages the e2e builds, "publish" sends this run's builds
    # (OTA, Firebase, store submit) after e2e passed; "all" (the `run` command) does both.
    phase: str = "all"


@dataclass
class Step:
    name: str
    argv: list | None = None
    note: str = ""
    fatal: bool = (
        True  # False: a failure after the retries is a warning, the platform goes on
    )
    output: str = ""  # file the step writes; its directory is created first
    retries: int = (
        0  # extra attempts after a non-zero exit (idempotent network steps only)
    )
    # emptied, then passed as TMPDIR: Metro caches transforms in os.tmpdir() and its key
    # ignores EXPO_PUBLIC_* values, so a shared cache ships another environment's (INF-2236)
    tmpdir: str = ""
    phase: str = (
        "build"  # "build", "publish" or "any" (notes): which phase emits it (INF-2455)
    )
    # iOS device builds: delete the .xcarchives the step made once it exits (INF-2443)
    clean_archives: bool = False


# --- eas.json -------------------------------------------------------------------------


def resolve_profile(eas: dict, name: str, _seen: tuple = ()) -> dict:
    """The build profile with its `extends` chain merged (platform keys merged one level)."""
    if name in _seen:
        raise AppError(f"eas.json build profile {name} has an extends cycle")
    profiles = eas.get("build") or {}
    if name not in profiles:
        raise AppError(f"eas.json has no build profile {name}")
    own = dict(profiles[name])
    parent = own.pop("extends", None)
    if not parent:
        return own
    merged = resolve_profile(eas, parent, _seen + (name,))
    for key, value in own.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value
    return merged


def internal_profile_name(eas: dict, env: str) -> str:
    """The installable Android profile of <env>: <env>-internal, else the legacy <env>-apk."""
    profiles = eas.get("build") or {}
    legacy = f"{env}-apk"
    return (
        legacy
        if f"{env}-internal" not in profiles and legacy in profiles
        else f"{env}-internal"
    )


def artifact_ext(profile: dict, platform: str) -> str:
    if platform == "android":
        return (
            "apk" if (profile.get("android") or {}).get("buildType") == "apk" else "aab"
        )
    return "tar.gz" if (profile.get("ios") or {}).get("simulator") else "ipa"


def device_ipa_profile(eas: dict, name: str) -> dict:
    """Profile `name` when it builds an IPA an iPhone can install, else {}: not
    store-signed and not a simulator build (INF-2540 D8)."""
    if name not in (eas.get("build") or {}):
        return {}
    profile = resolve_profile(eas, name)
    if profile.get("distribution") == "store" or artifact_ext(profile, "ios") != "ipa":
        return {}
    return profile


def submit_key_path(eas: dict, environment: str) -> str:
    """The Play service account path the submit profile reads (eas submit takes no env var)."""
    return (
        ((eas.get("submit") or {}).get(environment) or {}).get("android") or {}
    ).get("serviceAccountKeyPath", "")


def fill_asc_key(
    eas: dict, environment: str, key_path: str, key_id: str, issuer_id: str
) -> str:
    """Write the run's App Store Connect key into submit.<env>.ios (INF-2414).

    iOS `eas submit` reads the key only from the submit profile (or a key stored on EAS);
    the EXPO_ASC_* variables cd.yml sets are never read there, so without this a
    non-interactive submit fails with "App Store Connect API Keys cannot be set up".
    Returns "filled", "kept" (the profile already names a key) or "missing" (no key).
    """
    submit = eas.setdefault("submit", {})
    ios = (submit.get(environment) or {}).get("ios") or {}
    if ios.get("ascApiKeyPath") or ios.get("ascApiKeyId"):
        return "kept"
    if not key_path or not key_id:
        return "missing"
    profile = submit.setdefault(environment, {})
    profile["ios"] = {
        **ios,
        "ascApiKeyPath": key_path,
        "ascApiKeyId": key_id,
        **({"ascApiKeyIssuerId": issuer_id} if issuer_id else {}),
    }
    return "filled"


def platform_order(platforms: list, e2e_platforms: list, e2e: bool) -> list:
    order = [p for p in platforms if p in PLATFORMS]
    if e2e:
        order += [p for p in e2e_platforms if p in PLATFORMS and p not in order]
    return order


# --- plan -----------------------------------------------------------------------------


def _build(
    profile_name: str,
    profile: dict,
    platform: str,
    path: str,
    asc_key: bool,
) -> Step:
    """`eas build --local` of one profile into `path`."""
    argv = [
        "doppler",
        "run",
        "--",
        "eas",
        "build",
        "--local",
        "--platform",
        platform,
        "--profile",
        profile_name,
        "--non-interactive",
        "--output",
        path,
    ]
    internal_device = profile.get("distribution") != "store" and not (
        profile.get("ios") or {}
    ).get("simulator")
    if platform == "ios" and asc_key and internal_device:
        # Devices added with `eas device:create` can install this build.
        argv.append("--refresh-ad-hoc-provisioning-profile")
    return Step(
        f"build {profile_name}",
        argv,
        output=path,
        tmpdir=str(Path(path).parent / f"tmp-{profile_name}"),
        # A simulator build makes no archive.
        clean_archives=platform == "ios"
        and not (profile.get("ios") or {}).get("simulator"),
    )


def sentry_enabled(app_dir: str, env) -> bool:
    """True when the app depends on @sentry/react-native and a Sentry token is set (INF-2430).

    An app without Sentry (the template, a new app) or a run without the org token skips the
    upload rather than failing the release.
    """
    if not env.get("SENTRY_AUTH_TOKEN"):
        return False
    try:
        pkg = json.loads(Path(app_dir, "package.json").read_text())
    except (OSError, ValueError):
        return False
    deps = pkg.get("dependencies") if isinstance(pkg, dict) else None
    return isinstance(deps, dict) and "@sentry/react-native" in deps


def sentry_build_env(enabled: bool) -> dict:
    """Env for `eas build --local`: the Sentry plugin's native upload (Xcode/Gradle) exits
    non-zero on failure unless allowed, and is switched off where Sentry is not set up
    (INF-2430), so a Sentry outage or a missing project never fails a release."""
    env = {"SENTRY_ALLOW_FAILURE": "true"}
    if not enabled:
        env["SENTRY_DISABLE_AUTO_UPLOAD"] = "true"
    return env


def plan_platform(cfg: Config, eas: dict, platform: str) -> list:
    env = cfg.environment
    out = f"{cfg.out}/{platform}"
    steps: list = []
    run_apk = ""  # an installable Android APK this run's release part builds
    run_apk_name = ""
    run_ipa = ""  # the installable iOS IPA this run sends to Firebase (INF-2439)
    release = cfg.app and platform in cfg.platforms
    want_e2e = cfg.e2e and platform in cfg.e2e_platforms

    if release:
        profile = resolve_profile(eas, env)
        # Every run (INF-2403): the update reaches installs of the same major.minor runtime
        # (INF-2473); a store release (X.Y.0) has none yet, so it reaches nobody.
        steps.append(
            Step(
                "ota",
                phase="publish",
                argv=[
                    "doppler",
                    "run",
                    "--",
                    "eas",
                    "update",
                    "--channel",
                    env,
                    "--environment",
                    EAS_ENVIRONMENT[env],
                    "--platform",
                    platform,
                    "--message",
                    cfg.message,
                    "--non-interactive",
                ],
                # A failed publish (a network blip on api.expo.dev) is retried, then only
                # warns: the build and Firebase still go out, and the next run publishes
                # again (INF-2403).
                retries=NETWORK_RETRIES,
                fatal=False,
            )
        )
        if cfg.sentry:
            # `eas update` leaves the exported bundle and its maps in dist/. Like the OTA,
            # a failed upload only warns: stack traces of this update stay minified.
            # The tool stops unless SENTRY_URL is set too; Doppler has only the org and project
            # (INF-2626).
            steps.append(
                Step(
                    "sourcemaps",
                    phase="publish",
                    argv=[
                        "doppler",
                        "run",
                        "--",
                        "env",
                        f"SENTRY_URL={SENTRY_URL}",
                        "npx",
                        "--yes",
                        "@sentry/expo-upload-sourcemaps",
                        "dist",
                    ],
                    retries=NETWORK_RETRIES,
                    fatal=False,
                )
            )
        ext = artifact_ext(profile, platform)
        main = f"{out}/{env}.{ext}"
        steps.append(_build(env, profile, platform, main, cfg.asc_key))

        apk = ""
        apk_name = internal_profile_name(eas, env)
        # Firebase always gets an APK (an AAB cannot be installed from App Tester), so a
        # store AAB release also builds <env>-internal when it distributes; the AAB only
        # goes to the store.
        want_apk = cfg.sideload_apk or (bool(cfg.firebase_groups) and ext != "apk")
        if want_apk and platform == "android":
            apk_profile = resolve_profile(eas, apk_name)
            if artifact_ext(apk_profile, platform) != "apk":
                raise AppError(
                    f"eas.json build profile {apk_name} must set android.buildType apk"
                )
            apk = f"{out}/{apk_name}.apk"
            # Built for Firebase and this run's e2e.
            steps.append(_build(apk_name, apk_profile, platform, apk, cfg.asc_key))

        if platform == "android":
            run_apk, run_apk_name = (main, env) if ext == "apk" else (apk, apk_name)

        if cfg.firebase_groups:
            target = ""
            if platform == "android":
                # One installable build per release: the main APK, else <env>-internal.
                target, target_name = (main, env) if ext == "apk" else (apk, apk_name)
            elif profile.get("distribution") == "store":
                # A store-signed IPA cannot be installed from App Tester. When eas.json has
                # an installable <env>-internal profile (ad hoc), build that for Firebase,
                # like the Android APK; the store IPA still goes to TestFlight (INF-2404).
                ipa_name = f"{env}-internal"
                ipa_profile = (
                    resolve_profile(eas, ipa_name)
                    if ipa_name in (eas.get("build") or {})
                    else {}
                )
                if (
                    ipa_profile
                    and ipa_profile.get("distribution") != "store"
                    and artifact_ext(ipa_profile, platform) == "ipa"
                ):
                    ipa = f"{out}/{ipa_name}.ipa"
                    steps.append(
                        _build(ipa_name, ipa_profile, platform, ipa, cfg.asc_key)
                    )
                    target, target_name = ipa, ipa_name
                    run_ipa = ipa
                else:
                    steps.append(
                        Step(
                            "note",
                            phase="publish",
                            note=f"firebase: the {env} iOS build is store-signed and "
                            "cannot be installed from Firebase, and eas.json has no "
                            f"installable {ipa_name} profile; it reaches testers "
                            "through TestFlight",
                        )
                    )
            else:
                target, target_name = main, env
                if ext == "ipa":
                    run_ipa = main
            if target:
                app_id = cfg.firebase_app_ids.get(platform, "")
                if not app_id:
                    steps.append(
                        Step(
                            "note",
                            phase="publish",
                            note=f"firebase: no FIREBASE_APP_ID_{platform.upper()} "
                            f"variable in {env}; skipping",
                        )
                    )
                else:
                    steps.append(
                        Step(
                            f"firebase {target_name}",
                            phase="publish",
                            argv=[
                                # A private npm cache per platform and run: the shared
                                # ~/.npm/_npx on the Studio is written by every runner at
                                # once and kept ending up with truncated files (INF-2195).
                                "env",
                                f"npm_config_cache={out}/npm-cache",
                                "npx",
                                "--yes",
                                FIREBASE_TOOLS,
                                "appdistribution:distribute",
                                target,
                                "--app",
                                app_id,
                                "--groups",
                                cfg.firebase_groups,
                                "--release-notes",
                                cfg.message,
                            ],
                            retries=NETWORK_RETRIES,
                        )
                    )

        if cfg.store_submit:
            if env == "master":
                if platform == "ios" and cfg.asc_key:
                    steps.append(
                        Step(
                            "submit asc key",
                            phase="publish",
                            argv=[
                                sys.executable,
                                str(Path(__file__).resolve()),
                                "submit-asc-key",
                                "--environment",
                                env,
                                "--eas-json",
                                cfg.eas_json,
                            ],
                        )
                    )
                steps.append(
                    Step(
                        "submit",
                        phase="publish",
                        argv=[
                            "eas",
                            "submit",
                            "--platform",
                            platform,
                            "--profile",
                            env,
                            "--path",
                            main,
                            "--non-interactive",
                        ],
                    )
                )
                # "What's new" from the changesets' store-en/store-ko lines (INF-2538). The
                # binary is already submitted, so a failure only warns: fill it by hand.
                steps.append(
                    Step(
                        "store notes",
                        phase="publish",
                        argv=[
                            sys.executable,
                            str(Path(__file__).resolve().with_name("store_notes.py")),
                            platform,
                            "--environment",
                            env,
                            "--eas-json",
                            cfg.eas_json,
                        ],
                        fatal=False,
                    )
                )
            else:
                steps.append(
                    Step(
                        "note",
                        phase="publish",
                        note="store_submit applies to master only; ignored on develop",
                    )
                )

    if want_e2e and cfg.phase != "publish" and platform == "ios":
        # iOS e2e runs only on a plugged-in iPhone (INF-2540 D3, D8): it needs an IPA
        # signed for the team's devices. Reuse the one this run sends to Firebase, else
        # the release build when it is one, else build <env> or <env>-internal now.
        if not run_ipa:
            for name in (env, f"{env}-internal"):
                ipa_profile = device_ipa_profile(eas, name)
                if not ipa_profile:
                    continue
                if release and name == env:
                    run_ipa = main
                else:
                    run_ipa = f"{out}/{name}.ipa"
                    steps.append(
                        _build(name, ipa_profile, platform, run_ipa, cfg.asc_key)
                    )
                break
            else:
                raise AppError(
                    f"iOS e2e needs an IPA an iPhone can install: eas.json profile {env} "
                    f"is store-signed or a simulator build, and it has no installable "
                    f"{env}-internal profile (distribution internal, no ios.simulator)"
                )
        device = f"{out}/e2e-device/app.ipa"
        steps.append(
            Step(
                "copy ipa for e2e",
                ["cp", run_ipa, device],
                output=device,
            )
        )
    elif want_e2e and cfg.phase != "publish":
        name = f"e2e-{env}"
        # e2e-<env> is read only when it is built: a run's own APK needs no such profile.
        if run_apk:
            path = f"{out}/e2e/app.apk"
            steps.append(
                Step(
                    f"copy {run_apk_name} for e2e",
                    ["cp", run_apk, path],
                    output=path,
                )
            )
        else:
            e2e_profile = resolve_profile(eas, name)
            path = f"{out}/e2e/app.{artifact_ext(e2e_profile, platform)}"
            steps.append(_build(name, e2e_profile, platform, path, cfg.asc_key))
    if cfg.phase == "all":
        return steps
    return [s for s in steps if s.phase in (cfg.phase, "any")]


# --- android versionCode floor (INF-2085 D38) ------------------------------------------


EXPO_GRAPHQL_URL = "https://api.expo.dev/graphql"
EXPO_USER_AGENT = "arami-works-cd/1"
CREATE_APP_VERSION = (
    "mutation CreateAppVersionMutation($appVersionInput: AppVersionInput!) "
    "{ appVersion { createAppVersion(appVersionInput: $appVersionInput) { id } } }"
)


def version_floor(version: str) -> int:
    """major*1,000,000 + minor*1,000 of an app version; the patch is ignored."""
    m = re.match(r"^(\d+)\.(\d+)(?:\.|$)", version or "")
    if not m:
        raise AppError(f"app version {version!r} is not major.minor[.patch]")
    return int(m.group(1)) * 1_000_000 + int(m.group(2)) * 1_000


def ensure_android_version_floor(
    cfg, eas, env: str, version: str, get_remote, set_remote
):
    """Raise the remote Android versionCode counter to the version's floor. Returns the new
    value, or None when the counter was already at or above it. Never lowers the counter.
    The counter is re-read after the set: a set that did nothing must not let a build ship
    with a versionCode that no longer decodes to major.minor."""
    floor = version_floor(version)
    if get_remote() >= floor:
        return None
    set_remote(floor)
    if get_remote() < floor:
        raise AppError(
            f"android versionCode counter is still below {floor} after setting it; "
            f"run `eas build:version:set -p android -e {env}` and set {floor}"
        )
    return floor


def make_android_floor(cfg: Config, eas: dict, dry_run: bool):
    """The once-per-run floor step, as a callable for run_platforms. The version, projectId and
    android.package come from `expo config` with APP_ENV=<env>; the counter is read with
    `eas build:version:get` and written with the GraphQL mutation `eas build:version:set` sends.
    Every failure is an AppError, so it fails Android only."""
    env = cfg.environment
    by_hand = f"`eas build:version:set -p android -e {env}`"
    get_argv = [
        "eas",
        "build:version:get",
        "-p",
        "android",
        "-e",
        env,
        "--json",
        "--non-interactive",
    ]

    def expo_config() -> dict:
        argv = ["npx", "expo", "config", "--json", "--type", "public"]
        print(f"$ APP_ENV={env} {shlex.join(argv)}", flush=True)
        out = subprocess.run(
            argv,
            check=True,
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "APP_ENV": env},
        ).stdout
        return json.loads(out)

    def get_remote() -> int:
        print(f"$ {shlex.join(get_argv)}", flush=True)
        try:
            out = subprocess.run(
                get_argv, check=True, stdout=subprocess.PIPE, text=True
            ).stdout
            data = json.loads(out)
            if isinstance(data, dict) and "versionCode" not in data:
                # A new app has no remote counter yet (`{}`): treat it as 0, so the
                # floor is set.
                return 0
            return int(data["versionCode"])
        except subprocess.CalledProcessError as e:
            raise AppError(
                f"`{shlex.join(get_argv)}` exited {e.returncode} (environment {env}): "
                f"check EXPO_TOKEN, or set the counter by hand with {by_hand}"
            )
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise AppError(
                f"cannot read the android versionCode of {env} from "
                f"`{shlex.join(get_argv)}`: {e!r}; set it by hand with {by_hand}"
            )

    def run() -> None:
        try:
            config = expo_config()
            version = config["version"]
            project_id = config["extra"]["eas"]["projectId"]
            package = config["android"]["package"]
        except (
            subprocess.CalledProcessError,
            OSError,
            ValueError,
            KeyError,
            TypeError,
        ) as e:
            raise AppError(
                "cannot read version, projectId and android.package from "
                f"`expo config` (APP_ENV={env}): {e!r}"
            )
        floor = version_floor(version)
        variables = {  # the floor is the only value ever set
            "appVersionInput": {
                "appId": project_id,
                "platform": "ANDROID",
                "applicationIdentifier": package,
                "storeVersion": version,
                "buildVersion": str(floor),
            }
        }

        def set_remote(value: int) -> None:
            body = {"query": CREATE_APP_VERSION, "variables": variables}
            req = urllib.request.Request(
                EXPO_GRAPHQL_URL,
                data=json.dumps(body).encode(),
                headers={
                    "Authorization": f"Bearer {os.environ.get('EXPO_TOKEN', '')}",
                    "Content-Type": "application/json",
                    # Expo's Cloudflare front rejects Python-urllib's default agent
                    # with HTTP 403 (error 1010).
                    "User-Agent": EXPO_USER_AGENT,
                },
            )
            print(
                f"$ POST {EXPO_GRAPHQL_URL} CreateAppVersionMutation buildVersion={value}",
                flush=True,
            )
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    answer = json.loads(resp.read())
            except urllib.error.HTTPError as e:
                raise AppError(
                    f"expo GraphQL answered HTTP {e.code} setting the android versionCode "
                    f"of {env} to {value}: check EXPO_TOKEN, or run {by_hand}"
                )
            except (OSError, ValueError) as e:
                raise AppError(
                    f"expo GraphQL call failed setting the android versionCode of {env} "
                    f"to {value}: {e!r}; run {by_hand}"
                )
            if not isinstance(answer, dict):
                raise AppError(
                    f"expo GraphQL answered {type(answer).__name__}, not a JSON object, "
                    f"setting the versionCode of {env}; run {by_hand}"
                )
            if answer.get("errors"):
                raise AppError(
                    f"expo GraphQL rejected the versionCode set of {env}: "
                    f"{answer['errors']}; run {by_hand}"
                )

        if dry_run:
            print(f"[dry run] versionCode floor {floor} (app version {version})")
            print(f"[dry run] {shlex.join(get_argv)}")
            print(
                f"[dry run] set the counter to {floor} when below it: POST "
                f"{EXPO_GRAPHQL_URL} CreateAppVersionMutation (what "
                f"`eas build:version:set -p android -e {env}` sends), appId "
                f"{project_id}, {package}, storeVersion {version}"
            )
            print(f"[dry run] {shlex.join(get_argv)}  (re-read: must be >= {floor})")
            return
        reads: list = []

        def read() -> int:
            reads.append(get_remote())
            return reads[-1]

        result = ensure_android_version_floor(cfg, eas, env, version, read, set_remote)
        shown = "unchanged" if result is None else result
        line = f"versionCode floor {floor}: remote {reads[0]} -> {shown}"
        print(line, flush=True)
        _summary(f"- **android:** {line}")

    return run


# --- run ------------------------------------------------------------------------------


def format_modes(modes: dict) -> str:
    return ",".join(f"{p}={m}" for p, m in modes.items())


def run_platforms(
    cfg: Config,
    eas: dict,
    platforms: list,
    runner,
    log,
    modes: dict | None = None,
    pause=time.sleep,
    android_floor=None,
) -> list:
    """Run every platform; a failure stops that platform only. Returns the failed ones.
    A given `modes` dict gets each release platform's mode ("OTA + build": every release
    publishes the OTA, then builds) for the app job's `modes` output.
    android_floor(), when given, runs once before the first Android release build; its
    failure fails android before anything is built."""
    failed = []
    floor_done = False
    for platform in platforms:
        log(f"::group::{platform}")
        try:
            if cfg.app and platform in cfg.platforms and modes is not None:
                modes[platform] = "OTA + build"
            if (
                android_floor
                and not floor_done
                and platform == "android"
                and cfg.app
                and "android" in cfg.platforms
                and cfg.phase != "publish"
            ):
                floor_done = True
                android_floor()
            for step in plan_platform(cfg, eas, platform):
                if step.argv is None:
                    log(f"::notice::{step.note}")
                    continue
                for attempt in range(step.retries + 1):
                    code = runner(step)
                    if not code or attempt == step.retries:
                        break
                    log(
                        f"::warning::{platform}: {step.name} failed (exit {code}), retrying in {RETRY_PAUSE_SECONDS}s"
                    )
                    pause(RETRY_PAUSE_SECONDS)
                if code and not step.fatal:
                    log(
                        f"::warning::{platform}: {step.name} failed (exit {code}); continuing"
                    )
                    continue
                if code:
                    log(f"::error::{platform}: {step.name} failed (exit {code})")
                    failed.append(platform)
                    break
        except (AppError, subprocess.CalledProcessError, OSError, ValueError) as e:
            log(f"::error::{platform}: {e}")
            failed.append(platform)
        log("::endgroup::")
    return failed


def _summary(line: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as fh:
            fh.write(line + "\n")


def _archives() -> set:
    if not XCODE_ARCHIVES.is_dir():
        return set()
    return set(XCODE_ARCHIVES.glob("*/*.xcarchive"))


def _delete_new_archives(before: set) -> None:
    """Delete the archives made since `before` (a build's dSYMs were uploaded during it),
    and day folders left empty. A large archive pile filled the Studio's disk (INF-2443)."""
    for archive in sorted(_archives() - before):
        shutil.rmtree(archive, ignore_errors=True)
        print(f"deleted Xcode archive {archive}", flush=True)
        try:
            archive.parent.rmdir()
        except OSError:
            pass  # the day folder still holds other archives


def real_runner(step: Step):
    if step.output:
        Path(step.output).parent.mkdir(parents=True, exist_ok=True)
    env = None
    if step.tmpdir:
        shutil.rmtree(step.tmpdir, ignore_errors=True)
        Path(step.tmpdir).mkdir(parents=True)
        env = {**os.environ, "TMPDIR": step.tmpdir}
        print(f"TMPDIR={step.tmpdir} (empty)", flush=True)
    print(f"$ {shlex.join(step.argv)}", flush=True)
    before = _archives() if step.clean_archives else set()
    try:
        return subprocess.run(step.argv, env=env).returncode
    finally:
        if step.clean_archives:
            _delete_new_archives(before)


def dry_runner(step: Step):
    print(f"[dry run] {shlex.join(step.argv)}", flush=True)
    return 0


def _bool(value: str) -> bool:
    return str(value).lower() == "true"


def _csv(value: str) -> list:
    return [p.strip() for p in value.split(",") if p.strip()]


def _run_args(r) -> None:
    r.add_argument("--environment", required=True, choices=["develop", "master"])
    r.add_argument("--message", required=True)
    r.add_argument("--platforms", default="android,ios")
    r.add_argument("--app", default="true")
    r.add_argument("--e2e", default="false")
    r.add_argument("--e2e-platforms", default="android,ios")
    r.add_argument("--store-submit", default="false")
    r.add_argument("--firebase-groups", default="")
    r.add_argument("--sideload-apk", default="false")
    r.add_argument(
        "--android-version-floor",
        default="false",
        help="true: raise the remote Android versionCode counter to major*1000000+minor*1000 first",
    )
    r.add_argument(
        "--eas-upload",
        default="true",
        help="deprecated, ignored: no build is uploaded to EAS (INF-2403)",
    )
    r.add_argument("--out", default="build-out")
    r.add_argument("--eas-json", default="eas.json")
    r.add_argument("--dry-run", action="store_true")


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="cd_app.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    _run_args(sub.add_parser("run", help="build and publish in one job (pre-INF-2455)"))
    # INF-2455: the same options; `build` publishes nothing, `publish` builds nothing.
    _run_args(sub.add_parser("build", help="build and stage the e2e builds"))
    _run_args(
        sub.add_parser(
            "publish", help="OTA, Firebase and store submit of this run's builds"
        )
    )
    k = sub.add_parser("submit-key-path")
    k.add_argument("--environment", required=True)
    k.add_argument("--eas-json", default="eas.json")
    a = sub.add_parser("submit-asc-key")
    a.add_argument("--environment", required=True)
    a.add_argument("--eas-json", default="eas.json")
    args = ap.parse_args(argv)

    try:
        eas = json.loads(Path(args.eas_json).read_text())
    except (OSError, ValueError) as e:
        print(f"::error::cannot read {args.eas_json}: {e}")
        return 1

    if args.cmd == "submit-key-path":
        print(submit_key_path(eas, args.environment))
        return 0

    if args.cmd == "submit-asc-key":
        status = fill_asc_key(
            eas,
            args.environment,
            os.environ.get("EXPO_ASC_API_KEY_PATH", ""),
            os.environ.get("EXPO_ASC_KEY_ID", ""),
            os.environ.get("EXPO_ASC_ISSUER_ID", ""),
        )
        if status == "filled":
            Path(args.eas_json).write_text(
                json.dumps(eas, indent=2, ensure_ascii=False) + "\n"
            )
            print(f"submit.{args.environment}.ios: App Store Connect key from this run")
        elif status == "kept":
            print(
                f"submit.{args.environment}.ios already names an App Store Connect key"
            )
        else:
            print(
                "::warning::no EXPO_ASC_API_KEY_PATH and EXPO_ASC_KEY_ID; eas submit falls back to EAS credentials"
            )
        return 0

    platforms = _csv(args.platforms)
    for p in platforms:
        if p not in PLATFORMS:
            print(f"::error::platforms takes android and ios, got {p!r}")
            return 1
    cfg = Config(
        environment=args.environment,
        message=args.message,
        platforms=platforms,
        app=_bool(args.app),
        e2e=_bool(args.e2e),
        e2e_platforms=_csv(args.e2e_platforms),
        store_submit=_bool(args.store_submit),
        firebase_groups=args.firebase_groups.strip(),
        sideload_apk=_bool(args.sideload_apk),
        out=args.out,
        asc_key=bool(os.environ.get("EXPO_ASC_API_KEY_PATH")),
        eas_json=args.eas_json,
        sentry=sentry_enabled(".", os.environ),
        phase={"run": "all"}.get(args.cmd, args.cmd),
        firebase_app_ids={
            "android": os.environ.get("FIREBASE_APP_ID_ANDROID")
            or os.environ.get("FIREBASE_APP_ID", ""),
            "ios": os.environ.get("FIREBASE_APP_ID_IOS", ""),
        },
    )
    os.environ.update(sentry_build_env(cfg.sentry))
    order = platform_order(cfg.platforms, cfg.e2e_platforms, cfg.e2e)
    print(
        f"app step: environment {cfg.environment}, platforms {' '.join(order) or 'none'}, "
        f"app {cfg.app}, e2e {cfg.e2e}{', dry run' if args.dry_run else ''}"
    )
    modes: dict = {}
    failed = run_platforms(
        cfg,
        eas,
        order,
        dry_runner if args.dry_run else real_runner,
        lambda line: print(line, flush=True),
        modes,
        android_floor=(
            make_android_floor(cfg, eas, args.dry_run)
            if _bool(args.android_version_floor)
            else None
        ),
    )
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output:
        with open(gh_output, "a") as fh:
            fh.write(f"modes={format_modes(modes)}\n")
    if failed:
        print(f"::error::app step failed on: {' '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
