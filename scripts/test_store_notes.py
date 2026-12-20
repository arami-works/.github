"""Tests for store_notes (INF-2538). Run: python3 -m unittest scripts/test_store_notes.py"""

import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import store_notes

# What changelog-github writes: the summary after "Thanks ...! - ", the rest indented.
CHANGELOG = """# starlog

## 1.10.2

### Patch Changes

- [#390](https://github.com/arami-works/starlog/pull/390) [`abc1234`](https://x) Thanks [@cheunjm](https://github.com/cheunjm)! - Cluster the map pins.

  store-en: The map opens faster when many places are saved.
  store-ko: 저장한 장소가 많아도 지도가 더 빨리 열려요.

- [#391](https://x) Thanks [@cheunjm](https://x)! - Cover every branch in unit tests.

## 1.10.1

### Patch Changes

- [#380](https://x) Thanks [@cheunjm](https://x)! - Fix the visit date.

  store-en: Visit dates no longer shift by a day.
  store-ko: 방문 날짜가 하루씩 밀리지 않아요.

## 1.10.0

### Minor Changes

- [#369](https://x) Thanks [@cheunjm](https://x)! - Move to Feature-Sliced Design.

  store-en: The map opens faster when many places are saved.
  store-ko: 저장한 장소가 많아도 지도가 더 빨리 열려요.
"""

EN_BOTH = (
    "• Visit dates no longer shift by a day.\n"
    "• The map opens faster when many places are saved."
)
KO_BOTH = (
    "• 방문 날짜가 하루씩 밀리지 않아요.\n• 저장한 장소가 많아도 지도가 더 빨리 열려요."
)


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class NotesTest(unittest.TestCase):
    def test_parses_indented_store_lines_per_section(self):
        sections = store_notes.parse_changelog(CHANGELOG)
        self.assertEqual(
            sections[(1, 10, 2)]["en"],
            ["The map opens faster when many places are saved."],
        )
        self.assertEqual(
            sections[(1, 10, 1)]["ko"], ["방문 날짜가 하루씩 밀리지 않아요."]
        )

    def test_collects_every_section_after_the_live_version_without_repeats(self):
        notes = store_notes.collect(CHANGELOG, "1.10.2", "1.10.0")
        self.assertEqual(
            notes["en"],
            [
                "Visit dates no longer shift by a day.",
                "The map opens faster when many places are saved.",
            ],
        )

    def test_without_a_live_version_only_this_version_counts(self):
        notes = store_notes.collect(CHANGELOG, "1.10.1", None)
        self.assertEqual(notes["en"], ["Visit dates no longer shift by a day."])

    def test_a_release_without_lines_gets_the_defaults(self):
        notes = store_notes.collect("## 2.0.0\n\n- plain entry\n", "2.0.0", None)
        self.assertEqual(notes, {"en": [], "ko": []})
        self.assertEqual(
            store_notes.render([], "ko", 500), (store_notes.DEFAULTS["ko"], False)
        )

    def test_a_newer_section_than_the_release_is_ignored(self):
        notes = store_notes.collect(CHANGELOG, "1.10.1", "1.10.0")
        self.assertEqual(notes["en"], ["Visit dates no longer shift by a day."])

    def test_render_bullets_several_lines_and_cuts_to_the_limit(self):
        text, cut = store_notes.render(["a" * 10, "b" * 10], "en", 500)
        self.assertEqual(text, f"• {'a' * 10}\n• {'b' * 10}")
        self.assertFalse(cut)
        text, cut = store_notes.render(["a" * 10, "b" * 10], "en", 15)
        self.assertEqual(text, f"• {'a' * 10}")
        self.assertTrue(cut)
        self.assertEqual(store_notes.render(["one"], "en", 500), ("one", False))

    def test_locales_map_to_korean_or_english(self):
        self.assertEqual(store_notes.lang_for("ko-KR"), "ko")
        self.assertEqual(store_notes.lang_for("ko"), "ko")
        self.assertEqual(store_notes.lang_for("en-US"), "en")
        self.assertEqual(store_notes.lang_for("ja"), "en")

    def test_bad_version(self):
        with self.assertRaises(store_notes.NotesError):
            store_notes.collect(CHANGELOG, "next", None)


