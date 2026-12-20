#!/usr/bin/env python3
"""Store "What's new" from changesets (INF-2538). Stdlib only, plus the `openssl` CLI.

  store_notes.py lint FILE...                        (changeset-check: store-en/store-ko pairs)
  store_notes.py preview --version X.Y.Z [--since X.Y.Z] [--changelog CHANGELOG.md]
  store_notes.py android|ios --environment master [--eas-json eas.json]
                 [--changelog CHANGELOG.md] [--version X.Y.Z] [--package ID] [--read-only]

A changeset that users should hear about carries one pair of lines after its summary:

    store-en: The map opens faster when many places are saved.
    store-ko: 저장한 장소가 많아도 지도가 더 빨리 열려요.

Changesets copies them into CHANGELOG.md under the version. After `eas submit`, cd_app.py runs
`android` and `ios`: each asks its store which version is live and gathers the lines of every
CHANGELOG section after it, up to this release (so a release that also carries unreleased
patches says what they changed). A release with no lines gets DEFAULTS.

  android: Play edit -> the submit track's release holding the newest versionCode gets
           releaseNotes for every store-listing language (ko* gets Korean, the rest English)
           -> commit. Promoting it in the Play Console keeps the notes.
  ios:     the App Store version being prepared (created for X.Y.Z when there is none) gets
           whatsNew on every localization. Skipped while the app has no live version, since
           a first release has no "What's new". A version still being prepared under another
           number is left alone.

--read-only does every read and prints what it would write, without writing.
Environment: android reads the Play key from submit.<env>.android.serviceAccountKeyPath in
eas.json; ios reads EXPO_ASC_API_KEY_PATH, EXPO_ASC_KEY_ID and EXPO_ASC_ISSUER_ID and
submit.<env>.ios.ascAppId. GITHUB_STEP_SUMMARY gets the notes.
"""

from __future__ import annotations

import argparse
import base64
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
from pathlib import Path

LANGS = ("en", "ko")
DEFAULTS = {
    "en": "Bug fixes and improvements.",
    "ko": "버그 수정 및 개선 사항이 포함되어 있어요.",
}
# Play caps release notes at 500 characters per language; App Store "What's New" at 4000.
LIMITS = {"android": 500, "ios": 4000}
LINE_LIMIT = 500
# A store line, as written in a changeset or copied by changelog-github into CHANGELOG.md
# (indented under the entry's bullet).
STORE_LINE = re.compile(r"^\s*store-([a-z]{2}):\s*(.*?)\s*$")
SECTION = re.compile(r"^##\s+v?(\d+\.\d+\.\d+)\s*$")
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")

PLAY_SCOPE = "https://www.googleapis.com/auth/androidpublisher"
PLAY_API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications"
ASC_API = "https://api.appstoreconnect.apple.com/v1"
# App Store versions whose metadata can still be edited.
ASC_EDITABLE = {
    "PREPARE_FOR_SUBMISSION",
    "DEVELOPER_REJECTED",
    "REJECTED",
    "METADATA_REJECTED",
    "INVALID_BINARY",
}
ASC_LIVE = {"READY_FOR_SALE", "READY_FOR_DISTRIBUTION"}
USER_AGENT = "arami-works-cd/1"


class NotesError(Exception):
    pass


# --- notes ------------------------------------------------------------------------------


def parse_version(text: str) -> tuple | None:
    m = VERSION.search(text or "")
    return tuple(int(g) for g in m.groups()) if m else None


def parse_changelog(text: str) -> dict:
    """{(major, minor, patch): {"en": [...], "ko": [...]}} for every `## X.Y.Z` section."""
    sections: dict = {}
    current = None
    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            current = sections.setdefault(
                parse_version(m.group(1)), {lang: [] for lang in LANGS}
            )
            continue
        s = STORE_LINE.match(line)
        if current is not None and s and s.group(1) in LANGS and s.group(2):
            current[s.group(1)].append(s.group(2))
    return sections


def collect(changelog: str, version: str, since: str | None) -> dict:
    """Store lines of every section after `since` up to `version`, oldest first, without
    repeats; with no `since`, this version's section only. A language with none gets its
    default."""
    top = parse_version(version)
    if top is None:
        raise NotesError(f"version {version!r} is not X.Y.Z")
    low = parse_version(since) if since else None
    sections = parse_changelog(changelog)
    picked = [
        v for v in sorted(sections) if v <= top and (v > low if low else v == top)
    ]
    notes = {}
    for lang in LANGS:
        lines: list = []
        for v in picked:
            for line in sections[v][lang]:
                if line not in lines:
                    lines.append(line)
        notes[lang] = lines
    return notes


