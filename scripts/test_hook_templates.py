"""Tests for the commit hook templates in templates/hooks/ (INF-2373).

Each test builds a throwaway git repo, copies a template into it, stages files and
runs the hook directly, the way git would.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates" / "hooks"
PY_HOOK = TEMPLATES / "python" / ".githooks" / "pre-commit"
HAS_RUFF = shutil.which("ruff") is not None
HAS_SHELLCHECK = shutil.which("shellcheck") is not None
HAS_NODE = shutil.which("node") is not None


def git(repo: Path, *args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        **kw,
    )


class Repo:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name)
        git(self.path, "init", "-q")
        git(self.path, "config", "user.email", "t@example.com")
        git(self.path, "config", "user.name", "t")
        git(self.path, "config", "core.hooksPath", "/dev/null")

    def write(self, name: str, text: str) -> None:
        p = self.path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def stage(self, *names: str) -> None:
        git(self.path, "add", "--", *names)

    def index(self, name: str) -> str:
        return git(self.path, "show", f":{name}").stdout

    def run_python_hook(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(PY_HOOK)], cwd=self.path, capture_output=True, text=True, check=False
        )

    def close(self) -> None:
        self._tmp.cleanup()


class PythonHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()

    def tearDown(self) -> None:
        self.repo.close()

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_python_hook_fixes_and_restages(self) -> None:
        self.repo.write("a.py", "x=1\n")
        self.repo.stage("a.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout + r.stderr, "")
        self.assertEqual(self.repo.index("a.py"), "x = 1\n")

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_python_hook_blocks_unfixable(self) -> None:
        self.repo.write("a.py", "print(y)\n")
        self.repo.stage("a.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 1)
        self.assertIn("F821", r.stdout + r.stderr)

    def test_python_hook_no_matching_files(self) -> None:
        self.repo.write("README.md", "hi\n")
        self.repo.stage("README.md")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout + r.stderr, "")

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_python_hook_path_with_space(self) -> None:
        self.repo.write("my file.py", "x=1\n")
        self.repo.stage("my file.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.repo.index("my file.py"), "x = 1\n")

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_python_hook_partial_stage_reports_only(self) -> None:
        self.repo.write("a.py", "x = 1\n")
        self.repo.stage("a.py")
        git(self.repo.path, "commit", "-qm", "init")
        self.repo.write("a.py", "x = 1\ny=2\n")
        self.repo.stage("a.py")
        self.repo.write("a.py", "x = 1\ny=2\nz = 3\n")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 1)
        self.assertIn("a.py", r.stdout + r.stderr)
        self.assertEqual((self.repo.path / "a.py").read_text(), "x = 1\ny=2\nz = 3\n")
        self.assertEqual(self.repo.index("a.py"), "x = 1\ny=2\n")

    @unittest.skipUnless(HAS_SHELLCHECK, "shellcheck not installed")
    def test_shell_hook_blocks_shellcheck_warning(self) -> None:
        self.repo.write("s.sh", "#!/bin/sh\nunused=1\n")
        self.repo.stage("s.sh")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 1)
        self.assertIn("SC2034", r.stdout + r.stderr)

    def commit_base(self, name: str, text: str) -> None:
        self.repo.write(name, text)
        self.repo.stage(name)
        git(self.repo.path, "commit", "-qm", "base")

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_legacy_errors_do_not_block(self) -> None:
        # Review finding 1: errors already on HEAD that the commit did not add.
        legacy = "import os\nprint(y)\nx=1\n"
        self.commit_base("old.py", legacy)
        self.repo.write("old.py", legacy + "z = 2\n")
        self.repo.stage("old.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout + r.stderr, "")
        # Never reformat or auto-fix a file that was not clean on HEAD.
        self.assertEqual(self.repo.index("old.py"), legacy + "z = 2\n")

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_new_error_in_legacy_file_blocks(self) -> None:
        legacy = "print(y)\n"
        self.commit_base("old.py", legacy)
        self.repo.write("old.py", legacy + "print(w)\n")
        self.repo.stage("old.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 1)
        self.assertIn("F821", r.stdout + r.stderr)

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_clean_file_stays_clean(self) -> None:
        self.commit_base("ok.py", "x = 1\n")
        self.repo.write("ok.py", "x = 1\ny=2\n")
        self.repo.stage("ok.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.repo.index("ok.py"), "x = 1\ny = 2\n")

    @unittest.skipUnless(HAS_SHELLCHECK, "shellcheck not installed")
    def test_zsh_is_not_shellchecked(self) -> None:
        self.repo.write("tool", "#!/bin/zsh\nprint -P '%F{red}x'\n")
        self.repo.stage("tool")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    @unittest.skipUnless(HAS_SHELLCHECK, "shellcheck not installed")
    def test_legacy_shell_warning_does_not_block(self) -> None:
        self.commit_base("s.sh", "#!/bin/sh\nunused=1\n")
        self.repo.write("s.sh", "#!/bin/sh\nunused=1\necho ok\n")
        self.repo.stage("s.sh")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    @unittest.skipUnless(HAS_RUFF, "ruff not installed")
    def test_non_ascii_file_name(self) -> None:
        git(self.repo.path, "config", "core.quotePath", "true")
        self.repo.write("한글.py", "x=1\n")
        self.repo.stage("한글.py")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.repo.index("한글.py"), "x = 1\n")

    @unittest.skipUnless(HAS_SHELLCHECK, "shellcheck not installed")
    def test_hostile_shell_file_name_is_data(self) -> None:
        # A name with sed metacharacters must not change the output rewrite.
        name = "a|;x&\\1.sh"
        self.repo.write(name, "#!/bin/sh\nunused=1\n")
        self.repo.stage(name)
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"In {name} line 2", r.stdout)

    @unittest.skipUnless(HAS_SHELLCHECK, "shellcheck not installed")
    def test_shell_info_does_not_block(self) -> None:
        self.repo.write("s.sh", "#!/bin/sh\necho $1\n")
        self.repo.stage("s.sh")
        r = self.repo.run_python_hook()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class HuskyForwardTest(unittest.TestCase):
    def test_husky_forward_runs_global_hook(self) -> None:
        for kind in ("npm", "npm-workspaces"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as home:
                hooks = Path(home) / ".git-hooks"
                hooks.mkdir()
                out = Path(home) / "out"
                fake = hooks / "pre-push"
                fake.write_text(f'#!/bin/sh\necho "$@" > {out}\ncat >> {out}\n')
                fake.chmod(0o755)
                r = subprocess.run(
                    [str(TEMPLATES / kind / ".husky" / "pre-push"), "origin", "url"],
                    input="refs\n",
                    capture_output=True,
                    text=True,
                    check=False,
                    env={**os.environ, "HOME": home},
                )
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(out.read_text(), "origin url\nrefs\n")

    def test_husky_forward_without_global_hook(self) -> None:
        for kind in ("npm", "npm-workspaces"):
            for name in ("pre-push", "commit-msg"):
                with (
                    self.subTest(kind=kind, name=name),
                    tempfile.TemporaryDirectory() as home,
                ):
                    r = subprocess.run(
                        [str(TEMPLATES / kind / ".husky" / name), "x"],
                        capture_output=True,
                        text=True,
                        check=False,
                        env={**os.environ, "HOME": home},
                    )
                    self.assertEqual(r.returncode, 0)
                    self.assertEqual(r.stdout + r.stderr, "")

    def test_husky_pre_commit_without_install(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(
                [str(TEMPLATES / "npm" / ".husky" / "pre-commit")],
                cwd=d,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r.returncode, 1)
            self.assertIn("run npm install first", r.stderr)


class LintStagedConfigTest(unittest.TestCase):
    def test_npm_config_globs(self) -> None:
        cfg = json.loads((TEMPLATES / "npm" / ".lintstagedrc.json").read_text())
        self.assertEqual(
            cfg["*.{ts,tsx,js,jsx,mjs,cjs}"], ["eslint --fix", "prettier --write"]
        )
        self.assertEqual(cfg["*.{md,json,yml,yaml,css}"], "prettier --write")
        self.assertNotIn("--max-warnings", json.dumps(cfg))

    @unittest.skipUnless(HAS_NODE, "node not installed")
    def test_lintstaged_workspace_grouping(self) -> None:
        cfg = TEMPLATES / "npm-workspaces" / ".lintstagedrc.mjs"
        script = (
            f"const c = (await import({json.dumps(cfg.as_uri())})).default;"
            "const files = ['packages/a/x.ts','packages/b/y.tsx','scripts/z.ts'];"
            "console.log(JSON.stringify(await c['*.{ts,tsx}'](files)));"
        )
        r = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        cmds = json.loads(r.stdout)
        # eslint per package first, then one prettier over every file, in order:
        # one glob per file, so lint-staged never runs two tools on it at once.
        eslint = [c for c in cmds if "eslint --fix" in c]
        self.assertEqual(len(eslint), 2)
        self.assertTrue(
            any("--workspace packages/a" in c and "x.ts" in c for c in eslint)
        )
        self.assertTrue(
            any("--workspace packages/b" in c and "y.tsx" in c for c in eslint)
        )
        self.assertFalse(any("z.ts" in c for c in eslint))
        self.assertTrue(cmds[-1].startswith("prettier --write"))
        for f in ("x.ts", "y.tsx", "z.ts"):
            self.assertIn(f, cmds[-1])

    def test_lintstaged_globs_do_not_overlap(self) -> None:
        for kind, name in (
            ("npm", ".lintstagedrc.json"),
            ("npm-workspaces", ".lintstagedrc.mjs"),
        ):
            text = (TEMPLATES / kind / name).read_text()
            for ext in ("ts", "tsx", "js", "md", "json"):
                keys = [
                    k
                    for k in re.findall(r'"(\*\.\{[^}]*\})"', text)
                    if re.search(rf"[{{,]{ext}[,}}]", k)
                ]
                self.assertEqual(len(keys), 1, f"{kind}: .{ext} matches {keys}")


if __name__ == "__main__":
    unittest.main()
