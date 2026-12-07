#!/usr/bin/env python3
"""The "Update policy" button (INF-2085 D50, D51, D53, D56, D57). Python stdlib plus the
`openssl` CLI (it signs the service-account JWT, so there is no pip dependency).

  update_policy.py --mode force|suggest --version MAJOR.MINOR --audience everyone|testers
                   --firebase-project NUMBER --bundle-id ID --android-package PKG
                   [--app-store-country us] [--dry-run]

Sets one Firebase Remote Config string, the only sanctioned way to do it:
  force   -> min_version          (forced update)
  suggest -> recommended_version  (soft update)
`0.0` turns it off. Audience `everyone` writes the default value; `testers` writes only the
`testers` conditional value and leaves the default alone (the template must already have a
`testers` condition, else it fails and writes nothing).

Guards (nothing is written if one fails): for `everyone` and a version above 0.0, Play's
`production` track must hold a completed or staged-rollout (inProgress) release whose
versionCode (major*1,000,000 + minor*1,000 + build) decodes to >= the version, and Apple's
iTunes lookup must show a version >= it. `0.0` and `testers` skip both. `everyone` also
warns in the summary when `testers` does not already hold the same value (never blocks).
The PUT sends `If-Match: <ETag of the GET>`, so a template changed in between fails (412).
A missing parameter is created with default `0.0` plus the new value.

Credentials come from the environment, never argv. Per account give a file path or the JSON
itself (the workflow writes each secret to a mode-600 temp file and sets the *_FILE variable;
locally `op run` resolves an `op://` reference held in the *_JSON variable):
  FIREBASE_SA_FILE | FIREBASE_SA_JSON   service account with Remote Config access
  PLAY_SA_FILE     | PLAY_SA_JSON       service account for the Android Publisher API
                                        (only `everyone` at a version above 0.0 needs it)
GITHUB_STEP_SUMMARY, when set, receives the result.

--dry-run reads the template (and runs the store checks when their credentials exist) and
prints the plan; it writes nothing. The Play check creates an edit and always deletes it;
nothing is ever committed on Play.
"""

from __future__ import annotations

import argparse
import base64
import copy
import gzip
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass
from typing import Callable

MODES = {"force": "min_version", "suggest": "recommended_version"}
AUDIENCES = ("everyone", "testers")
OFF = "0.0"
CONDITION = "testers"
VERSION_RE = re.compile(r"^(\d+)\.(\d+)$")
RELEASE_STATUSES = ("completed", "inProgress")  # inProgress: staged rollout (D57)
REMOTE_CONFIG_URL = (
    "https://firebaseremoteconfig.googleapis.com/v1/projects/{project}/remoteConfig"
)
PLAY_URL = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{package}/edits"
ITUNES_URL = "https://itunes.apple.com/lookup"
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPE_REMOTE_CONFIG = "https://www.googleapis.com/auth/firebase.remoteconfig"
SCOPE_PLAY = "https://www.googleapis.com/auth/androidpublisher"
TIMEOUT = 60


class PolicyError(Exception):
    pass


@dataclass
class Config:
    mode: str
    version: str
    audience: str
    dry_run: bool = False


@dataclass
class Deps:
    fetch: Callable  # () -> (template, etag)
    put: Callable  # (template, etag) -> the stored template, or None when the reply was unreadable
    play_track: (
        Callable | None
    )  # () -> the production track; None without a Play credential
    apple_lookup: Callable  # () -> the iTunes lookup answer
    summary: Callable  # (line) -> None


# --- pure logic ------------------------------------------------------------------------


def parameter_for(mode: str) -> str:
    if mode not in MODES:
        raise PolicyError(f"mode must be force or suggest, got {mode!r}")
    return MODES[mode]


def check_version(version: str) -> str:
    if not VERSION_RE.match(version or ""):
        raise PolicyError(
            f"version must be major.minor (for example 2.1, or {OFF} for off), got {version!r}"
        )
    return version


def _parts(version: str) -> tuple:
    m = VERSION_RE.match(version)
    return int(m.group(1)), int(m.group(2))


def play_production_has(version: str, list_track: Callable) -> bool:
    """A completed or inProgress release on `production` has a versionCode that decodes to
    >= version (versionCode = major*1,000,000 + minor*1,000 + build)."""
    major, minor = _parts(version)
    floor = major * 1_000_000 + minor * 1_000
    for rel in (list_track() or {}).get("releases") or []:
        if rel.get("status") not in RELEASE_STATUSES:
            continue
        if any(int(code) >= floor for code in rel.get("versionCodes") or []):
            return True
    return False


