#!/usr/bin/env python3
"""Branded Supabase auth emails (INF-2422). Python stdlib only.

  auth_email.py render --email-json supabase/email.json --environment develop|master
  auth_email.py sync   --email-json supabase/email.json --environment develop|master [--dry-run]

Builds the six auth emails (confirmation, invite, magic_link, recovery, email_change,
reauthentication) from templates/email/layout.html, the default copy in
templates/email/copy.json and the app's email.json, then PATCHes only these fields of the
project's auth config through the Supabase Management API: the SMTP settings (Resend, from
no-reply@arami.so, sender "<sender_name>" plus " (Dev)" on develop), each type's subject
and template, and site_url. Every other auth setting is left alone.

Every email carries the 6-digit code ({{ .Token }}) and no link (D9). Each subject and body
holds a Korean and an English version behind a Go template branch: the language the app
asked for in this request (emailRedirectTo "<site_url>?locale=ko|en", INF-2431), else the
user's user_metadata.locale ("ko" gets Korean), else English (D6).

email.json:
  name         {"en": "...", "ko": "..."}   ko optional, defaults to en
  sender_name  display name of the sender
  color        #rrggbb, the wordmark color
  logo_url     optional https URL of the logo shown above the name
  site_url     {"develop": "...", "master": "..."}  an https URL or an app scheme (arami://)
  text         optional {"en"|"ko": {"footer": "...", "<type>": {"subject", "lead"}}};
               "{name}" in a value becomes the app name

Secrets come from the environment, never argv, and are never printed:
  RESEND_SMTP_KEY        the project's Resend API key (SMTP password)
  SUPABASE_ACCESS_TOKEN  Management API token
  SUPABASE_PROJECT_REF   the project (or branch) ref
`render` prints the patch without smtp_pass. `sync --dry-run` prints the field names and
sends nothing. `sync` reads the config back after the PATCH and fails if a field it sent
differs (smtp_pass is not returned, so it is not compared).
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from string import Template

TYPES = (
    "confirmation",
    "invite",
    "magic_link",
    "recovery",
    "email_change",
    "reauthentication",
)
LANGS = ("en", "ko")
ENVIRONMENTS = ("develop", "master")
SENDER = "no-reply@arami.so"
SMTP = {"smtp_host": "smtp.resend.com", "smtp_port": "465", "smtp_user": "resend"}
API = "https://api.supabase.com/v1/projects/{ref}/config/auth"
# The language asked for in this request (the app sends emailRedirectTo "<site_url>?locale=<ko|en>",
# which Supabase always accepts, since it matches site_url's scheme and host) wins; without one,
# the saved user_metadata.locale; else English (INF-2431, replaces INF-2422 D5). printf "%v" keeps
# a missing key or nil metadata from failing the comparison.
BRANCH = (
    '{{ if or (eq (printf "%v" .RedirectTo) (printf "%s?locale=ko" .SiteURL)) '
    '(and (ne (printf "%v" .RedirectTo) (printf "%s?locale=en" .SiteURL)) '
    '(eq (printf "%v" .Data.locale) "ko")) }}'
)
SECRET_FIELDS = ("smtp_pass",)

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "email"
FONT = "-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Segoe UI',Roboto,sans-serif"


class ConfigError(ValueError):
    pass


class SyncError(RuntimeError):
    pass


def _layout() -> Template:
    return Template((TEMPLATES / "layout.html").read_text(encoding="utf-8"))


def _copy() -> dict:
    return json.loads((TEMPLATES / "copy.json").read_text(encoding="utf-8"))


def _text(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where} must be a non-empty string")
    if "{{" in value or "}}" in value:
        raise ConfigError(f"{where} must not contain template tags")
    return value


def validate(cfg: dict) -> dict:
    """Check email.json and return it with defaults filled in."""
    if not isinstance(cfg, dict):
        raise ConfigError("email.json must be an object")
    name = cfg.get("name")
    if not isinstance(name, dict) or "en" not in name:
        raise ConfigError("name must be an object with at least en")
    names = {"en": _text(name["en"], "name.en")}
    names["ko"] = _text(name["ko"], "name.ko") if "ko" in name else names["en"]
    color = cfg.get("color", "")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(color)):
        raise ConfigError("color must be #rrggbb")
    logo = cfg.get("logo_url")
    if logo is not None and not re.fullmatch(r"https://[^\s\"'<>]+", str(logo)):
        raise ConfigError("logo_url must be an https URL")
    site = cfg.get("site_url")
    if not isinstance(site, dict) or any(env not in site for env in ENVIRONMENTS):
        raise ConfigError("site_url must name develop and master")
    for env in ENVIRONMENTS:
        if not re.fullmatch(
            r"(https://|[a-z][a-z0-9+.-]*://)[^\s\"'<>]*", str(site[env])
        ):
            raise ConfigError(f"site_url.{env} must be an https URL or an app scheme")
    text = cfg.get("text", {})
    if not isinstance(text, dict):
        raise ConfigError("text must be an object")
    for lang, entries in text.items():
        if lang not in LANGS:
            raise ConfigError(
                f"text.{lang}: language must be one of {', '.join(LANGS)}"
            )
        for key, value in entries.items():
            if key == "footer":
                _text(value, f"text.{lang}.footer")
                continue
            if key not in TYPES:
                raise ConfigError(f"text.{lang}.{key}: unknown email type")
            for field, item in value.items():
                if field not in ("subject", "lead"):
                    raise ConfigError(
                        f"text.{lang}.{key}.{field}: only subject and lead"
                    )
                _text(item, f"text.{lang}.{key}.{field}")
    return {
        "name": names,
        "sender_name": _text(cfg.get("sender_name"), "sender_name"),
        "color": color,
        "logo_url": logo,
        "site_url": {env: site[env] for env in ENVIRONMENTS},
        "text": text,
    }


def _phrase(cfg: dict, kind: str, lang: str, field: str) -> str:
    own = cfg["text"].get(lang, {})
    value = own.get("footer") if kind == "footer" else own.get(kind, {}).get(field)
    if value is None:
        defaults = _copy()[lang]
        value = defaults["footer"] if kind == "footer" else defaults[kind][field]
    return value.replace("{name}", cfg["name"][lang])


def subject(cfg: dict, kind: str, lang: str) -> str:
    return _phrase(cfg, kind, lang, "subject")


def render_body(cfg: dict, kind: str, lang: str) -> str:
    name = html.escape(cfg["name"][lang])
    color = cfg["color"]
    header = f'<div style="font-family:{FONT};font-size:20px;font-weight:700;color:{color};">{name}</div>'
    if cfg["logo_url"]:
        logo = html.escape(cfg["logo_url"], quote=True)
        header = (
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
            '<td style="vertical-align:middle;padding:0 12px 0 0;">'
            f'<img src="{logo}" alt="" width="40" height="40" '
            'style="display:block;border:0;border-radius:10px;" /></td>'
            f'<td style="vertical-align:middle;">{header}</td></tr></table>'
        )
    return _layout().substitute(
        lang=lang,
        subject=html.escape(subject(cfg, kind, lang)),
        header=header,
        lead=html.escape(_phrase(cfg, kind, lang, "lead")),
        footer=html.escape(_phrase(cfg, "footer", lang, "")),
        name=name,
    )


def _branch(ko: str, en: str) -> str:
    return f"{BRANCH}{ko}{{{{ else }}}}{en}{{{{ end }}}}"


def build_patch(cfg: dict, environment: str, smtp_key: str) -> dict:
    if environment not in ENVIRONMENTS:
        raise ConfigError(f"environment must be one of {', '.join(ENVIRONMENTS)}")
    sender = cfg["sender_name"] + (" (Dev)" if environment == "develop" else "")
    patch = {
        **SMTP,
        "smtp_pass": smtp_key,
        "smtp_admin_email": SENDER,
        "smtp_sender_name": sender,
        "site_url": cfg["site_url"][environment],
    }
    for kind in TYPES:
        patch[f"mailer_subjects_{kind}"] = _branch(
            subject(cfg, kind, "ko"), subject(cfg, kind, "en")
        )
        patch[f"mailer_templates_{kind}_content"] = _branch(
            render_body(cfg, kind, "ko"), render_body(cfg, kind, "en")
        )
    return patch


def http_json(method: str, url: str, token: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "arami-works-auth-email")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:300]
        raise SyncError(f"{method} auth config: HTTP {err.code}: {detail}") from None


def sync(patch: dict, ref: str, token: str, http: Callable | None = None) -> list[str]:
    """PATCH the fields, read them back, return the names that were sent."""
    http = http or http_json
    url = API.format(ref=ref)
    http("PATCH", url, token, patch)
    remote = http("GET", url, token)
    wrong = sorted(
        k
        for k, v in patch.items()
        if k not in SECRET_FIELDS and str(remote.get(k)) != str(v)
    )
    if wrong:
        raise SyncError(f"auth config did not take: {', '.join(wrong)}")
    return sorted(k for k in patch if k not in SECRET_FIELDS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("render", "sync"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--email-json", required=True)
        cmd.add_argument("--environment", required=True, choices=ENVIRONMENTS)
        if name == "sync":
            cmd.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    try:
        cfg = validate(json.loads(Path(args.email_json).read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ConfigError) as err:
        print(f"::error::{args.email_json}: {err}")
        return 1

    key = os.environ.get("RESEND_SMTP_KEY", "")
    patch = build_patch(cfg, args.environment, key)
    public = {k: v for k, v in patch.items() if k not in SECRET_FIELDS}

    if args.command == "render":
        print(json.dumps(public, ensure_ascii=False, indent=2))
        return 0

    if args.dry_run:
        print(
            f"[dry run] PATCH auth config ({args.environment}): {', '.join(sorted(public))}, smtp_pass"
        )
        return 0

    token = os.environ.get("SUPABASE_ACCESS_TOKEN", "")
    ref = os.environ.get("SUPABASE_PROJECT_REF", "")
    missing = [
        n
        for n, v in (
            ("RESEND_SMTP_KEY", key),
            ("SUPABASE_ACCESS_TOKEN", token),
            ("SUPABASE_PROJECT_REF", ref),
        )
        if not v
    ]
    if missing:
        print(
            f"::error::auth email sync needs {', '.join(missing)} in the {args.environment} environment"
        )
        return 1
    try:
        fields = sync(patch, ref, token)
    except SyncError as err:
        print(f"::error::{err}")
        return 1
    print(
        f"auth email synced ({args.environment}, sender {patch['smtp_sender_name']} <{SENDER}>): {len(fields) + 1} fields"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
