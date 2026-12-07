"""Tests for update_policy. Run: python3 -m unittest scripts/test_update_policy.py"""

import copy
import gzip
import io
import sys
import urllib.error
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import update_policy as up  # noqa: E402


def template(testers=True, min_default="1.0", min_testers=None, rec_default="0.0"):
    min_param = {"defaultValue": {"value": min_default}, "valueType": "STRING"}
    if min_testers is not None:
        min_param["conditionalValues"] = {"testers": {"value": min_testers}}
    return {
        "conditions": [{"name": "testers", "expression": "true"}] if testers else [],
        "parameters": {
            "min_version": min_param,
            "recommended_version": {
                "defaultValue": {"value": rec_default},
                "valueType": "STRING",
            },
            "other": {"defaultValue": {"value": "keep"}},
        },
        "version": {"versionNumber": "7"},
    }


def play_track(*releases):
    return {"track": "production", "releases": list(releases)}


def release(status, *codes):
    return {"status": status, "versionCodes": [str(c) for c in codes]}


def apple(version):
    return {"resultCount": 1, "results": [{"version": version}]}


class Fakes:
    """Injected I/O: records what was written, answers the store lookups."""

    def __init__(self, tpl=None, play=None, store=None, etag='"e1"'):
        self.tpl = tpl if tpl is not None else template()
        self.etag = etag
        self.play = (
            play if play is not None else play_track(release("completed", 2_005_000))
        )
        self.store = store if store is not None else apple("2.0.1")
        self.puts = []
        self.summary = []
        self.play_calls = 0
        self.apple_calls = 0

    def deps(self, with_play=True):
        def put(tpl, etag):
            self.puts.append((tpl, etag))
            new = copy.deepcopy(tpl)
            new["version"] = {"versionNumber": "8"}
            return new

        def list_track():
            self.play_calls += 1
            return self.play

        def lookup():
            self.apple_calls += 1
            return self.store

        return up.Deps(
            fetch=lambda: (copy.deepcopy(self.tpl), self.etag),
            put=put,
            play_track=list_track if with_play else None,
            apple_lookup=lookup,
            summary=self.summary.append,
        )


def cfg(mode="force", version="2.0", audience="everyone", dry_run=False):
    return up.Config(mode=mode, version=version, audience=audience, dry_run=dry_run)


class ParameterTests(unittest.TestCase):
    def test_parameter_for(self):
        self.assertEqual(up.parameter_for("force"), "min_version")
        self.assertEqual(up.parameter_for("suggest"), "recommended_version")
        with self.assertRaises(up.PolicyError):
            up.parameter_for("nope")

    def test_rejects_a_version_that_is_not_major_minor(self):
        for bad in ("2", "2.0.1", "v2.0", "2.", "", "2.x", " 2.0"):
            with self.subTest(bad=bad), self.assertRaises(up.PolicyError):
                up.check_version(bad)
        self.assertEqual(up.check_version("0.0"), "0.0")
        self.assertEqual(up.check_version("12.34"), "12.34")


class ApplyPolicyTests(unittest.TestCase):
    def test_everyone_writes_the_default_value(self):
        out = up.apply_policy(
            template(min_testers="1.5"), "min_version", "2.0", "everyone"
        )
        p = out["parameters"]["min_version"]
        self.assertEqual(p["defaultValue"]["value"], "2.0")
        self.assertEqual(p["conditionalValues"]["testers"]["value"], "1.5")

    def test_testers_writes_only_the_testers_value_and_leaves_the_default(self):
        out = up.apply_policy(
            template(min_default="1.0"), "min_version", "2.0", "testers"
        )
        p = out["parameters"]["min_version"]
        self.assertEqual(p["defaultValue"]["value"], "1.0")
        self.assertEqual(p["conditionalValues"]["testers"]["value"], "2.0")
        self.assertEqual(
            out["parameters"]["recommended_version"]["defaultValue"]["value"], "0.0"
        )

    def test_testers_fails_when_the_testers_condition_is_missing(self):
        with self.assertRaises(up.PolicyError) as ctx:
            up.apply_policy(template(testers=False), "min_version", "2.0", "testers")
        self.assertIn("testers", str(ctx.exception))

    def test_does_not_mutate_the_input_and_keeps_other_parameters(self):
        tpl = template()
        before = copy.deepcopy(tpl)
        out = up.apply_policy(tpl, "min_version", "2.0", "everyone")
        self.assertEqual(tpl, before)
        self.assertEqual(out["parameters"]["other"], tpl["parameters"]["other"])

    def test_creates_a_missing_parameter_with_default_off(self):
        tpl = template()
        del tpl["parameters"]["recommended_version"]
        out = up.apply_policy(tpl, "recommended_version", "2.0", "testers")
        p = out["parameters"]["recommended_version"]
        self.assertEqual(p["defaultValue"]["value"], "0.0")
        self.assertEqual(p["conditionalValues"]["testers"]["value"], "2.0")
        self.assertEqual(p["valueType"], "STRING")

    def test_finds_a_parameter_inside_a_group(self):
        tpl = template()
        tpl["parameterGroups"] = {
            "g": {"parameters": {"min_version": tpl["parameters"].pop("min_version")}}
        }
        out = up.apply_policy(tpl, "min_version", "3.0", "everyone")
        self.assertNotIn("min_version", out["parameters"])
        grouped = out["parameterGroups"]["g"]["parameters"]["min_version"]
        self.assertEqual(grouped["defaultValue"]["value"], "3.0")