def app_store_has(version: str, lookup: Callable) -> bool:
    """Apple's iTunes lookup lists a version whose major.minor is >= version."""
    results = (lookup() or {}).get("results") or []
    if not results:
        return False
    live = re.match(r"^(\d+)\.(\d+)", str(results[0].get("version", "")))
    if not live:
        return False
    return (int(live.group(1)), int(live.group(2))) >= _parts(version)


def _find_parameter(template: dict, name: str) -> dict | None:
    if name in (template.get("parameters") or {}):
        return template["parameters"][name]
    for group in (template.get("parameterGroups") or {}).values():
        if name in (group.get("parameters") or {}):
            return group["parameters"][name]
    return None


def _has_condition(template: dict) -> bool:
    return any(c.get("name") == CONDITION for c in template.get("conditions") or [])


def current_values(template: dict, parameter: str) -> tuple:
    """(default value, testers value), each None when not set."""
    p = _find_parameter(template, parameter) or {}
    default = (p.get("defaultValue") or {}).get("value")
    testers = ((p.get("conditionalValues") or {}).get(CONDITION) or {}).get("value")
    return default, testers


def testers_warning(template: dict, parameter: str, version: str) -> str | None:
    """`everyone` before `testers`: testers should already hold the version (D56)."""
    if not _has_condition(template):
        return None
    _, testers = current_values(template, parameter)
    if testers == version:
        return None
    shown = "no value" if testers is None else testers
    return (
        f"{parameter} for testers is {shown}, not {version}: run the testers audience "
        f"first so testers see {version} before everyone does"
    )


def apply_policy(template: dict, parameter: str, version: str, audience: str) -> dict:
    """A copy of the template with the value set. `everyone` writes the default value;
    `testers` writes only the testers conditional value. A missing parameter is created
    with default 0.0."""
    if audience not in AUDIENCES:
        raise PolicyError(f"audience must be everyone or testers, got {audience!r}")
    out = copy.deepcopy(template)
    if audience == "testers" and not _has_condition(out):
        raise PolicyError(
            f"the Remote Config template has no condition named {CONDITION!r} "
            f"(Installation ID is in ...): create it in the Firebase console first; nothing was written"
        )
    param = _find_parameter(out, parameter)
    if param is None:
        param = {"defaultValue": {"value": OFF}, "valueType": "STRING"}
        out.setdefault("parameters", {})[parameter] = param
    if audience == "everyone":
        param["defaultValue"] = {"value": version}
    else:
        param.setdefault("defaultValue", {"value": OFF})
        param.setdefault("conditionalValues", {})[CONDITION] = {"value": version}
    return out


def parse_json(body: str, what: str):
    """The JSON object in a reply body; anything else is a PolicyError naming the call."""
    try:
        value = json.loads(body)
    except ValueError:
        raise PolicyError(
            f"{what}: HTTP 200 but the answer is not JSON: {body.strip()[:200]!r}"
        ) from None
    if not isinstance(value, dict):
        raise PolicyError(
            f"{what}: HTTP 200 but the answer is {type(value).__name__}, not a JSON object"
        )
    return value


def api_error(what: str, code: int, body: str) -> PolicyError:
    body = (body or "").strip()[:500]
    if code == 412:
        return PolicyError(
            f"{what}: HTTP 412, Remote Config changed since it was read; nothing was written. Run again"
        )
    if what == "token request":
        return PolicyError(
            f"{what}: HTTP {code}, the service-account key is bad or revoked: {body}"
        )
    if code in (401, 403):
        return PolicyError(
            f"{what}: HTTP {code}, the service account lacks the role for this call: {body}"
        )
    return PolicyError(f"{what}: HTTP {code}: {body}")


