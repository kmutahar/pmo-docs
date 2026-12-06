"""Tests for docs_audit.py --closing on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_closing_check"""
import shutil
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run

CLOSED = ("tasks", "actions", "changes", "decisions", "goals", "risks", "issues")


class ClosingCheck(unittest.TestCase):
    setUp = ll.LessonsLearned.setUp

    def closing(self):
        return run("docs_audit.py", self.root, "--closing", "--as-of", "2026-03-31")

    def test_acme_has_blockers_counts_first_and_exit_1(self):
        code, out, _ = self.closing()
        self.assertEqual(code, 1)
        self.assertLess(out.index("## Counts"), out.index("## Open tasks"))
        self.assertIn("- open tasks: 3", out)
        self.assertIn("- goals not accepted: 1", out)
        self.assertIn("**Blockers: 12**", out)
        self.assertEqual(self.closing()[1], out)  # deterministic

    def test_a_clean_project_passes(self):
        for name in CLOSED:
            (self.root / f"pmo/registers/{name}.yaml").write_text(f"{name}: []\n", encoding="utf-8")
        shutil.rmtree(self.root / "pmo/documents")
        (self.root / "pmo/documents").mkdir()
        code, out, err = self.closing()
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("**Nothing blocks closing.**", out)

    def test_handed_to_counts_as_a_transfer_and_nothing_is_written(self):
        reg = self.root / "pmo/registers/risks.yaml"
        before = reg.read_text(encoding="utf-8")
        reg.write_text(before.replace("status: open,", "status: open, handed_to: Ops,", 1), encoding="utf-8")
        _, out, _ = self.closing()
        self.assertIn("- open risks not handed over: 0", out)
        reg.write_text(before, encoding="utf-8")
        snapshot = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.closing()
        self.assertEqual(snapshot, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_directory_named_dot_md_is_ignored(self):
        for name in CLOSED:
            (self.root / f"pmo/registers/{name}.yaml").write_text(f"{name}: []\n", encoding="utf-8")
        shutil.rmtree(self.root / "pmo/documents")
        (self.root / "pmo/documents/folder.md").mkdir(parents=True)
        code, out, err = self.closing()
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("**Nothing blocks closing.**", out)


if __name__ == "__main__":
    unittest.main()