class StoreCheckTests(unittest.TestCase):
    def test_play_counts_completed_and_staged_rollout(self):
        for status in ("completed", "inProgress"):
            with self.subTest(status=status):
                track = play_track(release(status, 2_000_001))
                self.assertTrue(up.play_production_has("2.0", lambda t=track: t))

    def test_play_ignores_drafts_halted_and_lower_versions(self):
        track = play_track(
            release("draft", 3_000_001),
            release("halted", 3_000_002),
            release("completed", 1_999_999),
        )
        self.assertFalse(up.play_production_has("2.0", lambda: track))

    def test_play_accepts_a_higher_version_and_empty_track(self):
        self.assertTrue(
            up.play_production_has(
                "2.0", lambda: play_track(release("completed", 2_005_000, 1_000_000))
            )
        )
        self.assertFalse(up.play_production_has("2.0", lambda: {"track": "production"}))

    def test_app_store_compares_major_minor(self):
        self.assertTrue(up.app_store_has("2.0", lambda: apple("2.0.0")))
        self.assertTrue(up.app_store_has("2.0", lambda: apple("2.1")))
        self.assertTrue(up.app_store_has("2.0", lambda: apple("10.0.0")))
        self.assertFalse(up.app_store_has("2.1", lambda: apple("2.0.9")))
        self.assertFalse(
            up.app_store_has("2.0", lambda: {"resultCount": 0, "results": []})
        )


class TestersWarningTests(unittest.TestCase):
    def test_warns_when_everyone_runs_before_testers(self):
        msg = up.testers_warning(template(min_testers="1.0"), "min_version", "2.0")
        self.assertIn("testers", msg)
        self.assertIn("1.0", msg)

    def test_warns_when_there_is_no_testers_value(self):
        self.assertIsNotNone(up.testers_warning(template(), "min_version", "2.0"))

    def test_no_warning_when_testers_already_hold_the_version(self):
        self.assertIsNone(
            up.testers_warning(template(min_testers="2.0"), "min_version", "2.0")
        )

    def test_no_warning_when_there_is_no_testers_condition(self):
        self.assertIsNone(
            up.testers_warning(template(testers=False), "min_version", "2.0")
        )


