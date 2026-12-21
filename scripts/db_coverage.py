#!/usr/bin/env python3
"""Schema coverage gate for an app's pgTAP tests (INF-2549). Stdlib only.

db.yml runs it in `db / supabase` after `supabase test db`. Every table and function in the
`public` schema (from the live catalog, extension-owned objects left out) must be tested or
listed with a reason in supabase/tests/uncovered.json:

- a table counts when one test file names it and switches role (`set [local] role`), since
  RLS is the apps' main privacy control and is only exercised under a non-owner role;
- a function counts when a test file names it;
- a trigger function also counts when a public table it is attached to counts.

Comments in test files are ignored, so a name in a comment never counts.

db_coverage.py sql
    Prints the catalog query; `psql -At` returns its result as one JSON line.
db_coverage.py check --catalog FILE --tests DIR [--uncovered FILE] [--summary FILE]
    Exits 1 on an untested object or a bad uncovered.json entry (empty reason, an object
    the catalog lacks, or one that is now tested, so the file only shrinks).
db_coverage.py baseline --catalog FILE --tests DIR
    Prints an uncovered.json listing every untested object, for an app's first gap file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SQL = """\
select json_build_object(
  'tables', coalesce((
    select json_agg(c.relname order by c.relname)
    from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relkind in ('r', 'p') and not c.relispartition
      and not exists (select 1 from pg_depend d
        where d.classid = 'pg_class'::regclass and d.objid = c.oid and d.deptype = 'e')
  ), '[]'::json),
  'functions', coalesce((
    select json_agg(json_build_object(
      'name', p.proname,
      'trigger', p.prorettype = 'trigger'::regtype,
      'tables', coalesce((
        select json_agg(distinct tc.relname)
        from pg_trigger t
          join pg_class tc on tc.oid = t.tgrelid
          join pg_namespace tn on tn.oid = tc.relnamespace
        where t.tgfoid = p.oid and not t.tgisinternal and tn.nspname = 'public'
      ), '[]'::json)
    ) order by p.proname)
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and p.prokind in ('f', 'p')
      and not exists (select 1 from pg_depend d
        where d.classid = 'pg_proc'::regclass and d.objid = p.oid and d.deptype = 'e')
  ), '[]'::json)
);"""

ROLE_SWITCH = re.compile(r"\bset\s+(local\s+)?role\b", re.IGNORECASE)
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
LINE_COMMENT = re.compile(r"--[^\n]*")
BASELINE_REASON = "no test yet (INF-2549 baseline)"


def strip_comments(sql: str) -> str:
    return LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", sql))


def names(text: str, name: str) -> bool:
    return (
        re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", text, re.IGNORECASE)
        is not None
    )


def load_tests(directory: Path) -> dict[str, str]:
    if not directory.is_dir():
        return {}
    return {
        p.name: strip_comments(p.read_text()) for p in sorted(directory.rglob("*.sql"))
    }


def merge_functions(raw: list[dict]) -> dict[str, dict]:
    """Overloads share a name: one entry, a trigger if any overload is, tables unioned."""
    out: dict[str, dict] = {}
    for f in raw:
        cur = out.setdefault(f["name"], {"trigger": False, "tables": set()})
        cur["trigger"] = cur["trigger"] or bool(f.get("trigger"))
        cur["tables"].update(f.get("tables") or [])
    return out


def coverage(
    catalog: dict, tests: dict[str, str]
) -> tuple[set[str], set[str], list[str], dict]:
    """Returns (tables, functions, untested as 'table x'/'function y', merged functions)."""
    tables = set(catalog.get("tables") or [])
    functions = merge_functions(catalog.get("functions") or [])
    switching = [t for t in tests.values() if ROLE_SWITCH.search(t)]
    tested_tables = {t for t in tables if any(names(text, t) for text in switching)}
    untested = [f"table {t}" for t in sorted(tables - tested_tables)]
    for name in sorted(functions):
        f = functions[name]
        if any(names(text, name) for text in tests.values()):
            continue
        if f["trigger"] and f["tables"] & tested_tables:
            continue
        untested.append(f"function {name}")
    return tables, set(functions), untested, functions


def check_uncovered(
    uncovered: dict, tables: set[str], functions: set[str], untested: list[str]
) -> tuple[list[str], set[str]]:
    """Returns (errors, exempt keys like 'table x')."""
    errors: list[str] = []
    exempt: set[str] = set()
    for key in uncovered:
        if key not in ("tables", "functions"):
            errors.append(
                f'uncovered.json: unknown key "{key}" (use "tables" and "functions")'
            )
    for key, kind, present in (
        ("tables", "table", tables),
        ("functions", "function", functions),
    ):
        entries = uncovered.get(key) or {}
        if not isinstance(entries, dict):
            errors.append(f'uncovered.json: "{key}" must map each name to a reason')
            continue
        for name, reason in sorted(entries.items()):
            label = f"{kind} {name}"
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"uncovered.json: {label} needs a reason")
            elif name not in present:
                errors.append(
                    f"uncovered.json: {label} is not in the schema; remove the entry"
                )
            elif label not in untested:
                errors.append(
                    f"uncovered.json: {label} is tested now; remove the entry"
                )
            else:
                exempt.add(label)
    return errors, exempt


def summary_md(
    tables: set[str], functions: set[str], failing: list[str], exempt: set[str]
) -> str:
    lines = [
        "### Schema coverage",
        "",
        (
            f"{len(tables)} tables and {len(functions)} functions in `public`; "
            f"{len(failing)} untested, {len(exempt)} listed in `supabase/tests/uncovered.json`."
        ),
    ]
    if failing:
        lines += ["", "Untested:"] + [f"- `{x}`" for x in failing]
    if exempt:
        lines += ["", "Known gaps:"] + [f"- `{x}`" for x in sorted(exempt)]
    return "\n".join(lines) + "\n"


def cmd_check(args: argparse.Namespace) -> int:
    catalog = json.loads(Path(args.catalog).read_text())
    tests = load_tests(Path(args.tests))
    tables, functions, untested, _ = coverage(catalog, tests)
    uncovered: dict = {}
    if args.uncovered and Path(args.uncovered).exists():
        try:
            uncovered = json.loads(Path(args.uncovered).read_text())
        except json.JSONDecodeError as e:
            print(f"::error::uncovered.json is not valid JSON: {e}")
            return 1
        if not isinstance(uncovered, dict):
            print("::error::uncovered.json must be an object")
            return 1
    errors, exempt = check_uncovered(uncovered, tables, functions, untested)
    failing = [x for x in untested if x not in exempt]
    for x in failing:
        kind = x.split(" ", 1)[0]
        how = (
            "name it in a test file that switches role (set local role)"
            if kind == "table"
            else "call it in a test"
        )
        print(
            f"::error::{x} has no pgTAP test: {how}, or list it in supabase/tests/uncovered.json with a reason"
        )
    for e in errors:
        print(f"::error::{e}")
    if args.summary:
        with open(args.summary, "a") as fh:
            fh.write(summary_md(tables, functions, failing, exempt))
    if failing or errors:
        return 1
    print(
        f"Schema coverage: {len(tables)} tables, {len(functions)} functions; {len(exempt)} known gaps"
    )
    return 0


def cmd_baseline(args: argparse.Namespace) -> int:
    catalog = json.loads(Path(args.catalog).read_text())
    _, _, untested, _ = coverage(catalog, load_tests(Path(args.tests)))
    out: dict[str, dict[str, str]] = {"tables": {}, "functions": {}}
    for x in untested:
        kind, name = x.split(" ", 1)
        out["tables" if kind == "table" else "functions"][name] = BASELINE_REASON
    print(json.dumps(out, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sql")
    for name in ("check", "baseline"):
        p = sub.add_parser(name)
        p.add_argument("--catalog", required=True)
        p.add_argument("--tests", required=True)
        if name == "check":
            p.add_argument("--uncovered")
            p.add_argument("--summary")
    args = parser.parse_args(argv)
    if args.cmd == "sql":
        print(SQL)
        return 0
    return cmd_check(args) if args.cmd == "check" else cmd_baseline(args)


if __name__ == "__main__":
    sys.exit(main())
