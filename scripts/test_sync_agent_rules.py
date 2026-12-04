import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import sync_agent_rules as s  # noqa: E402

RULES = "## Figma and Storybook\n\n- Figma first.\n"
NAME = "FIGMA-STORYBOOK"
BLOCK = s.render_block(RULES, NAME)


class ApplyBlock(unittest.TestCase):
    def test_appends_to_a_file_without_a_block(self):
        self.assertEqual(s.apply_block("# Repo\n\nText\n", BLOCK, NAME), f"# Repo\n\nText\n\n{BLOCK}\n")

    def test_fills_an_empty_file(self):
        self.assertEqual(s.apply_block("", BLOCK, NAME), f"{BLOCK}\n")

    def test_replaces_an_existing_block_in_place(self):
        old = s.render_block("## Old\n", NAME)
        doc = f"# Repo\n\n{old}\n\n## After\n"
        self.assertEqual(s.apply_block(doc, BLOCK, NAME), f"# Repo\n\n{BLOCK}\n\n## After\n")

    def test_is_idempotent(self):
        once = s.apply_block("# Repo\n", BLOCK, NAME)
        self.assertEqual(s.apply_block(once, BLOCK, NAME), once)

    def test_leaves_other_blocks_alone(self):
        other = s.render_block("## Other\n", "OTHER")
        doc = f"{other}\n"
        result = s.apply_block(doc, BLOCK, NAME)
        self.assertIn(other, result)
        self.assertIn(BLOCK, result)

    def test_replacement_is_literal(self):
        block = s.render_block("Use \\1 and $1 literally\n", NAME)
        doc = s.apply_block("# Repo\n", BLOCK, NAME)
        self.assertIn("Use \\1 and $1 literally", s.apply_block(doc, block, NAME))


class Sync(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.repo = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_updates_only_existing_agent_files(self):
        (self.repo / "CLAUDE.md").write_text("# Repo\n")
        self.assertEqual(s.sync(self.repo, RULES, NAME), ["CLAUDE.md"])
        self.assertFalse((self.repo / "AGENTS.md").exists())
        self.assertIn(BLOCK, (self.repo / "CLAUDE.md").read_text())

    def test_reports_no_change_when_current(self):
        (self.repo / "AGENTS.md").write_text("# Repo\n")
        (self.repo / "CLAUDE.md").write_text("# Repo\n")
        self.assertEqual(s.sync(self.repo, RULES, NAME), ["AGENTS.md", "CLAUDE.md"])
        self.assertEqual(s.sync(self.repo, RULES, NAME), [])

    def test_skips_a_claude_md_that_imports_agents_md(self):
        (self.repo / "AGENTS.md").write_text("# Agents\n")
        (self.repo / "CLAUDE.md").write_text("@AGENTS.md\n\n# Claude\n")
        self.assertEqual(s.sync(self.repo, RULES, NAME), ["AGENTS.md"])
        self.assertEqual((self.repo / "CLAUDE.md").read_text(), "@AGENTS.md\n\n# Claude\n")

    def test_writes_a_claude_md_that_imports_a_missing_agents_md(self):
        (self.repo / "CLAUDE.md").write_text("@AGENTS.md\n")
        self.assertEqual(s.sync(self.repo, RULES, NAME), ["CLAUDE.md"])

    def test_main_prints_changed_files(self):
        (self.repo / "AGENTS.md").write_text("# Repo\n")
        rules = self.repo / "rules.md"
        rules.write_text(RULES)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = s.main(["--rules", str(rules), "--name", NAME, "--repo", str(self.repo)])
        self.assertEqual((code, out.getvalue()), (0, "AGENTS.md\n"))

    def test_main_rejects_a_bad_name(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            s.main(["--rules", "x", "--name", "figma storybook", "--repo", "."])


if __name__ == "__main__":
    unittest.main()
