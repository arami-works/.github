#!/usr/bin/env python3
"""The app step of cd.yml, per platform (INF-1983 D44, D45). Stdlib only.

  cd_app.py run --environment develop|master --message MSG --platforms android,ios
                [--app true] [--e2e false] [--e2e-platforms android,ios]
                [--store-submit false] [--firebase-groups ''] [--sideload-apk false]
                [--out DIR] [--eas-json eas.json] [--dry-run]
                [--fingerprint PLATFORM=HASH ...] [--other-fingerprint PLATFORM=HASH ...]
                [--builds-json PLATFORM=FILE ...] [--android-version-floor false]
  cd_app.py submit-key-path --environment master [--eas-json eas.json]

Per platform, in this order:
  1. fingerprint: `eas fingerprint:generate -p <p> -e <env> --json`, and the same for the
     other environment: equal hashes fail the platform before anything runs (R15), since
     uploaded builds carry no environment and the lookup could not tell them apart;
  2. lookup: `eas build:list --fingerprint-hash <hash>` (finished builds of that platform);
  3. with --app: when a finished build of this fingerprint exists, publish the OTA first
     (`doppler run -- eas update --channel <env> --environment preview|production`), so
     existing installs update now; then always `eas build --local` (profile <env>) and
     `eas upload --fingerprint <hash>` (deferred: it runs after distribution and a failure,
     such as the EAS free-plan quota, only warns); with --sideload-apk on Android also profile
     <env>-internal, or the legacy <env>-apk (also built when --firebase-groups is set and <env> is an AAB: Firebase
     only ever gets an APK, the AAB only the store); on iOS, when <env> is store-signed and
     --firebase-groups is set, the ad hoc <env>-internal profile when eas.json has one (an
     installable IPA for Firebase, the store IPA for TestFlight); then distribute: Firebase App
     Distribution (--firebase-groups) and, on
     master, `eas submit` (--store-submit);
  4. with --e2e: the test build for this fingerprint (profile e2e-<env>: an Android APK or
     an iOS simulator build) is downloaded when EAS has one, else built and uploaded; an
     Android APK this run's release part built (<env>, else <env>-apk) is copied instead. It
     lands in <out>/<p>/e2e/ for the workflow to upload as artifact e2e-app-<p>.
With --android-version-floor, before the first Android build the remote versionCode counter is
raised to major*1000000 + minor*1000 of the app version when it is below (INF-2085 D38), so a
store build decodes back to major.minor; it never lowers the counter.
A failing platform fails the run only after the other platform finished.

--dry-run prints every command and runs none. The fingerprint and lookup are read-only:
they run when EXPO_TOKEN is set; otherwise --fingerprint and --builds-json supply them,
or a placeholder hash and an empty build list are used.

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
# Network-only steps that are safe to repeat (eas upload, Firebase distribute) get this many
# retries, RETRY_PAUSE_SECONDS apart, so a blip does not throw away a 30-minute build.
NETWORK_RETRIES = 2
RETRY_PAUSE_SECONDS = 30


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
    eas_upload: bool = (
        True  # False: no `eas upload`; builds reach testers through Firebase only
    )
    firebase_app_ids: dict = field(default_factory=dict)


@dataclass
class Step:
    name: str
    argv: list | None = None
    note: str = ""
    capture_url: bool = False  # keep the Expo link `eas upload` prints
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


def submit_key_path(eas: dict, environment: str) -> str:
    """The Play service account path the submit profile reads (eas submit takes no env var)."""
    return (
        ((eas.get("submit") or {}).get(environment) or {}).get("android") or {}
    ).get("serviceAccountKeyPath", "")


# --- lookups --------------------------------------------------------------------------


def fingerprint_hash(text: str) -> str:
    try:
        value = json.loads(text).get("hash")
    except (ValueError, AttributeError):
        value = None
    if not value:
        raise AppError("no hash in fingerprint:generate output")
    return value


def parse_builds(text: str) -> list:
    data = json.loads(text or "[]")
    if not isinstance(data, list):
        raise AppError("eas build:list --json did not return a list")
    return data


def _matching(builds: list, platform: str, hash_: str) -> list:
    out = []
    for b in builds:
        if str(b.get("platform", "")).lower() != platform:
            continue
        if str(b.get("status", "")).lower() != "finished":
            continue
        if ((b.get("fingerprint") or {}).get("hash")) != hash_:
            continue
        out.append(b)
    return sorted(out, key=lambda b: b.get("createdAt") or "", reverse=True)


def has_build(builds: list, platform: str, hash_: str) -> bool:
    """A finished build of this fingerprint exists, so an OTA reaches installs now."""
    return bool(_matching(builds, platform, hash_))


def e2e_build_url(builds: list, platform: str, hash_: str) -> str | None:
    """Newest installable test build of this fingerprint: an APK, or an iOS simulator build.
    Uploaded local builds carry no profile name, so the artifact type decides."""
    for b in _matching(builds, platform, hash_):
        url = (b.get("artifacts") or {}).get("buildUrl") or ""
        if platform == "android" and url.endswith(".apk"):
            return url
        if platform == "ios" and b.get("isForIosSimulator") and url:
            return url
    return None


def platform_order(platforms: list, e2e_platforms: list, e2e: bool) -> list:
    order = [p for p in platforms if p in PLATFORMS]
    if e2e:
        order += [p for p in e2e_platforms if p in PLATFORMS and p not in order]
    return order


# --- plan -----------------------------------------------------------------------------


def _build_and_upload(
    profile_name: str,
    profile: dict,
    platform: str,
    path: str,
    hash_: str,
    asc_key: bool,
    deferred: list | None = None,
) -> list:
    """Build steps, then the EAS upload. With `deferred`, the upload goes into that list as a
    non-fatal step for the caller to run after distribution: Firebase and `eas submit` read the
    local file, and the upload is only bookkeeping (fingerprint record, Expo link)."""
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
    build = Step(
        f"build {profile_name}",
        argv,
        output=path,
        tmpdir=str(Path(path).parent / f"tmp-{profile_name}"),
    )
    upload = Step(
        f"upload {profile_name}",
        [
            "eas",
            "upload",
            "--platform",
            platform,
            "--build-path",
            path,
            "--fingerprint",
            hash_,
            "--non-interactive",
        ],
        capture_url=True,
        retries=NETWORK_RETRIES,
        fatal=deferred is None,
    )
    if deferred is None:
        return [build, upload]
    deferred.append(upload)
    return [build]


def plan_platform(
    cfg: Config, eas: dict, platform: str, hash_: str, builds: list
) -> list:
    env = cfg.environment
    out = f"{cfg.out}/{platform}"
    steps: list = []
    run_apk = ""  # an installable Android APK this run's release part builds
    run_apk_name = ""
    release = cfg.app and platform in cfg.platforms
    want_e2e = cfg.e2e and platform in cfg.e2e_platforms

    if release:
        profile = resolve_profile(eas, env)
        if has_build(builds, platform, hash_):
            steps.append(
                Step(
                    "ota",
                    [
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
                )
            )
        ext = artifact_ext(profile, platform)
        main = f"{out}/{env}.{ext}"
        deferred: list = []
        steps += _build_and_upload(
            env, profile, platform, main, hash_, cfg.asc_key, deferred
        )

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
            # Built for Firebase (and this run's e2e) only: no EAS upload, so a release uses
            # one upload of the EAS plan's quota, not two. EAS keeps the <env> build.
            steps += _build_and_upload(
                apk_name, apk_profile, platform, apk, hash_, cfg.asc_key, []
            )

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
                    steps += _build_and_upload(
                        ipa_name, ipa_profile, platform, ipa, hash_, cfg.asc_key, []
                    )
                    target, target_name = ipa, ipa_name
                else:
                    steps.append(
                        Step(
                            "note",
                            note=f"firebase: the {env} iOS build is store-signed and "
                            "cannot be installed from Firebase, and eas.json has no "
                            f"installable {ipa_name} profile; it reaches testers "
                            "through TestFlight",
                        )
                    )
            else:
                target, target_name = main, env
            if target:
                app_id = cfg.firebase_app_ids.get(platform, "")
                if not app_id:
                    steps.append(
                        Step(
                            "note",
                            note=f"firebase: no FIREBASE_APP_ID_{platform.upper()} "
                            f"variable in {env}; skipping",
                        )
                    )
                else:
                    steps.append(
                        Step(
                            f"firebase {target_name}",
                            [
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
                steps.append(
                    Step(
                        "submit",
                        [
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
            else:
                steps.append(
                    Step(
                        "note",
                        note="store_submit applies to master only; ignored on develop",
                    )
                )

        steps += deferred  # EAS upload last: a quota or GraphQL failure cannot block distribution

    if want_e2e:
        name = f"e2e-{env}"
        url = e2e_build_url(builds, platform, hash_)
        # e2e-<env> is read only when it is built: a run's own APK or a downloaded test
        # build (an APK, or an iOS simulator tarball) needs no such profile.
        if run_apk or url:
            e2e_profile = None
            ext = "apk" if platform == "android" else "tar.gz"
        else:
            e2e_profile = resolve_profile(eas, name)
            ext = artifact_ext(e2e_profile, platform)
        path = f"{out}/e2e/app.{ext}"
        if run_apk:
            steps.append(
                Step(
                    f"copy {run_apk_name} for e2e",
                    ["cp", run_apk, path],
                    output=path,
                )
            )
        elif url:
            steps.append(
                Step(
                    f"download {name}",
                    ["curl", "-fsSL", "--retry", "3", "-o", path, url],
                    output=path,
                )
            )
        else:
            # The suite runs the local file; the upload only lets later e2e-only runs reuse
            # this build, so like the release uploads it is bookkeeping (an EAS quota or
            # GraphQL failure warns instead of failing the platform).
            e2e_upload: list = []
            steps += _build_and_upload(
                name, e2e_profile, platform, path, hash_, cfg.asc_key, e2e_upload
            )
            steps += e2e_upload
    if not cfg.eas_upload:
        steps = [s for s in steps if not s.name.startswith("upload ")]
    return steps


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
            return int(json.loads(out)["versionCode"])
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


OTHER_ENVIRONMENT = {"develop": "master", "master": "develop"}


def check_distinct(hash_: str, other_hash: str) -> None:
    """R15: builds carry no environment (uploaded local builds have no profile or channel),
    so the lookup can only tell develop's builds from master's by fingerprint."""
    if hash_ == other_hash:
        raise AppError(
            f"develop and master share fingerprint {hash_}: builds can't be told apart"
        )


def format_modes(modes: dict) -> str:
    return ",".join(f"{p}={m}" for p, m in modes.items())


def run_platforms(
    cfg: Config,
    eas: dict,
    platforms: list,
    fingerprints,
    list_builds,
    runner,
    log,
    modes: dict | None = None,
    pause=time.sleep,
    android_floor=None,
) -> list:
    """Run every platform; a failure stops that platform only. Returns the failed ones.
    fingerprints(platform) -> (this environment's hash, the other environment's hash);
    list_builds(platform, hash) -> builds. A given `modes` dict gets each release platform's
    decision, "OTA + build" or "build only", for the app job's `modes` output.
    android_floor(), when given, runs once before the first Android release build; its
    failure fails android before anything is built."""
    failed = []
    floor_done = False
    for platform in platforms:
        log(f"::group::{platform}")
        try:
            hash_, other_hash = fingerprints(platform)
            check_distinct(hash_, other_hash)
            builds = list_builds(platform, hash_)
            if cfg.app and platform in cfg.platforms:
                if has_build(builds, platform, hash_):
                    log(
                        "decision: a finished build of this fingerprint exists: OTA, then build"
                    )
                    mode = "OTA + build"
                else:
                    log("decision: no finished build of this fingerprint: build only")
                    mode = "build only"
                if modes is not None:
                    modes[platform] = mode
            if (
                android_floor
                and not floor_done
                and platform == "android"
                and cfg.app
                and "android" in cfg.platforms
            ):
                floor_done = True
                android_floor()
            urls: dict = {}
            for step in plan_platform(cfg, eas, platform, hash_, builds):
                if step.argv is None:
                    log(f"::notice::{step.note}")
                    continue
                for attempt in range(step.retries + 1):
                    code = runner(step)
                    if isinstance(code, tuple):
                        code, url = code
                        if url:
                            urls[step.name] = url
                    if not code or attempt == step.retries:
                        break
                    log(
                        f"::warning::{platform}: {step.name} failed (exit {code}), retrying in {RETRY_PAUSE_SECONDS}s"
                    )
                    pause(RETRY_PAUSE_SECONDS)
                if code and not step.fatal:
                    log(
                        f"::warning::{platform}: {step.name} failed (exit {code}); continuing, it is bookkeeping only"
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
    if not step.capture_url:
        return subprocess.run(step.argv, env=env).returncode
    url = ""
    with subprocess.Popen(
        step.argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env
    ) as proc:
        for line in proc.stdout:
            sys.stdout.write(line)
            m = re.search(r"https://expo\.dev/\S+", line)
            if m:
                url = m.group(0)
    if url:
        _summary(f"- **{step.name}:** {url}")
    return proc.returncode, url


def dry_runner(step: Step):
    print(f"[dry run] {shlex.join(step.argv)}", flush=True)
    return 0


def _pairs(values: list) -> dict:
    out = {}
    for v in values or []:
        key, _, val = v.partition("=")
        out[key] = val
    return out


def make_lookups(
    cfg: Config, dry_run: bool, given: dict, given_other: dict, builds_files: dict
):
    """The read-only lookups: both environments' fingerprints, then the build list. In a dry
    run without EXPO_TOKEN they are printed, not run, unless given on the command line."""
    have_token = bool(os.environ.get("EXPO_TOKEN"))

    def capture(argv):
        print(f"$ {shlex.join(argv)}", flush=True)
        return subprocess.run(
            argv, check=True, stdout=subprocess.PIPE, text=True
        ).stdout

    def fingerprint(platform, environment, overrides):
        argv = [
            "eas",
            "fingerprint:generate",
            "-p",
            platform,
            "-e",
            environment,
            "--json",
        ]
        if platform in overrides:
            hash_, source = overrides[platform], "given"
        elif dry_run and not have_token:
            print(f"[dry run] {shlex.join(argv)}")
            hash_, source = (
                f"<fingerprint-{platform}-{environment}>",
                "not computed: no EXPO_TOKEN",
            )
        else:
            hash_, source = fingerprint_hash(capture(argv)), "eas fingerprint:generate"
        print(f"fingerprint {environment} {hash_} ({source})")
        return hash_

    def fingerprints(platform):
        return (
            fingerprint(platform, cfg.environment, given),
            fingerprint(platform, OTHER_ENVIRONMENT[cfg.environment], given_other),
        )

    def list_builds(platform, hash_):
        list_argv = [
            "eas",
            "build:list",
            "-p",
            platform,
            "--fingerprint-hash",
            hash_,
            "--status",
            "finished",
            "--limit",
            "50",
            "--json",
            "--non-interactive",
        ]
        if platform in builds_files:
            builds = parse_builds(Path(builds_files[platform]).read_text())
            print(f"builds: {len(builds)} from {builds_files[platform]} (given)")
        elif dry_run and not have_token:
            builds = []
            print(
                f"[dry run] {shlex.join(list_argv)}  (not run: no EXPO_TOKEN; assuming no build)"
            )
        else:
            builds = parse_builds(capture(list_argv))
            print(f"builds: {len(builds)} listed")
        _summary(
            f"- **{platform}:** fingerprint `{hash_}`, "
            f"{'a build exists' if has_build(builds, platform, hash_) else 'no build yet'}"
        )
        return builds

    return fingerprints, list_builds


def _bool(value: str) -> bool:
    return str(value).lower() == "true"


def _csv(value: str) -> list:
    return [p.strip() for p in value.split(",") if p.strip()]


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="cd_app.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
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
    r.add_argument("--eas-upload", default="true", help="false: skip every eas upload")
    r.add_argument("--out", default="build-out")
    r.add_argument("--eas-json", default="eas.json")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument(
        "--fingerprint",
        action="append",
        help="PLATFORM=HASH: skip fingerprint:generate",
    )
    r.add_argument(
        "--other-fingerprint",
        action="append",
        help="PLATFORM=HASH: the other environment's hash; skip its fingerprint:generate",
    )
    r.add_argument(
        "--builds-json", action="append", help="PLATFORM=FILE: skip build:list"
    )
    k = sub.add_parser("submit-key-path")
    k.add_argument("--environment", required=True)
    k.add_argument("--eas-json", default="eas.json")
    args = ap.parse_args(argv)

    try:
        eas = json.loads(Path(args.eas_json).read_text())
    except (OSError, ValueError) as e:
        print(f"::error::cannot read {args.eas_json}: {e}")
        return 1

    if args.cmd == "submit-key-path":
        print(submit_key_path(eas, args.environment))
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
        eas_upload=_bool(args.eas_upload),
        out=args.out,
        asc_key=bool(os.environ.get("EXPO_ASC_API_KEY_PATH")),
        firebase_app_ids={
            "android": os.environ.get("FIREBASE_APP_ID_ANDROID")
            or os.environ.get("FIREBASE_APP_ID", ""),
            "ios": os.environ.get("FIREBASE_APP_ID_IOS", ""),
        },
    )
    order = platform_order(cfg.platforms, cfg.e2e_platforms, cfg.e2e)
    print(
        f"app step: environment {cfg.environment}, platforms {' '.join(order) or 'none'}, "
        f"app {cfg.app}, e2e {cfg.e2e}{', dry run' if args.dry_run else ''}"
    )
    fingerprints, list_builds = make_lookups(
        cfg,
        args.dry_run,
        _pairs(args.fingerprint),
        _pairs(args.other_fingerprint),
        _pairs(args.builds_json),
    )
    modes: dict = {}
    failed = run_platforms(
        cfg,
        eas,
        order,
        fingerprints,
        list_builds,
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