def render(lines: list, lang: str, limit: int) -> tuple:
    """The store text for one language and whether lines were dropped to fit `limit`."""
    if not lines:
        return DEFAULTS[lang], False
    if len(lines) == 1 and len(lines[0]) <= limit:
        return lines[0], False
    text = ""
    for line in lines:
        bullet = f"• {line}"
        candidate = f"{text}\n{bullet}" if text else bullet
        if len(candidate) > limit:
            return (text or bullet[:limit]), True
        text = candidate
    return text, False


def lang_for(locale: str) -> str:
    """Korean for a ko locale, English for every other one."""
    return "ko" if locale.lower().startswith("ko") else "en"


def lint_text(name: str, text: str) -> list:
    """Problems with the store lines of one changeset file."""
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        body = parts[2] if len(parts) == 3 else ""
    problems = []
    seen: dict = {}
    first = next((ln for ln in body.splitlines() if ln.strip()), "")
    for line in body.splitlines():
        m = STORE_LINE.match(line)
        if not m:
            continue
        lang, value = m.group(1), m.group(2)
        if lang not in LANGS:
            problems.append(
                f"{name}: store-{lang} is not a store language ({', '.join(LANGS)})"
            )
            continue
        if lang in seen:
            problems.append(f"{name}: more than one store-{lang} line")
        seen[lang] = value
        if not value:
            problems.append(f"{name}: store-{lang} is empty")
        elif len(value) > LINE_LIMIT:
            problems.append(
                f"{name}: store-{lang} is {len(value)} characters (at most {LINE_LIMIT})"
            )
    if seen:
        if STORE_LINE.match(first):
            problems.append(
                f"{name}: start with the summary; the store lines come after it"
            )
        for lang in LANGS:
            if lang not in seen:
                problems.append(f"{name}: has store lines but no store-{lang}")
    return problems


# --- JWT --------------------------------------------------------------------------------


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def der_to_raw(der: bytes, size: int = 32) -> bytes:
    """An ECDSA DER signature (SEQUENCE of two INTEGERs) as JWS's raw r||s."""
    if len(der) < 8 or der[0] != 0x30:
        raise NotesError("openssl returned no ECDSA DER signature")
    i = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7F)
    out = b""
    for _ in range(2):
        if der[i] != 0x02:
            raise NotesError("malformed ECDSA DER signature")
        n = der[i + 1]
        value = der[i + 2 : i + 2 + n].lstrip(b"\x00")
        if len(value) > size:
            raise NotesError("ECDSA signature integer too long")
        out += value.rjust(size, b"\x00")
        i += 2 + n
    return out


def sign(alg: str, key_path: str, data: bytes) -> bytes:
    """RS256 or ES256 over `data` with the PEM key at key_path, through `openssl dgst`."""
    try:
        sig = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", key_path, "-binary"],
            input=data,
            capture_output=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        raise NotesError(f"openssl could not sign the {alg} token: {e}")
    return der_to_raw(sig) if alg == "ES256" else sig


def jwt(alg: str, key_path: str, claims: dict, kid: str = "") -> str:
    header = {"alg": alg, "typ": "JWT", **({"kid": kid} if kid else {})}
    head = b64url(json.dumps(header, separators=(",", ":")).encode())
    body = b64url(json.dumps(claims, separators=(",", ":")).encode())
    signing = f"{head}.{body}".encode()
    return f"{head}.{body}.{b64url(sign(alg, key_path, signing))}"


# --- HTTP -------------------------------------------------------------------------------