class LintTest(unittest.TestCase):
    def lint(self, body):
        return store_notes.lint_text("x.md", f'---\n"starlog": patch\n---\n\n{body}\n')

    def test_a_pair_after_the_summary_passes(self):
        self.assertEqual(
            self.lint("Fix it.\n\nstore-en: Fixed.\nstore-ko: 고쳤어요."), []
        )

    def test_no_store_lines_passes(self):
        self.assertEqual(self.lint("Cover every branch."), [])
        self.assertEqual(store_notes.lint_text("e.md", "---\n---\n"), [])

    def test_a_lone_line_fails(self):
        self.assertIn(
            "x.md: has store lines but no store-ko",
            self.lint("Fix.\n\nstore-en: Fixed."),
        )

    def test_empty_long_unknown_and_repeated_lines_fail(self):
        problems = self.lint(
            "Fix.\n\nstore-en:\nstore-ko: "
            + "가" * 501
            + "\nstore-ja: x\nstore-en: again"
        )
        joined = "\n".join(problems)
        self.assertIn("store-en is empty", joined)
        self.assertIn("store-ko is 501 characters", joined)
        self.assertIn("store-ja is not a store language", joined)
        self.assertIn("more than one store-en line", joined)

    def test_store_lines_before_the_summary_fail(self):
        problems = self.lint("store-en: Fixed.\nstore-ko: 고쳤어요.")
        self.assertIn(
            "x.md: start with the summary; the store lines come after it", problems
        )


@unittest.skipUnless(shutil.which("openssl"), "needs openssl")
class JwtTest(unittest.TestCase):
    def key(self, *args):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        path = Path(tmp, "key.pem")
        subprocess.run(
            ["openssl", "genpkey", *args, "-out", str(path)],
            check=True,
            capture_output=True,
        )
        return str(path)

    def test_es256_token_has_a_raw_64_byte_signature_and_the_claims(self):
        key = self.key("-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256")
        token = store_notes.asc_token(key, "KEY123", "issuer-1")
        head, body, sig = token.split(".")
        self.assertEqual(
            json.loads(b64url_decode(head)),
            {"alg": "ES256", "typ": "JWT", "kid": "KEY123"},
        )
        claims = json.loads(b64url_decode(body))
        self.assertEqual(claims["aud"], "appstoreconnect-v1")
        self.assertEqual(claims["iss"], "issuer-1")
        self.assertLessEqual(claims["exp"] - claims["iat"], 1200)
        self.assertEqual(len(b64url_decode(sig)), 64)

    def test_rs256_signature_verifies(self):
        key = self.key("-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048")
        token = store_notes.jwt("RS256", key, {"iss": "a"})
        head, body, sig = token.split(".")
        tmp = Path(key).parent
        pub = tmp / "pub.pem"
        subprocess.run(
            ["openssl", "pkey", "-in", key, "-pubout", "-out", str(pub)],
            check=True,
            capture_output=True,
        )
        (tmp / "data").write_bytes(f"{head}.{body}".encode())
        (tmp / "sig").write_bytes(b64url_decode(sig))
        result = subprocess.run(
            [
                "openssl",
                "dgst",
                "-sha256",
                "-verify",
                str(pub),
                "-signature",
                str(tmp / "sig"),
                str(tmp / "data"),
            ],
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_der_to_raw_pads_and_strips(self):
        der = bytes([0x30, 0x07, 0x02, 0x02, 0x00, 0x81, 0x02, 0x01, 0x05])
        raw = store_notes.der_to_raw(der, size=2)
        self.assertEqual(raw, bytes([0x00, 0x81, 0x00, 0x05]))
        with self.assertRaises(store_notes.NotesError):
            store_notes.der_to_raw(b"\x31\x00\x00\x00\x00\x00\x00\x00")


class FakeApi:
    """Records calls; answers by (method, url suffix) from `routes`."""

    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, method, url, token="", body=None, form=None):
        self.calls.append((method, url, body))
        for (m, suffix), answer in self.routes.items():
            if m == method and url.split("?")[0].endswith(suffix):
                if isinstance(answer, Exception):
                    raise answer
                return answer
        return {}

    def methods(self):
        return [m for m, _, _ in self.calls]