class RunTests(unittest.TestCase):
    def test_everyone_writes_after_both_store_checks_with_the_fetched_etag(self):
        f = Fakes()
        up.run(cfg(), f.deps())
        self.assertEqual(len(f.puts), 1)
        tpl, etag = f.puts[0]
        self.assertEqual(etag, '"e1"')
        self.assertEqual(
            tpl["parameters"]["min_version"]["defaultValue"]["value"], "2.0"
        )
        self.assertEqual((f.play_calls, f.apple_calls), (1, 1))
        text = "\n".join(f.summary)
        self.assertIn("min_version", text)
        self.assertIn("1.0", text)
        self.assertIn("2.0", text)
        self.assertIn("8", text)

    def test_suggest_writes_recommended_version(self):
        f = Fakes()
        up.run(cfg(mode="suggest"), f.deps())
        tpl, _ = f.puts[0]
        self.assertEqual(
            tpl["parameters"]["recommended_version"]["defaultValue"]["value"], "2.0"
        )
        self.assertEqual(
            tpl["parameters"]["min_version"]["defaultValue"]["value"], "1.0"
        )

    def test_zero_zero_skips_the_store_checks(self):
        f = Fakes(play=play_track(), store=apple("0.1"))
        up.run(cfg(version="0.0"), f.deps())
        self.assertEqual((f.play_calls, f.apple_calls), (0, 0))
        self.assertEqual(len(f.puts), 1)

    def test_fails_without_writing_when_play_production_lacks_the_version(self):
        f = Fakes(play=play_track(release("completed", 1_005_000)))
        with self.assertRaises(up.PolicyError) as ctx:
            up.run(cfg(), f.deps())
        self.assertIn("Play", str(ctx.exception))
        self.assertEqual(f.puts, [])

    def test_fails_without_writing_when_the_app_store_lacks_the_version(self):
        f = Fakes(store=apple("1.9.0"))
        with self.assertRaises(up.PolicyError) as ctx:
            up.run(cfg(), f.deps())
        self.assertIn("App Store", str(ctx.exception))
        self.assertEqual(f.puts, [])

    def test_everyone_without_a_play_credential_fails_without_writing(self):
        f = Fakes()
        with self.assertRaises(up.PolicyError):
            up.run(cfg(), f.deps(with_play=False))
        self.assertEqual(f.puts, [])

    def test_testers_skips_the_store_checks(self):
        f = Fakes(
            play=play_track(), store=apple("0.1"), tpl=template(min_default="1.0")
        )
        up.run(cfg(audience="testers"), f.deps(with_play=False))
        self.assertEqual((f.play_calls, f.apple_calls), (0, 0))
        tpl, _ = f.puts[0]
        p = tpl["parameters"]["min_version"]
        self.assertEqual(p["defaultValue"]["value"], "1.0")
        self.assertEqual(p["conditionalValues"]["testers"]["value"], "2.0")

    def test_testers_without_the_condition_writes_nothing(self):
        f = Fakes(tpl=template(testers=False))
        with self.assertRaises(up.PolicyError):
            up.run(cfg(audience="testers"), f.deps())
        self.assertEqual(f.puts, [])

    def test_warns_when_everyone_runs_before_testers(self):
        f = Fakes(tpl=template(min_testers="1.0"))
        up.run(cfg(), f.deps())
        self.assertTrue(any("warning" in line.lower() for line in f.summary))
        self.assertEqual(len(f.puts), 1)

    def test_a_stale_etag_error_from_put_propagates_and_is_not_retried(self):
        f = Fakes()
        calls = []

        def put(tpl, etag):
            calls.append(etag)
            raise up.PolicyError("Remote Config changed since it was read (HTTP 412)")

        deps = f.deps()
        deps.put = put
        with self.assertRaises(up.PolicyError):
            up.run(cfg(), deps)
        self.assertEqual(calls, ['"e1"'])

    def test_dry_run_prints_the_plan_and_writes_nothing(self):
        f = Fakes()
        up.run(cfg(dry_run=True), f.deps())
        self.assertEqual(f.puts, [])
        self.assertIn("dry run", "\n".join(f.summary).lower())

    def test_dry_run_without_a_play_credential_still_prints_the_plan(self):
        f = Fakes()
        up.run(cfg(dry_run=True), f.deps(with_play=False))
        self.assertEqual(f.puts, [])
        self.assertIn("not checked", "\n".join(f.summary))

    def test_rejects_a_bad_version_before_any_call(self):
        f = Fakes()
        with self.assertRaises(up.PolicyError):
            up.run(cfg(version="2.0.1"), f.deps())
        self.assertEqual(f.puts, [])


class ErrorMappingTests(unittest.TestCase):
    def test_http_412_names_a_stale_etag(self):
        err = up.api_error("PUT remote config", 412, "precondition")
        self.assertIn("changed", str(err))

    def test_http_403_names_the_role(self):
        err = up.api_error("GET remote config", 403, "denied")
        self.assertIn("403", str(err))