def run(cfg: Config, deps: Deps) -> None:
    """Check, guard against the stores, write. Raises PolicyError before any write when
    something is wrong."""
    version = check_version(cfg.version)
    parameter = parameter_for(cfg.mode)
    if cfg.audience not in AUDIENCES:
        raise PolicyError(f"audience must be everyone or testers, got {cfg.audience!r}")
    template, etag = deps.fetch()
    old_default, old_testers = current_values(template, parameter)
    say = deps.summary
    say(f"### Update policy{' (dry run)' if cfg.dry_run else ''}")
    say(
        f"- {parameter}: default {old_default if old_default is not None else 'not set'}, "
        f"testers {old_testers if old_testers is not None else 'not set'}"
    )
    if _find_parameter(template, parameter) is None:
        say(f"- {parameter} does not exist: it will be created with default {OFF}")

    new_template = apply_policy(
        template, parameter, version, cfg.audience
    )  # testers: needs the condition

    if cfg.audience == "everyone" and version != OFF:
        if deps.play_track is None and not cfg.dry_run:
            raise PolicyError(
                "the Play credential is missing, so the Play production track cannot be checked; nothing was written"
            )
        if deps.play_track is None:
            say("- Play production: not checked (dry run, no Play credential)")
        elif not play_production_has(version, deps.play_track):
            raise PolicyError(
                f"Google Play production has no completed or staged release at {version} or above; nothing was written"
            )
        else:
            say(f"- Play production: {version} is live")
        if not app_store_has(version, deps.apple_lookup):
            raise PolicyError(
                f"the App Store does not list {version} or above; nothing was written"
            )
        say(f"- App Store: {version} is live")
    else:
        say("- store checks skipped (testers audience, or version 0.0)")

    if cfg.audience == "everyone":
        warning = testers_warning(template, parameter, version)
        if warning:
            say(f"- Warning: {warning}")

    old = old_default if cfg.audience == "everyone" else old_testers
    where = "default value" if cfg.audience == "everyone" else "testers value"
    change = f"{parameter} ({cfg.audience}, {where}): {old if old is not None else 'not set'} -> {version}"
    if cfg.dry_run:
        say(f"- Plan: {change}; dry run, nothing written")
        return
    stored = deps.put(new_template, etag)
    if stored is None:
        say("- Warning: the write succeeded but the reply was not JSON")
        number = "unknown (reply was not JSON)"
    else:
        number = (stored.get("version") or {}).get("versionNumber", "unknown")
    say(f"- Changed: {change}")
    say(f"- Remote Config template version: {number}")


# --- real I/O --------------------------------------------------------------------------


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def load_service_account(file_var: str, json_var: str) -> dict | None:
    """The service-account JSON from the file named in $file_var, else the JSON in $json_var."""
    path = os.environ.get(file_var)
    try:
        if path:
            with open(path) as fh:
                return json.load(fh)
        raw = os.environ.get(json_var)
        return json.loads(raw) if raw else None
    except (OSError, ValueError) as e:
        raise PolicyError(
            f"cannot read the service account from {file_var} or {json_var}: {type(e).__name__}"
        ) from None


