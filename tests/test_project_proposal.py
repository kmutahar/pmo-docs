"""Tests for the project-proposal document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_project_proposal"""
import re
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/project-proposal.md"
HEADINGS = ["Purpose", "Strategic alignment", "Rough size", "High-level constraints", "Key assumptions",
            "Recommendation", "Approval", "Open questions"]


class ProjectProposal(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def test_template_headings_and_size_is_marked_estimate(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M), HEADINGS)
        self.assertIn("| Measure | Estimate (not a commitment) |", text)

    def test_where_finds_the_type_and_filled_draft_passes(self):
        code, out = run("where.py", self.root, "project-proposal")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Project proposal.md", out)
        path = self.root / "pmo/documents/Project proposal.md"
        path.write_text(filled(TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
        code, out = run("structure_check.py", self.root, str(path))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