def http(method: str, url: str, token: str = "", body=None, form: dict | None = None):
    """One JSON call. Returns the decoded answer ({} for an empty one), raises NotesError."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:400]
        raise NotesError(
            f"{method} {url.split('?')[0]} answered HTTP {e.code}: {detail}"
        )
    except OSError as e:
        raise NotesError(f"{method} {url.split('?')[0]} failed: {e}")
    return json.loads(raw) if raw.strip() else {}


# --- Play -------------------------------------------------------------------------------


def play_token(account: dict, call=http) -> str:
    uri = account.get("token_uri") or "https://oauth2.googleapis.com/token"
    now = int(time.time())
    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp, "play.pem")
        key.write_text(account["private_key"])
        key.chmod(0o600)
        assertion = jwt(
            "RS256",
            str(key),
            {
                "iss": account["client_email"],
                "scope": PLAY_SCOPE,
                "aud": uri,
                "iat": now,
                "exp": now + 1800,
            },
        )
    answer = call(
        "POST",
        uri,
        form={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": assertion,
        },
    )
    if not answer.get("access_token"):
        raise NotesError("Google answered without an access token")
    return answer["access_token"]


def play_live_version(track: dict) -> str | None:
    """The newest version name live on a Play track (completed or rolling out)."""
    best = None
    for release in track.get("releases") or []:
        if release.get("status") not in ("completed", "inProgress"):
            continue
        v = parse_version(release.get("name", ""))
        if v and (best is None or v > best):
            best = v
    return ".".join(map(str, best)) if best else None


def play_notes(
    package: str,
    track_name: str,
    changelog: str,
    version: str,
    token: str,
    read_only: bool,
    log,
    call=http,
) -> dict:
    base = f"{PLAY_API}/{package}/edits"
    edit = call("POST", base, token, body={})["id"]
    committed = False
    try:
        try:
            live = play_live_version(
                call("GET", f"{base}/{edit}/tracks/production", token)
            )
        except NotesError as e:
            log(
                f"::warning::android: cannot read the production track ({e}); notes cover {version} only"
            )
            live = None
        notes = collect(changelog, version, live)
        listings = call("GET", f"{base}/{edit}/listings", token).get("listings") or []
        languages = [item["language"] for item in listings if item.get("language")] or [
            "en-US"
        ]
        track = call("GET", f"{base}/{edit}/tracks/{track_name}", token)
        releases = track.get("releases") or []
        newest = max(
            releases,
            key=lambda r: max(
                (int(c) for c in r.get("versionCodes") or [0]), default=0
            ),
            default=None,
        )
        if newest is None:
            raise NotesError(f"the {track_name} track has no release to annotate")
        texts = {}
        for lang in LANGS:
            text, cut = render(notes[lang], lang, LIMITS["android"])
            if cut:
                log(
                    f"::warning::android: {lang} notes cut to {LIMITS['android']} characters"
                )
            texts[lang] = text
        newest["releaseNotes"] = [
            {"language": language, "text": texts[lang_for(language)]}
            for language in languages
        ]
        result = {
            "live": live,
            "release": newest.get("name", ""),
            "languages": languages,
            "notes": texts,
        }
        if read_only:
            return result
        call("PUT", f"{base}/{edit}/tracks/{track_name}", token, body=track)
        call("POST", f"{base}/{edit}:commit", token)
        committed = True
        return result
    finally:
        if not committed:
            try:
                call("DELETE", f"{base}/{edit}", token)
            except NotesError:
                pass


# --- App Store Connect -----------------------------------------------------------------


def asc_token(key_path: str, key_id: str, issuer_id: str) -> str:
    now = int(time.time())
    return jwt(
        "ES256",
        key_path,
        {"iss": issuer_id, "iat": now, "exp": now + 1200, "aud": "appstoreconnect-v1"},
        kid=key_id,
    )


def asc_state(version: dict) -> str:
    attrs = version.get("attributes") or {}
    return attrs.get("appVersionState") or attrs.get("appStoreState") or ""


def ios_notes(
    app_id: str,
    changelog: str,
    version: str,
    token: str,
    read_only: bool,
    log,
    call=http,
) -> dict:
    versions = (
        call(
            "GET",
            f"{ASC_API}/apps/{app_id}/appStoreVersions?filter[platform]=IOS&limit=50",
            token,
        ).get("data")
        or []
    )
    live = None
    for v in versions:
        parsed = parse_version((v.get("attributes") or {}).get("versionString", ""))
        if asc_state(v) in ASC_LIVE and parsed and (live is None or parsed > live):
            live = parsed
    if live is None:
        return {
            "skipped": "the app has no live App Store version yet (a first release has no What's New)"
        }
    live_text = ".".join(map(str, live))
    editable = [v for v in versions if asc_state(v) in ASC_EDITABLE]
    target = next(
        (
            v
            for v in editable
            if (v.get("attributes") or {}).get("versionString") == version
        ),
        None,
    )
    if target is None and editable:
        other = (editable[0].get("attributes") or {}).get("versionString")
        return {
            "skipped": f"App Store version {other} is still being prepared; submit or remove it, then set {version}'s notes"
        }
    notes = collect(changelog, version, live_text)
    texts = {}
    for lang in LANGS:
        text, cut = render(notes[lang], lang, LIMITS["ios"])
        if cut:
            log(f"::warning::ios: {lang} notes cut to {LIMITS['ios']} characters")
        texts[lang] = text
    result = {"live": live_text, "notes": texts}
    if target is None:
        if read_only:
            return {**result, "would_create": version}
        target = call(
            "POST",
            f"{ASC_API}/appStoreVersions",
            token,
            body={
                "data": {
                    "type": "appStoreVersions",
                    "attributes": {"platform": "IOS", "versionString": version},
                    "relationships": {"app": {"data": {"type": "apps", "id": app_id}}},
                }
            },
        )["data"]
        result["created"] = version
    locs = (
        call(
            "GET",
            f"{ASC_API}/appStoreVersions/{target['id']}/appStoreVersionLocalizations",
            token,
        ).get("data")
        or []
    )
    result["locales"] = [
        (loc.get("attributes") or {}).get("locale", "") for loc in locs
    ]
    if read_only:
        return result
    for loc in locs:
        locale = (loc.get("attributes") or {}).get("locale", "")
        call(
            "PATCH",
            f"{ASC_API}/appStoreVersionLocalizations/{loc['id']}",
            token,
            body={
                "data": {
                    "type": "appStoreVersionLocalizations",
                    "id": loc["id"],
                    "attributes": {"whatsNew": texts[lang_for(locale)]},
                }
            },
        )
    return result


# --- CLI --------------------------------------------------------------------------------


def expo_config(environment: str) -> dict:
    out = subprocess.run(
        ["npx", "expo", "config", "--json", "--type", "public"],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
        env={**os.environ, "APP_ENV": environment},
    ).stdout
    return json.loads(out)


def _summary(lines: list) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as fh:
            fh.write("\n".join(lines) + "\n")


def _report(platform: str, version: str, result: dict) -> None:
    if "skipped" in result:
        line = f"- **{platform} store notes:** skipped, {result['skipped']}"
        print(line.split(":** ", 1)[1])
        _summary([line])
        return
    lines = [
        f"- **{platform} store notes** ({version}, since live {result.get('live') or 'none'}):"
    ]
    for lang in LANGS:
        text = result["notes"][lang].replace("\n", " / ")
        lines.append(f"  - {lang}: {text}")
    for line in lines:
        print(line)
    _summary(lines)


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="store_notes.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lint = sub.add_parser("lint")
    lint.add_argument("files", nargs="*")
    pre = sub.add_parser("preview")
    pre.add_argument("--version", required=True)
    pre.add_argument("--since", default="")
    pre.add_argument("--changelog", default="CHANGELOG.md")
    for name in ("android", "ios"):
        p = sub.add_parser(name)
        p.add_argument("--environment", required=True)
        p.add_argument("--eas-json", default="eas.json")
        p.add_argument("--changelog", default="CHANGELOG.md")
        p.add_argument("--version", default="")
        p.add_argument("--package", default="")
        p.add_argument("--read-only", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "lint":
        problems = []
        for f in args.files:
            problems += lint_text(f, Path(f).read_text())
        for problem in problems:
            print(f"::error::{problem}")
        if not problems:
            print(f"store lines ok in {len(args.files)} changeset(s)")
        return 1 if problems else 0

    try:
        changelog = Path(args.changelog).read_text()
    except OSError as e:
        print(f"::warning::cannot read {args.changelog}: {e}; using the default notes")
        changelog = ""

    if args.cmd == "preview":
        notes = collect(changelog, args.version, args.since or None)
        for lang in LANGS:
            print(f"[{lang}]")
            print(render(notes[lang], lang, LIMITS["android"])[0])
        return 0

    log = print
    try:
        eas = json.loads(Path(args.eas_json).read_text())
        submit = (eas.get("submit") or {}).get(args.environment) or {}
        version, package = args.version, args.package
        if not version or (args.cmd == "android" and not package):
            config = expo_config(args.environment)
            version = version or config["version"]
            package = package or (config.get("android") or {}).get("package", "")
        if args.cmd == "android":
            android = submit.get("android") or {}
            key = android.get("serviceAccountKeyPath", "")
            if not key or not Path(key).is_file():
                raise NotesError(
                    f"no Play service account key at {key or 'submit.' + args.environment + '.android.serviceAccountKeyPath'}"
                )
            if not package:
                raise NotesError("no android.package in the expo config")
            token = play_token(json.loads(Path(key).read_text()))
            result = play_notes(
                package,
                android.get("track") or "internal",
                changelog,
                version,
                token,
                args.read_only,
                log,
            )
        else:
            app_id = (submit.get("ios") or {}).get("ascAppId", "")
            key_path = os.environ.get("EXPO_ASC_API_KEY_PATH", "")
            key_id = os.environ.get("EXPO_ASC_KEY_ID", "")
            issuer = os.environ.get("EXPO_ASC_ISSUER_ID", "")
            if not app_id:
                raise NotesError(
                    f"eas.json submit.{args.environment}.ios has no ascAppId"
                )
            if not (key_path and key_id and issuer):
                raise NotesError(
                    "EXPO_ASC_API_KEY_PATH, EXPO_ASC_KEY_ID and EXPO_ASC_ISSUER_ID are needed"
                )
            token = asc_token(key_path, key_id, issuer)
            result = ios_notes(app_id, changelog, version, token, args.read_only, log)
    except (
        NotesError,
        OSError,
        ValueError,
        KeyError,
        subprocess.CalledProcessError,
    ) as e:
        print(f"::warning::{args.cmd}: store notes not set: {e}")
        _summary(
            [f"- **{args.cmd} store notes:** not set ({e}); fill What's new by hand"]
        )
        return 1
    if args.read_only:
        print(f"[read only] {json.dumps(result, ensure_ascii=False)}")
    _report(args.cmd, version, result)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
