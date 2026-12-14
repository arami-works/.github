import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auth_email

CONFIG = {
    "name": {"en": "Starlog", "ko": "스타로그"},
    "sender_name": "Starlog",
    "color": "#ee6560",
    "logo_url": "https://app.starlog.arami.so/icon.png",
    "site_url": {
        "develop": "https://develop.app.starlog.arami.so",
        "master": "https://app.starlog.arami.so",
    },
}


def config(**changes):
    cfg = json.loads(json.dumps(CONFIG))
    cfg.update(changes)
    return auth_email.validate(cfg)


class RenderTest(unittest.TestCase):
    def test_every_type_carries_the_code_and_no_link(self):
        patch = auth_email.build_patch(config(), "develop", "key")
        for kind in auth_email.TYPES:
            body = patch[f"mailer_templates_{kind}_content"]
            self.assertIn("{{ .Token }}", body)
            self.assertNotIn("ConfirmationURL", body)
            self.assertTrue(patch[f"mailer_subjects_{kind}"])

    def test_language_branch_defaults_to_english(self):
        body = auth_email.build_patch(config(), "develop", "key")[
            "mailer_templates_magic_link_content"
        ]
        self.assertTrue(body.startswith(auth_email.BRANCH))
        ko, en = body.split("{{ else }}")
        self.assertIn("스타로그에서 아래 코드를 입력해 로그인하세요.", ko)
        self.assertIn("Enter this code in Starlog to sign in.", en)
        self.assertTrue(en.endswith("{{ end }}"))

    def test_subject_branches_too(self):
        subject = auth_email.build_patch(config(), "develop", "key")[
            "mailer_subjects_magic_link"
        ]
        self.assertEqual(
            subject,
            auth_email.BRANCH
            + "스타로그 로그인 코드{{ else }}Your Starlog sign-in code{{ end }}",
        )

    def test_branch_prefers_the_request_language(self):
        branch = auth_email.BRANCH
        self.assertIn(
            '(eq (printf "%v" .RedirectTo) (printf "%s?locale=ko" .SiteURL))', branch
        )
        self.assertIn(
            '(ne (printf "%v" .RedirectTo) (printf "%s?locale=en" .SiteURL))', branch
        )
        self.assertIn('(eq (printf "%v" .Data.locale) "ko")', branch)

    def test_logo_or_wordmark(self):
        with_logo = auth_email.render_body(config(), "magic_link", "en")
        self.assertIn('<img src="https://app.starlog.arami.so/icon.png"', with_logo)
        row = with_logo[
            with_logo.index("<tr>", with_logo.index("<img") - 200) : with_logo.index(
                "</tr>", with_logo.index("<img")
            )
        ]
        self.assertLess(
            row.index("<img"),
            row.index(">Starlog<"),
            "logo sits left of the name, same row",
        )
        cfg = dict(CONFIG)
        cfg.pop("logo_url")
        without = auth_email.render_body(auth_email.validate(cfg), "magic_link", "en")
        self.assertNotIn("<img", without)
        self.assertIn("color:#ee6560", without)

    def test_korean_name_falls_back_to_english(self):
        cfg = config(name={"en": "AramiClaw"})
        self.assertIn("AramiClaw에서", auth_email.render_body(cfg, "magic_link", "ko"))

    def test_text_override(self):
        cfg = config(text={"en": {"magic_link": {"lead": "Type this into Starlog."}}})
        self.assertIn(
            "Type this into Starlog.", auth_email.render_body(cfg, "magic_link", "en")
        )

    def test_values_are_escaped(self):
        cfg = config(name={"en": "A<b>"})
        self.assertIn("A&lt;b&gt;", auth_email.render_body(cfg, "magic_link", "en"))


class ValidateTest(unittest.TestCase):
    def bad(self, **changes):
        with self.assertRaises(auth_email.ConfigError):
            config(**changes)

    def test_rejects_bad_values(self):
        self.bad(color="red")
        self.bad(logo_url="http://insecure.example/icon.png")
        self.bad(site_url={"develop": "https://d.example"})
        self.bad(name={"ko": "이름"})
        self.bad(sender_name="")
        self.bad(text={"en": {"magic_link": {"lead": "{{ .ConfirmationURL }}"}}})
        self.bad(text={"fr": {}})
        self.bad(text={"en": {"signup": {}}})

    def test_scheme_site_url_is_allowed(self):
        self.assertEqual(
            config(site_url={"develop": "arami://", "master": "arami://"})["site_url"][
                "master"
            ],
            "arami://",
        )


