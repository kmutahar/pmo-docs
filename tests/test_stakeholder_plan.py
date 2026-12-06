"""Tests for the stakeholder-plan document type and generator on a temp copy of examples/acme. Run from the repo root: python3 -m unittest tests.test_stakeholder_plan"""
import re
import unittest

from tests import test_lessons_learned as ll
from tests.test_lessons_learned import REPO, run

TEMPLATE = REPO / "skills/pmo-docs/assets/templates/stakeholder-plan.md"
HEADINGS = [
    "Stakeholder summary",
    "Engagement approach",
    "Communication matrix",
    "Escalation path",
    "Open questions",
]


def fill_agent_sections(text):
    """Replace the agent-authored placeholders left by generate.py."""
    return (
        text.replace("{{approach}}", "Monthly steering update.")
        .replace("{{message or document}}", "Status report")
        .replace("{{escalation path}}", "Project manager -> Executive Sponsor.")
    )


class StakeholderPlan(unittest.TestCase):
    setUp = ll.LessonsLearned.setUp

    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, HEADINGS)

    def test_where_finds_the_type_and_document_path(self):
        code, out, err = run("where.py", self.root, "stakeholder-plan")
        self.assertEqual(code, 0, err)
        self.assertIn("document: pmo/documents/Stakeholder plan.md", out)
        self.assertIn("template_exists: yes", out)
        self.assertIn("generated_from: stakeholders, roster", out)

    def test_generate_on_acme_groups_by_influence_and_interest_and_skips_inactive(self):
        path = self.root / "pmo/registers/stakeholders.yaml"
        path.write_text(
            path.read_text(encoding="utf-8")
            + "  - {id: STK-004, name: Former Advisor, org: Ext, role: Advisor, influence: low, interest: low, expectations: None, channel: Email, cadence: never, owner: sam, status: inactive, origin: stated}\n",
            encoding="utf-8",
        )
        code, out, err = run("generate.py", self.root, "stakeholder-plan", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote pmo/documents/Stakeholder plan.md", out)
        self.assertEqual(err.strip(), "")

        doc = self.root / "pmo/documents/Stakeholder plan.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("type: stakeholder-plan", text)
        self.assertIn("status: draft", text)
        self.assertRegex(text, r'source_hashes: \{stakeholders: "[0-9a-f]+", roster: "[0-9a-f]+"\}')
        self.assertIn("**Active stakeholders:** 3 (4 total, 1 inactive)", text)

        self.assertIn("| `STK-001` | Executive Sponsor | Acme Corp | Sponsor | high | high | Manage closely | Sam Example |", text)
        self.assertIn("| `STK-002` | Operations Lead | Acme Operations | Operations lead | high | low | Keep satisfied | Alice Example |", text)
        self.assertIn("| `STK-003` | Support Desk | Acme Support | Support team | low | high | Keep informed | Bob Example |", text)
        self.assertNotIn("STK-004", text)

        self.assertLess(text.index("`STK-001`"), text.index("`STK-002`"))
        self.assertLess(text.index("`STK-002`"), text.index("`STK-003`"))

        matrix = text.split("## Communication matrix", 1)[1].split("## Escalation path", 1)[0]
        self.assertIn("| Executive Sponsor | {{message or document}} | Steering committee | monthly | Sam Example |", matrix)
        self.assertIn("| Operations Lead | {{message or document}} | Ops sync | bi-weekly | Alice Example |", matrix)
        self.assertIn("| Support Desk | {{message or document}} | Support channel | weekly | Bob Example |", matrix)

        doc.write_text(fill_agent_sections(text), encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_empty_and_missing_stakeholders_register(self):
        (self.root / "pmo/registers/stakeholders.yaml").write_text("stakeholders: []\n", encoding="utf-8")
        code, out, err = run("generate.py", self.root, "stakeholder-plan", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: stakeholders register has no entries", err)
        self.assertIn("**Active stakeholders:** 0 (0 total, 0 inactive)", out)
        self.assertIn("No active stakeholders recorded in `pmo/registers/stakeholders.yaml` yet.", out)

        doc = self.root / "pmo/documents/Stakeholder plan.md"
        doc.write_text(fill_agent_sections(out), encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

        (self.root / "pmo/registers/stakeholders.yaml").unlink()
        code, out2, err2 = run("generate.py", self.root, "stakeholder-plan", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err2)
        self.assertIn('stakeholders: "none"', out2)
        self.assertIn("note: stakeholders register has no entries", err2)

    def test_empty_required_matrix_cell_fails_structure_check(self):
        code, out, err = run("generate.py", self.root, "stakeholder-plan", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        bad = fill_agent_sections(out).replace("| Steering committee | monthly | Sam Example |", "|  | monthly | Sam Example |", 1)
        doc = self.root / "pmo/documents/Stakeholder plan.md"
        doc.write_text(bad, encoding="utf-8")
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 1, chk_out + chk_err)
        self.assertIn("Channel empty", chk_out)

    def test_docs_and_playbooks_name_stakeholder_plan(self):
        self.assertIn("stakeholder-plan", (REPO / "skills/pmo-docs/references/plan.md").read_text(encoding="utf-8"))
        self.assertIn("stakeholder plan", (REPO / "skills/pmo-docs/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("`stakeholder-plan`", (REPO / "skills/pmo-docs/references/extend.md").read_text(encoding="utf-8"))
        self.assertIn("`stakeholder-plan`", (REPO / "GLOSSARY.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
