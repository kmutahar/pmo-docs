"""Tests for the business-case document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_business_case"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/business-case.md"


class BusinessCase(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Business case.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_missing_do_nothing_option_is_reported(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        bad = text.replace("### Do nothing\n", "### Buy\n")
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Do nothing", out)


if __name__ == "__main__":
    unittest.main()
