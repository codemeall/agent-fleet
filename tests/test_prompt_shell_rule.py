"""Every role's prompt tells the worker how to keep clear of a permission prompt nobody answers.

Found by the live smoke on Claude Code 2.1.334 (2026-12-02): a writer stopped at "A variable in this command can't be
checked before it runs" on its first command, another at `echo "grep exit: $?"` after its check, and a reviewer in
manual mode at `shasum`. Fleet never answers a prompt, so each one waited for an owner who was not there."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_runtime import fleet  # noqa: E402

TEMPLATES = fleet.SKILL_DIR / "templates"
WRITERS = ("preamble.md", "preamble-worktree.md")
READERS = ("review-prompt.md", "investigate-prompt.md", "judge-prompt.md", "judge-pick-prompt.md",
           "plan-review-prompt.md")


class ShellRule(unittest.TestCase):
    def rule(self, name: str) -> str:
        lines = [x for x in (TEMPLATES / name).read_text().splitlines() if "permission prompt" in x and "`$(…)`" in x]
        self.assertEqual(len(lines), 1, f"{name} should carry the shell rule once")
        return lines[0]

    def test_every_role_prompt_carries_the_rule(self):
        for name in WRITERS + READERS:
            with self.subTest(template=name):
                rule = self.rule(name)
                self.assertTrue(rule.startswith("- Read files with your file-reading tool"))
                self.assertIn("no shell variables", rule.lower())
                for part in ("never add `echo $?`", "chains of commands",
                             "waits for the owner, who may not be watching"):
                    self.assertIn(part, rule)

    def test_a_read_only_role_is_told_which_commands_run_unasked(self):
        for name in READERS:
            with self.subTest(template=name):
                self.assertIn("only read-only ones (`ls`, `cat`, `grep`, `wc`, read-only Git)", self.rule(name))

    def test_a_writer_runs_each_check_as_given(self):
        for name in WRITERS:
            with self.subTest(template=name):
                self.assertIn("Run each check exactly as given, as its own shell command", self.rule(name))

    def test_the_report_block_leaves_out_commands_run_only_to_look(self):
        self.assertIn("leave out a command you ran only to look", (TEMPLATES / "report.md").read_text())


if __name__ == "__main__":
    unittest.main()
