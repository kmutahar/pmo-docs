"""Tests for the quality-plan document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_quality_plan"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/quality-plan.md"


class QualityPlan(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Quality plan.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_requirement_row_without_tests_is_reported(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        head = "| Requirement | Title | Tests |\n|---|---|---|\n"
        bad = text.replace(head + "| x | x | x |", head + "| REQ-1 | x |  |", 1)
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Tests", out)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "quality-plan", "--title", "Quality plan")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Quality plan.md", out)


if __name__ == "__main__":
    unittest.main()
