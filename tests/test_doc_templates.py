"""Tests for template-only document types on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_templates"""
import re
import unittest

from tests.helpers import AcmeCase, REPO, filled
from tests.test_project_closure import run

BUSINESS_CASE_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/business-case.md"

PROJECT_PROPOSAL_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/project-proposal.md"
PROJECT_PROPOSAL_HEADINGS = ["Purpose", "Strategic alignment", "Rough size", "High-level constraints", "Key assumptions",
                             "Recommendation", "Approval", "Open questions"]

FEASIBILITY_STUDY_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/feasibility-study.md"

DISCOVERY_NOTES_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/discovery-notes.md"
DISCOVERY_NOTES_HEADINGS = ["Problem or opportunity", "Who is affected", "Current state vs desired state", "Rough hypotheses",
                            "Open unknowns", "Suggested next step"]


def two_approaches():
    text = filled(FEASIBILITY_STUDY_TEMPLATE.read_text(encoding="utf-8"))
    text = text.replace("### Done.\nDone.\n", "### Build\nDone.\n\n### Do nothing\nDone.\n")
    return text.replace("| x | x | x | x | x | x |", "| Build | x | x | x | x | x |\n| Do nothing | x | x | x | x | x |")


class BusinessCase(AcmeCase):
    def check(self, text):
        path = self.root / "pmo/documents/Business case.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_filled_draft_passes(self):
        code, out = self.check(filled(BUSINESS_CASE_TEMPLATE.read_text(encoding="utf-8")))
        self.assertEqual(code, 0, out)

    def test_a_missing_do_nothing_option_is_reported(self):
        text = filled(BUSINESS_CASE_TEMPLATE.read_text(encoding="utf-8"))
        bad = text.replace("### Do nothing\n", "### Buy\n")
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Do nothing", out)


class ProjectProposal(AcmeCase):
    def test_template_headings_and_size_is_marked_estimate(self):
        text = PROJECT_PROPOSAL_TEMPLATE.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M), PROJECT_PROPOSAL_HEADINGS)
        self.assertIn("| Measure | Estimate (not a commitment) |", text)

    def test_where_finds_the_type_and_filled_draft_passes(self):
        code, out = run("where.py", self.root, "project-proposal")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Project proposal.md", out)
        path = self.root / "pmo/documents/Project proposal.md"
        path.write_text(filled(PROJECT_PROPOSAL_TEMPLATE.read_text(encoding="utf-8")), encoding="utf-8")
        code, out = run("structure_check.py", self.root, str(path))
        self.assertEqual(code, 0, out)


class FeasibilityStudy(AcmeCase):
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


class DiscoveryNotes(AcmeCase):
    def check(self, text):
        path = self.root / "pmo/documents/Discovery notes.md"
        path.write_text(text, encoding="utf-8")
        return run("structure_check.py", self.root, str(path))

    def test_template_headings(self):
        self.assertEqual(re.findall(r"^## (.+)$", DISCOVERY_NOTES_TEMPLATE.read_text(encoding="utf-8"), re.M), DISCOVERY_NOTES_HEADINGS)

    def test_where_finds_the_type(self):
        code, out = run("where.py", self.root, "discovery-notes")
        self.assertEqual(code, 0, out)
        self.assertIn("document: pmo/documents/Discovery notes.md", out)
        self.assertIn("template_exists: yes", out)

    def test_filled_draft_passes_and_unknown_needs_who(self):
        text = filled(DISCOVERY_NOTES_TEMPLATE.read_text(encoding="utf-8"))
        code, out = self.check(text)
        self.assertEqual(code, 0, out)
        bad = text.replace("| x | x |\n\n## Suggested", "| x |  |\n\n## Suggested")
        self.assertNotEqual(bad, text)
        code, out = self.check(bad)
        self.assertEqual(code, 1, out)
        self.assertIn("Who could answer", out)


if __name__ == "__main__":
    unittest.main()