class PlayTest(unittest.TestCase):
    def routes(self, **over):
        routes = {
            ("POST", "/edits"): {"id": "E1"},
            ("GET", "/tracks/production"): {
                "releases": [
                    {"name": "1010001 (1.10.0)", "status": "completed"},
                    {"name": "1009001 (1.9.0)", "status": "completed"},
                    {"name": "1010002 (1.10.1)", "status": "draft"},
                ]
            },
            ("GET", "/listings"): {
                "listings": [{"language": "en-US"}, {"language": "ko-KR"}]
            },
            ("GET", "/tracks/internal"): {
                "track": "internal",
                "releases": [
                    {
                        "name": "1010001 (1.10.0)",
                        "versionCodes": ["1010001"],
                        "status": "completed",
                    },
                    {
                        "name": "1010003 (1.10.2)",
                        "versionCodes": ["1010003"],
                        "status": "completed",
                    },
                ],
            },
        }
        for key, value in over.items():
            routes[key] = value
        return routes

    def notes(self, api, read_only=False, log=print):
        return store_notes.play_notes(
            "so.arami.starlog.app",
            "internal",
            CHANGELOG,
            "1.10.2",
            "T",
            read_only,
            log,
            api,
        )

    def test_annotates_the_newest_internal_release_and_commits(self):
        api = FakeApi(self.routes())
        result = self.notes(api)
        self.assertEqual(result["live"], "1.10.0")
        self.assertEqual(result["release"], "1010003 (1.10.2)")
        put = next(b for m, _, b in api.calls if m == "PUT")
        self.assertEqual(
            put["releases"][1]["releaseNotes"],
            [
                {"language": "en-US", "text": EN_BOTH},
                {"language": "ko-KR", "text": KO_BOTH},
            ],
        )
        self.assertNotIn("releaseNotes", put["releases"][0])
        self.assertTrue(api.calls[-1][1].endswith("/E1:commit"))
        self.assertNotIn("DELETE", api.methods())

    def test_read_only_deletes_the_edit_without_writing(self):
        api = FakeApi(self.routes())
        self.notes(api, read_only=True)
        self.assertNotIn("PUT", api.methods())
        self.assertEqual(api.methods()[-1], "DELETE")

    def test_unreadable_production_track_covers_this_version_only(self):
        routes = self.routes()
        routes[("GET", "/tracks/production")] = store_notes.NotesError("404")
        logs = []
        result = self.notes(FakeApi(routes), read_only=True, log=logs.append)
        self.assertIsNone(result["live"])
        self.assertEqual(
            result["notes"]["en"], "The map opens faster when many places are saved."
        )
        self.assertIn("cannot read the production track", logs[0])

    def test_empty_track_fails_and_discards_the_edit(self):
        routes = self.routes()
        routes[("GET", "/tracks/internal")] = {"releases": []}
        api = FakeApi(routes)
        with self.assertRaises(store_notes.NotesError):
            self.notes(api)
        self.assertEqual(api.methods()[-1], "DELETE")