class RemoteConfigPutTests(unittest.TestCase):
    def test_put_sends_if_match_with_the_etag(self):
        seen = []

        def fake(req, timeout=None):
            seen.append(req)
            return mock.MagicMock(
                __enter__=lambda s: s,
                __exit__=lambda *a: False,
                status=200,
                headers={},
                read=lambda: b'{"version": {"versionNumber": "9"}}',
            )

        _, put = up.make_remote_config("123", "tok")
        with mock.patch.object(up.urllib.request, "urlopen", fake):
            put({"parameters": {}}, '"abc"')
        self.assertEqual(seen[0].get_method(), "PUT")
        self.assertEqual(seen[0].get_header("If-match"), '"abc"')

    def test_412_maps_to_nothing_was_written(self):
        def fake(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url, 412, "Precondition Failed", {}, io.BytesIO(b"stale")
            )

        _, put = up.make_remote_config("123", "tok")
        with mock.patch.object(up.urllib.request, "urlopen", fake):
            with self.assertRaises(up.PolicyError) as ctx:
                put({"parameters": {}}, '"abc"')
        self.assertIn("nothing was written", str(ctx.exception))

    def test_non_json_reply_is_a_policy_error(self):
        with self.assertRaises(up.PolicyError) as ctx:
            up.parse_json("<html>", "GET remote config")
        self.assertIn("GET remote config", str(ctx.exception))

    def test_a_non_json_200_put_reply_still_counts_as_written(self):
        resp = mock.MagicMock(
            __enter__=lambda s: s,
            __exit__=lambda *a: False,
            status=200,
            headers={},
            read=lambda: b"<html>ok</html>",
        )
        _, put = up.make_remote_config("123", "tok")
        with mock.patch.object(
            up.urllib.request, "urlopen", lambda r, timeout=None: resp
        ):
            self.assertIsNone(put({"parameters": {}}, '"abc"'))
        f = Fakes()
        deps = f.deps()
        deps.put = lambda tpl, etag: None
        up.run(cfg(), deps)
        text = "\n".join(f.summary)
        self.assertIn("unknown (reply was not JSON)", text)
        self.assertIn("Warning", text)

    def test_json_that_is_not_an_object_is_a_policy_error(self):
        for body in ("[]", '"x"', "3"):
            with self.subTest(body=body), self.assertRaises(up.PolicyError) as ctx:
                up.parse_json(body, "Play edits.tracks.get")
            self.assertIn("Play edits.tracks.get", str(ctx.exception))

    def test_get_sends_accept_encoding_gzip_and_gunzips_the_body(self):
        seen = []
        body = gzip.compress(b'{"parameters": {"a": {}}}')

        def fake(req, timeout=None):
            seen.append(req)
            return mock.MagicMock(
                __enter__=lambda s: s,
                __exit__=lambda *a: False,
                status=200,
                headers={"ETag": '"e9"', "Content-Encoding": "gzip"},
                read=lambda: body,
            )

        fetch, _ = up.make_remote_config("123", "tok")
        with mock.patch.object(up.urllib.request, "urlopen", fake):
            template, etag = fetch()
        self.assertEqual(seen[0].get_header("Accept-encoding"), "gzip")
        self.assertEqual(etag, '"e9"')
        self.assertEqual(template, {"parameters": {"a": {}}})

    def test_corrupt_gzip_or_bad_utf8_never_fails_a_200_put(self):
        bodies = [b"\x1f\x8b\x08\x00" + b"corrupt-body", b"\xff\xfe"]
        for body in bodies:
            resp = mock.MagicMock(
                __enter__=lambda s: s,
                __exit__=lambda *a: False,
                status=200,
                headers={"Content-Encoding": "gzip"},
                read=lambda b=body: b,
            )
            _, put = up.make_remote_config("123", "tok")
            with (
                self.subTest(body=body),
                mock.patch.object(
                    up.urllib.request, "urlopen", lambda r, timeout=None: resp
                ),
            ):
                self.assertIsNone(put({"parameters": {}}, '"abc"'))

    def test_invalid_utf8_on_a_get_is_a_policy_error(self):
        resp = mock.MagicMock(
            __enter__=lambda s: s,
            __exit__=lambda *a: False,
            status=200,
            headers={"ETag": '"e"'},
            read=lambda: b"\xff\xfe",
        )
        fetch, _ = up.make_remote_config("123", "tok")
        with mock.patch.object(
            up.urllib.request, "urlopen", lambda r, timeout=None: resp
        ):
            with self.assertRaises(up.PolicyError):
                fetch()

    def test_token_endpoint_error_names_the_key(self):
        err = up.api_error("token request", 401, "invalid_grant")
        self.assertIn("key", str(err))
        self.assertNotIn("lacks the role", str(err))


if __name__ == "__main__":
    unittest.main()
