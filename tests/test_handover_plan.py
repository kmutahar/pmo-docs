"""Tests for the handover-plan document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_handover_plan"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/handover-plan.md"


class HandoverPlan(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Handover plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_custody_row_without_an_accepted_value_is_reported(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        bad = text.replace("| x x | x | x | x |", "| D-1 | x | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Accepted", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "handover-plan", "--title", "Handover plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Handover plan.md", out)


if __name__ == "__main__":
    unittest.main()