class IosTest(unittest.TestCase):
    def versions(self, *items):
        return {
            ("GET", "/appStoreVersions"): {
                "data": [
                    {
                        "id": vid,
                        "attributes": {"versionString": v, "appVersionState": s},
                    }
                    for vid, v, s in items
                ]
            },
            ("GET", "/appStoreVersionLocalizations"): {
                "data": [
                    {"id": "L1", "attributes": {"locale": "en-US"}},
                    {"id": "L2", "attributes": {"locale": "ko"}},
                ]
            },
        }

    def notes(self, api, read_only=False):
        return store_notes.ios_notes(
            "APP", CHANGELOG, "1.10.2", "T", read_only, print, api
        )

    def test_fills_whats_new_on_every_locale_of_the_version_being_prepared(self):
        api = FakeApi(
            self.versions(
                ("V1", "1.10.0", "READY_FOR_DISTRIBUTION"),
                ("V2", "1.10.2", "PREPARE_FOR_SUBMISSION"),
            )
        )
        result = self.notes(api)
        self.assertEqual(result["live"], "1.10.0")
        patches = [(u.split("/")[-1], b) for m, u, b in api.calls if m == "PATCH"]
        self.assertEqual([p[0] for p in patches], ["L1", "L2"])
        self.assertEqual(patches[0][1]["data"]["attributes"]["whatsNew"], EN_BOTH)
        self.assertEqual(patches[1][1]["data"]["attributes"]["whatsNew"], KO_BOTH)
        self.assertNotIn("POST", api.methods())

    def test_creates_the_version_when_none_is_being_prepared(self):
        routes = self.versions(("V1", "1.10.0", "READY_FOR_SALE"))
        routes[("POST", "/appStoreVersions")] = {"data": {"id": "V3"}}
        api = FakeApi(routes)
        result = self.notes(api)
        self.assertEqual(result["created"], "1.10.2")
        post = next(b for m, _, b in api.calls if m == "POST")
        self.assertEqual(post["data"]["attributes"]["versionString"], "1.10.2")
        gets = [u for m, u, _ in api.calls if m == "GET"]
        self.assertIn("/appStoreVersions/V3/", gets[-1])

    def test_read_only_creates_nothing(self):
        api = FakeApi(self.versions(("V1", "1.10.0", "READY_FOR_SALE")))
        result = self.notes(api, read_only=True)
        self.assertEqual(result["would_create"], "1.10.2")
        self.assertEqual(api.methods(), ["GET"])

    def test_first_release_is_skipped(self):
        api = FakeApi(self.versions(("V1", "1.10.0", "WAITING_FOR_REVIEW")))
        result = self.notes(api)
        self.assertIn("no live App Store version", result["skipped"])
        self.assertEqual(api.methods(), ["GET"])

    def test_another_version_being_prepared_is_left_alone(self):
        api = FakeApi(
            self.versions(
                ("V1", "1.9.0", "READY_FOR_SALE"),
                ("V2", "1.10.0", "PREPARE_FOR_SUBMISSION"),
            )
        )
        result = self.notes(api)
        self.assertIn("1.10.0 is still being prepared", result["skipped"])
        self.assertEqual(api.methods(), ["GET"])


class CliTest(unittest.TestCase):
    def test_lint_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp, "good.md")
            good.write_text(
                '---\n"a": patch\n---\n\nFix.\n\nstore-en: Fixed.\nstore-ko: 고쳤어요.\n'
            )
            bad = Path(tmp, "bad.md")
            bad.write_text('---\n"a": patch\n---\n\nFix.\n\nstore-en: Fixed.\n')
            self.assertEqual(store_notes.main(["lint", str(good)]), 0)
            self.assertEqual(store_notes.main(["lint", str(good), str(bad)]), 1)

    def test_ios_without_a_key_warns_and_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            eas = Path(tmp, "eas.json")
            eas.write_text(
                json.dumps({"submit": {"master": {"ios": {"ascAppId": "1"}}}})
            )
            code = store_notes.main(
                [
                    "ios",
                    "--environment",
                    "master",
                    "--eas-json",
                    str(eas),
                    "--version",
                    "1.0.1",
                    "--changelog",
                    str(Path(tmp, "missing.md")),
                ]
            )
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
