"""Tests for db_coverage.py (INF-2549). Run: python3 -m unittest scripts/test_db_coverage.py"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import db_coverage

RLS_TEST = """begin;
set local role authenticated;
select is((select count(*)::int from public.notes), 1, 'own notes only');
select is(claim_quota(), true, 'quota claimed');
rollback;
"""


def catalog(tables=("notes",), functions=()):
    return {"tables": list(tables), "functions": list(functions)}


def fn(name, trigger=False, tables=()):
    return {"name": name, "trigger": trigger, "tables": list(tables)}


class Case(unittest.TestCase):
    def run_check(self, cat, tests, uncovered=None):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "catalog.json").write_text(json.dumps(cat))
            tdir = root / "tests"
            tdir.mkdir()
            for name, body in tests.items():
                (tdir / name).write_text(body)
            argv = [
                "check",
                "--catalog",
                str(root / "catalog.json"),
                "--tests",
                str(tdir),
            ]
            if uncovered is not None:
                (tdir / "uncovered.json").write_text(
                    uncovered if isinstance(uncovered, str) else json.dumps(uncovered)
                )
                argv += ["--uncovered", str(tdir / "uncovered.json")]
            argv += ["--summary", str(root / "summary.md")]
            out = io.StringIO()
            with redirect_stdout(out):
                code = db_coverage.main(argv)
            summary_file = root / "summary.md"
            summary = summary_file.read_text() if summary_file.exists() else ""
        return code, out.getvalue(), summary


class TestGate(Case):
    def test_clean_schema_passes_with_counts(self):
        code, _, summary = self.run_check(
            catalog(functions=[fn("claim_quota")]), {"rls.test.sql": RLS_TEST}
        )
        self.assertEqual(code, 0)
        self.assertIn("1 tables and 1 functions", summary)

    def test_new_untested_table_fails(self):
        code, out, _ = self.run_check(
            catalog(("notes", "photos")), {"rls.test.sql": RLS_TEST}
        )
        self.assertEqual(code, 1)
        self.assertIn("::error::table photos has no pgTAP test", out)
        self.assertNotIn("table notes", out)

    def test_named_without_role_switch_fails(self):
        body = "select is((select count(*)::int from public.notes), 1, 'x');"
        code, out, _ = self.run_check(catalog(), {"a.test.sql": body})
        self.assertEqual(code, 1)
        self.assertIn("table notes", out)

    def test_role_switch_in_other_file_does_not_count(self):
        tests = {"a.test.sql": "select * from notes;", "b.test.sql": "set role anon;"}
        code, out, _ = self.run_check(catalog(), tests)
        self.assertEqual(code, 1)
        self.assertIn("table notes", out)

    def test_name_in_comment_does_not_count(self):
        body = "set local role authenticated;\n-- notes are covered elsewhere\n/* notes */ select 1;"
        code, out, _ = self.run_check(catalog(), {"a.test.sql": body})
        self.assertEqual(code, 1)
        self.assertIn("table notes", out)

    def test_word_boundary(self):
        body = "set local role authenticated; select * from notes_archive;"
        code, out, _ = self.run_check(catalog(), {"a.test.sql": body})
        self.assertEqual(code, 1)
        self.assertIn("table notes", out)

    def test_trigger_function_through_its_table(self):
        cat = catalog(functions=[fn("set_updated_at", trigger=True, tables=["notes"])])
        code, _, _ = self.run_check(cat, {"rls.test.sql": RLS_TEST})
        self.assertEqual(code, 0)

    def test_trigger_function_on_untested_table_fails(self):
        cat = catalog(
            ("notes", "photos"),
            [fn("photos_lock", trigger=True, tables=["photos"])],
        )
        code, out, _ = self.run_check(
            cat, {"rls.test.sql": RLS_TEST}, {"tables": {"photos": "later"}}
        )
        self.assertEqual(code, 1)
        self.assertIn("function photos_lock", out)

    def test_untested_function_fails(self):
        cat = catalog(functions=[fn("claim_places_quota")])
        code, out, _ = self.run_check(cat, {"rls.test.sql": RLS_TEST})
        self.assertEqual(code, 1)
        self.assertIn("::error::function claim_places_quota has no pgTAP test", out)

    def test_overloads_merge(self):
        cat = catalog(functions=[fn("claim_quota"), fn("claim_quota")])
        code, _, summary = self.run_check(cat, {"rls.test.sql": RLS_TEST})
        self.assertEqual(code, 0)
        self.assertIn("1 functions", summary)

    def test_no_tests_dir_everything_untested(self):
        with tempfile.TemporaryDirectory() as d:
            cat = Path(d) / "c.json"
            cat.write_text(json.dumps(catalog()))
            with redirect_stdout(io.StringIO()) as out:
                code = db_coverage.main(
                    [
                        "check",
                        "--catalog",
                        str(cat),
                        "--tests",
                        str(Path(d) / "missing"),
                    ]
                )
        self.assertEqual(code, 1)
        self.assertIn("table notes", out.getvalue())


class TestUncovered(Case):
    def test_listed_gap_passes_and_is_summarised(self):
        code, _, summary = self.run_check(
            catalog(("profiles",)),
            {},
            {"tables": {"profiles": "written by the auth hook"}},
        )
        self.assertEqual(code, 0)
        self.assertIn("Known gaps:", summary)
        self.assertIn("`table profiles`", summary)

    def test_stale_entry_tested_now(self):
        code, out, _ = self.run_check(
            catalog(), {"rls.test.sql": RLS_TEST}, {"tables": {"notes": "later"}}
        )
        self.assertEqual(code, 1)
        self.assertIn("table notes is tested now; remove the entry", out)

    def test_stale_entry_gone_from_schema(self):
        code, out, _ = self.run_check(
            catalog(), {"rls.test.sql": RLS_TEST}, {"functions": {"old_fn": "later"}}
        )
        self.assertEqual(code, 1)
        self.assertIn("function old_fn is not in the schema", out)

    def test_empty_reason(self):
        code, out, _ = self.run_check(catalog(), {}, {"tables": {"notes": "  "}})
        self.assertEqual(code, 1)
        self.assertIn("table notes needs a reason", out)

    def test_unknown_key(self):
        code, out, _ = self.run_check(
            catalog(), {"rls.test.sql": RLS_TEST}, {"views": {}}
        )
        self.assertEqual(code, 1)
        self.assertIn('unknown key "views"', out)

    def test_invalid_json(self):
        code, out, _ = self.run_check(catalog(), {}, "{nope")
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", out)


class TestBaselineAndSql(unittest.TestCase):
    def test_baseline_lists_untested(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "c.json").write_text(
                json.dumps(
                    catalog(("notes", "photos"), [fn("claim_quota"), fn("other")])
                )
            )
            (root / "t").mkdir()
            (root / "t" / "a.sql").write_text(RLS_TEST)
            with redirect_stdout(io.StringIO()) as out:
                code = db_coverage.main(
                    [
                        "baseline",
                        "--catalog",
                        str(root / "c.json"),
                        "--tests",
                        str(root / "t"),
                    ]
                )
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(list(data["tables"]), ["photos"])
        self.assertEqual(list(data["functions"]), ["other"])

    def test_sql_prints_query(self):
        with redirect_stdout(io.StringIO()) as out:
            db_coverage.main(["sql"])
        self.assertIn("json_build_object", out.getvalue())
        self.assertIn("deptype = 'e'", out.getvalue())


if __name__ == "__main__":
    unittest.main()