class PatchTest(unittest.TestCase):
    def test_smtp_fields(self):
        patch = auth_email.build_patch(config(), "develop", "re_123")
        self.assertEqual(patch["smtp_host"], "smtp.resend.com")
        self.assertEqual(patch["smtp_port"], "465")
        self.assertEqual(patch["smtp_user"], "resend")
        self.assertEqual(patch["smtp_pass"], "re_123")
        self.assertEqual(patch["smtp_admin_email"], "no-reply@arami.so")
        self.assertEqual(patch["smtp_sender_name"], "Starlog (Dev)")
        self.assertEqual(patch["site_url"], "https://develop.app.starlog.arami.so")

    def test_master_sender_has_no_suffix(self):
        patch = auth_email.build_patch(config(), "master", "re_123")
        self.assertEqual(patch["smtp_sender_name"], "Starlog")
        self.assertEqual(patch["site_url"], "https://app.starlog.arami.so")

    def test_only_email_fields(self):
        patch = auth_email.build_patch(config(), "master", "k")
        for field in patch:
            self.assertTrue(
                field.startswith(("smtp_", "mailer_subjects_", "mailer_templates_"))
                or field == "site_url",
                field,
            )

    def test_unknown_environment(self):
        with self.assertRaises(auth_email.ConfigError):
            auth_email.build_patch(config(), "staging", "k")


class SyncTest(unittest.TestCase):
    def test_patch_then_read_back(self):
        patch = auth_email.build_patch(config(), "develop", "secret")
        calls = []

        def http(method, url, token, body=None):
            calls.append((method, url, token, body))
            remote = {k: v for k, v in patch.items() if k != "smtp_pass"}
            remote["smtp_pass"] = None
            return remote

        changed = auth_email.sync(patch, "abcref", "tok", http)
        self.assertEqual([c[0] for c in calls], ["PATCH", "GET"])
        self.assertEqual(
            calls[0][1], "https://api.supabase.com/v1/projects/abcref/config/auth"
        )
        self.assertEqual(calls[0][3], patch)
        self.assertNotIn("smtp_pass", changed)

    def test_read_back_mismatch_fails(self):
        patch = auth_email.build_patch(config(), "develop", "secret")

        def http(method, url, token, body=None):
            return {**patch, "smtp_sender_name": "Supabase Auth"}

        with self.assertRaisesRegex(auth_email.SyncError, "smtp_sender_name"):
            auth_email.sync(patch, "ref", "tok", http)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "email.json"
        self.path.write_text(json.dumps(CONFIG))

    def tearDown(self):
        self.dir.cleanup()

    def run_cli(self, *args, env=None):
        out = io.StringIO()
        with mock.patch.dict(os.environ, env or {}, clear=True), redirect_stdout(out):
            code = auth_email.main(list(args))
        return code, out.getvalue()

    def test_sync_without_key_fails_before_writing(self):
        with mock.patch.object(auth_email, "http_json") as http:
            code, _ = self.run_cli(
                "sync",
                "--email-json",
                str(self.path),
                "--environment",
                "develop",
                env={"SUPABASE_ACCESS_TOKEN": "t", "SUPABASE_PROJECT_REF": "r"},
            )
        self.assertEqual(code, 1)
        http.assert_not_called()

    def test_dry_run_prints_field_names_only(self):
        with mock.patch.object(auth_email, "http_json") as http:
            code, out = self.run_cli(
                "sync",
                "--email-json",
                str(self.path),
                "--environment",
                "master",
                "--dry-run",
                env={"RESEND_SMTP_KEY": "re_secret"},
            )
        self.assertEqual(code, 0)
        http.assert_not_called()
        self.assertIn("mailer_templates_magic_link_content", out)
        self.assertNotIn("re_secret", out)

    def test_sync_never_prints_the_key(self):
        def fake(method, url, token, body=None):
            if method == "PATCH":
                fake.sent = body
            return {k: v for k, v in fake.sent.items() if k != "smtp_pass"}

        with mock.patch.object(auth_email, "http_json", side_effect=fake):
            code, out = self.run_cli(
                "sync",
                "--email-json",
                str(self.path),
                "--environment",
                "develop",
                env={
                    "RESEND_SMTP_KEY": "re_secret",
                    "SUPABASE_ACCESS_TOKEN": "t",
                    "SUPABASE_PROJECT_REF": "r",
                },
            )
        self.assertEqual(code, 0)
        self.assertNotIn("re_secret", out)
        self.assertIn("synced", out)

    def test_render_hides_the_key(self):
        code, out = self.run_cli(
            "render",
            "--email-json",
            str(self.path),
            "--environment",
            "develop",
            env={"RESEND_SMTP_KEY": "re_secret"},
        )
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertNotIn("smtp_pass", data)
        self.assertEqual(data["smtp_sender_name"], "Starlog (Dev)")


if __name__ == "__main__":
    unittest.main()