def access_token(account: dict, scope: str) -> str:
    """OAuth token from a service-account key: a JWT signed with `openssl dgst -sha256 -sign`
    (the key goes to a mode-600 temp file; only its path is an argument)."""
    token_uri = account.get("token_uri", TOKEN_URI)
    now = int(time.time())
    header = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = _b64(
        json.dumps(
            {
                "iss": account.get("client_email", ""),
                "scope": scope,
                "aud": token_uri,
                "iat": now,
                "exp": now + 3000,
            }
        ).encode()
    )
    fd, key_file = tempfile.mkstemp()  # mkstemp creates the file with mode 600
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(account.get("private_key", ""))
        signature = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", key_file],
            input=f"{header}.{claims}".encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        raise PolicyError(
            f"cannot sign the service-account token request ({type(e).__name__}): check the private_key"
        ) from None
    finally:
        os.unlink(key_file)
    form = urllib.parse.urlencode(
        {
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": f"{header}.{claims}.{_b64(signature)}",
        }
    ).encode()
    _, _, body = http(
        "POST",
        token_uri,
        data=form,
        what="token request",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        return json.loads(body)["access_token"]
    except (ValueError, KeyError):
        raise PolicyError("token request: no access_token in the answer") from None


def http(
    method: str,
    url: str,
    token: str | None = None,
    data: bytes | None = None,
    headers: dict | None = None,
    what: str = "request",
    lenient: bool = False,
) -> tuple:
    """(status, response headers, body text). An HTTP or network error becomes a PolicyError."""
    h = dict(headers or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read()
            if (resp.headers.get("Content-Encoding") or "").lower() == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except (OSError, EOFError, zlib.error):
                    pass  # unreadable body: the caller's JSON parse reports it
            return (
                resp.status,
                resp.headers,
                raw.decode(errors="replace" if lenient else "strict"),
            )
    except urllib.error.HTTPError as e:
        raise api_error(what, e.code, e.read().decode(errors="replace")) from None
    except (OSError, ValueError) as e:
        raise PolicyError(f"{what}: {type(e).__name__}: {e}") from None


# Remote Config returns its ETag header only when the request sends Accept-Encoding: gzip
# (documented in https://firebase.google.com/docs/remote-config/automate-rc), so every call does.
GZIP = {"Accept-Encoding": "gzip"}


def make_remote_config(project: str, token: str) -> tuple:
    url = REMOTE_CONFIG_URL.format(project=urllib.parse.quote(project))

    def fetch():
        _, headers, body = http(
            "GET", url, token, what="GET remote config", headers=GZIP
        )
        etag = headers.get("ETag")
        if not etag:
            raise PolicyError("GET remote config: no ETag in the answer")
        return parse_json(body, "GET remote config"), etag

    def put(template, etag):
        _, _, body = http(
            "PUT",
            url,
            token,
            data=json.dumps(template).encode(),
            what="PUT remote config",
            lenient=True,  # the write is done at 200: an unreadable reply must not fail it
            headers={
                **GZIP,
                "If-Match": etag,
                "Content-Type": "application/json; UTF8",
            },
        )
        # The write is done once the PUT answers 200; an unreadable reply must not fail it.
        try:
            return parse_json(body, "PUT remote config")
        except PolicyError:
            return None

    return fetch, put


def make_play_track(package: str, token: str) -> Callable:
    """edits.insert, edits.tracks.get production, then edits.delete (never commit)."""
    base = PLAY_URL.format(package=urllib.parse.quote(package))

    def list_track():
        _, _, body = http(
            "POST",
            base,
            token,
            data=b"{}",
            what="Play edits.insert",
            headers={"Content-Type": "application/json"},
        )
        edit_id = parse_json(body, "Play edits.insert").get("id")
        if not edit_id:
            raise PolicyError("Play edits.insert: no edit id in the answer")
        try:
            _, _, track = http(
                "GET",
                f"{base}/{edit_id}/tracks/production",
                token,
                what="Play edits.tracks.get",
            )
            return parse_json(track, "Play edits.tracks.get")
        finally:
            try:
                http("DELETE", f"{base}/{edit_id}", token, what="Play edits.delete")
            except PolicyError as e:
                print(f"::warning::{e}", flush=True)

    return list_track


def make_apple_lookup(bundle_id: str, country: str) -> Callable:
    def lookup():
        query = urllib.parse.urlencode(
            {"bundleId": bundle_id, "country": country, "t": int(time.time() * 1000)}
        )
        _, _, body = http(
            "GET",
            f"{ITUNES_URL}?{query}",
            what="App Store lookup",
            headers={"Cache-Control": "no-store"},
        )
        return parse_json(body, "App Store lookup")

    return lookup


def make_summary() -> Callable:
    path = os.environ.get("GITHUB_STEP_SUMMARY")

    def write(line: str) -> None:
        print(line, flush=True)
        if path:
            with open(path, "a") as fh:
                fh.write(line + "\n")

    return write


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="update_policy.py")
    ap.add_argument("--mode", required=True, choices=list(MODES))
    ap.add_argument("--version", required=True)
    ap.add_argument("--audience", required=True, choices=list(AUDIENCES))
    ap.add_argument("--firebase-project", required=True)
    ap.add_argument("--bundle-id", default="")
    ap.add_argument("--android-package", default="")
    ap.add_argument("--app-store-country", default="us")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    cfg = Config(args.mode, args.version, args.audience, args.dry_run)
    try:
        check_version(cfg.version)
        firebase = load_service_account("FIREBASE_SA_FILE", "FIREBASE_SA_JSON")
        if not firebase:
            raise PolicyError(
                "no Firebase credential: set FIREBASE_SA_FILE or FIREBASE_SA_JSON"
            )
        fetch, put = make_remote_config(
            args.firebase_project, access_token(firebase, SCOPE_REMOTE_CONFIG)
        )
        play_track = None
        if cfg.audience == "everyone" and cfg.version != OFF:
            if not args.bundle_id:
                raise PolicyError("bundle_id is required to check the App Store")
            play = load_service_account("PLAY_SA_FILE", "PLAY_SA_JSON")
            if play and not args.android_package:
                raise PolicyError(
                    "android_package is missing: cannot check the Play production track"
                )
            if play:
                play_track = make_play_track(
                    args.android_package, access_token(play, SCOPE_PLAY)
                )
        deps = Deps(
            fetch,
            put,
            play_track,
            make_apple_lookup(args.bundle_id, args.app_store_country),
            make_summary(),
        )
        run(cfg, deps)
    except PolicyError as e:
        print(f"::error::{e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
