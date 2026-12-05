"""Tests for the feasibility-study document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_feasibility_study"""
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/feasibility-study.md"


def two_approaches():
    text = filled(TEMPLATE.read_text(encoding="utf-8"))
    text = text.replace("### Done.\nDone.\n", "### Build\nDone.\n\n### Do nothing\nDone.\n")
    return text.replace("| x | x | x | x | x | x |", "| Build | x | x | x | x | x |\n| Do nothing | x | x | x | x | x |")


class FeasibilityStudy(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Feasibility study.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_two_rated_approaches_pass(self):
        code, out = self.check(two_approaches())
        self.assertEqual(code, 0, out)

    def test_a_missing_rating_is_reported(self):
        code, out = self.check(two_approaches().replace("| Build | x | x | x |", "| Build | x |  | x |"))
        self.assertEqual(code, 1, out)
        self.assertIn("Operational", out)

    def test_an_approach_without_a_row_is_reported(self):
        code, out = self.check(two_approaches().replace("| Do nothing | x | x | x | x | x |\n", ""))
        self.assertEqual(code, 1, out)
        self.assertIn("must be equal", out)


if __name__ == "__main__":
    unittest.main()
