"""Tests for the discovery-notes document type on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_discovery_notes"""
import re
import unittest

from tests import test_project_closure as closure
from tests.test_project_closure import REPO, filled, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/discovery-notes.md"
HEADINGS = ["Problem or opportunity", "Who is affected", "Current state vs desired state", "Rough hypotheses",
            "Open unknowns", "Suggested next step"]


class DiscoveryNotes(unittest.TestCase):
    setUp = closure.ProjectClosure.setUp

    def check(self, text):
        path = self.root / "pmo/documents/Discovery notes.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_template_headings(self):
        self.assertEqual(re.findall(r"^## (.+)$", TEMPLATE.read_text(encoding="utf-8"), re.M), HEADINGS)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "discovery-notes")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Discovery notes.md", out)
        self.assertIn("template_exists: yes", out)

    def test_filled_draft_passes_and_unknown_needs_who(self):
        text = filled(TEMPLATE.read_text(encoding="utf-8"))
        code, out = self.check(text)
        self.assertEqual(code, 0, out)
        bad = text.replace("| x | x |\n\n## Suggested", "| x |  |\n\n## Suggested")
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Who could answer", out)


if __name__ == "__main__":
    unittest.main()
