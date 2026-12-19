"""Tests for the govern document generators on a temp copy of tests/fixtures/acme. Run from the repo root: python3 -m unittest tests.test_doc_gen_govern"""
import re
import unittest

from tests.helpers import AcmeCase, REPO, fill_prose, set_draft_lang, tool
from tests.test_lessons_learned import run

STAKEHOLDER_PLAN_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/stakeholder-plan.md"
STAKEHOLDER_PLAN_HEADINGS = [
    "Stakeholder summary",
    "Engagement approach",
    "Communication matrix",
    "Escalation path",
    "Open questions",
]

RACI_MATRIX_TEMPLATE = REPO / "skills/pmo-docs/assets/templates/raci-matrix.md"
RACI_MATRIX_HEADINGS = ["Legend", "Matrix", "Notes", "Open questions"]


def fill_agent_sections(text):
    """Replace the agent-authored placeholders left by generate.py."""
    return (
        text.replace("{{approach}}", "Monthly steering update.")
        .replace("{{message or document}}", "Status report")
        .replace("{{escalation path}}", "Project manager -> Executive Sponsor.")
    )


class TestChangeRequest(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "change-request", "--entry", "CR-001", "--as-of", "2026-03-06")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-06 - Change request CR-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Change request CR-001 - Add dark mode", text)
        self.assertIn("| Requested by | Bob Example |", text)
        self.assertIn("| Related tasks | `T-002` |", text)
        self.assertIn("Users asked for a dark theme", text)
        self.assertIn("| not set | not set | proposed |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "change-request", "--entry", "CR-001", "--as-of", "2026-03-06")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("| مقدّم الطلب | Bob Example |", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class TestMeetingMinutes(AcmeCase):
    def test_en_and_ar_generation(self):
        code, _, err = tool("generate.py", self.root, "meeting-minutes", "--entry", "MTG-001", "--as-of", "2026-03-09")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-09 - Meeting minutes MTG-001.md"
        self.assertTrue(doc.exists())
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# Meeting minutes - Weekly sync - 2026-03-09", text)
        self.assertIn("**Meeting:** `MTG-001`", text)
        self.assertIn("**Attendees:** Sam Example, Alice Example, Bob Example", text)
        self.assertIn("| `DEC-002` | Use the shared cloud account | Sam Example |", text)
        self.assertIn("| `ACT-001` | Send vendor shortlist | Bob Example | 2026-03-12 |", text)
        self.assertIn("| `ACT-002` | Book the demo room | Alice Example | 2026-03-08 |", text)

        doc.write_text(fill_prose(text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "meeting-minutes", "--entry", "MTG-001", "--as-of", "2026-03-09")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("`DEC-002`", ar_text)
        doc.write_text(fill_prose(ar_text), encoding="utf-8")
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class TestClientQuestions(AcmeCase):
    def test_en_and_ar_generation_open_only_and_no_source_hashes(self):
        code, _, err = tool("generate.py", self.root, "client-questions", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        doc = self.root / "pmo/documents/2026-03-15 - Client questions.md"
        text = doc.read_text(encoding="utf-8")
        self.assertNotIn("source_hashes:", text)
        self.assertIn("## Speed", text)
        self.assertIn("1. Is a two second load time for the home page enough?", text)
        # Sent (Q-002) and answered (Q-003) excluded; no internal IDs
        self.assertNotIn("shared cloud", text)
        self.assertNotIn("email and password", text)
        self.assertNotIn("Q-001", text)
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)

        doc.unlink()
        set_draft_lang(self.root, "ar")
        code, _, err = tool("generate.py", self.root, "client-questions", "--as-of", "2026-03-15")
        self.assertEqual(code, 0, err)
        ar_text = doc.read_text(encoding="utf-8")
        self.assertIn("lang: ar", ar_text)
        self.assertIn("## Speed", ar_text)
        self.assertEqual(tool("structure_check.py", self.root, str(doc))[0], 0)
        self.assertEqual(tool("generate.py", self.root, "--check", str(doc))[0], 0)


class StakeholderPlan(AcmeCase):
    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", STAKEHOLDER_PLAN_TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, STAKEHOLDER_PLAN_HEADINGS)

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
        self.assertIn("`stakeholder-plan`", (REPO / "GLOSSARY.md").read_text(encoding="utf-8"))


class RaciMatrix(AcmeCase):
    def write_doc(self, text):
        doc = self.root / "pmo/documents/RACI matrix.md"
        doc.write_text(text, encoding="utf-8")
        return doc

    def test_template_headings_in_order_and_last_is_open_questions(self):
        found = re.findall(r"^## (.+)$", RACI_MATRIX_TEMPLATE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(found, RACI_MATRIX_HEADINGS)

    def test_where_finds_the_type_and_document_path(self):
        code, out, err = run("where.py", self.root, "raci-matrix")
        self.assertEqual(code, 0, err)
        self.assertIn("document: pmo/documents/RACI matrix.md", out)
        self.assertIn("template_exists: yes", out)
        self.assertIn("generated_from: raci, roster, goals, milestones, stakeholders", out)

    def test_generate_on_acme_pivots_roles_and_passes_structure_check(self):
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31")
        self.assertEqual(code, 0, err)
        self.assertIn("wrote pmo/documents/RACI matrix.md", out)
        self.assertEqual(err.strip(), "")

        doc = self.root / "pmo/documents/RACI matrix.md"
        text = doc.read_text(encoding="utf-8")
        self.assertIn("type: raci-matrix", text)
        self.assertIn("status: draft", text)
        self.assertRegex(text, r'source_hashes: \{raci: "[0-9a-f]+", roster: "[0-9a-f]+", goals: "[0-9a-f]+", milestones: "[0-9a-f]+", stakeholders: "[0-9a-f]+"\}')
        self.assertIn("**Deliverables:** 2 - **Roles:** 5", text)
        self.assertIn("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |", text)
        self.assertIn("| Authentication API `RACI-001` | A | R | C | I |  |", text)
        self.assertIn("| Login page `RACI-002` | A | C | R |  | I |", text)

        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_combined_ra_cell_and_notes_pass_structure_check(self):
        (self.root / "pmo/registers/raci.yaml").write_text(
            "raci:\n"
            "  - {id: RACI-001, deliverable: Release sign-off, responsible: [sam], accountable: sam, consulted: [alice], informed: [], notes: Sam owns and executes sign-off, origin: stated}\n",
            encoding="utf-8",
        )
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("| Deliverable | Sam Example | Alice Example |", out)
        self.assertIn("| Release sign-off `RACI-001` | R/A | C |", out)
        self.assertIn("- `RACI-001`: Sam owns and executes sign-off", out)

        doc = self.write_doc(out)
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

    def test_empty_and_missing_raci_register(self):
        (self.root / "pmo/registers/raci.yaml").write_text("raci: []\n", encoding="utf-8")
        code, out, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)
        self.assertIn("note: raci register has no entries", err)
        self.assertIn("**Deliverables:** 0 - **Roles:** 0", out)
        self.assertIn("No RACI entries recorded in `pmo/registers/raci.yaml` yet.", out)

        doc = self.write_doc(out)
        code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
        self.assertEqual(code, 0, chk_out + chk_err)

        (self.root / "pmo/registers/raci.yaml").unlink()
        code, out2, err2 = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err2)
        self.assertIn('raci: "none"', out2)
        self.assertIn("note: raci register has no entries", err2)

    def test_raci_structure_check_rules(self):
        code, base, err = run("generate.py", self.root, "raci-matrix", "--as-of", "2026-03-31", "--stdout")
        self.assertEqual(code, 0, err)

        cases = [
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A | R/A | C | I |  |"),
                "must have exactly one A (found 2)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` |  | R | C | I |  |"),
                "must have exactly one A (found 0)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A |  | C | I |  |"),
                "must have at least one R (found 0)",
            ),
            (
                base.replace("| Authentication API `RACI-001` | A | R | C | I |  |", "| Authentication API `RACI-001` | A | R | X | I |  |"),
                "invalid RACI cell 'X'",
            ),
            (
                base.replace("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |", "| Task | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |"),
                "should start with ['Deliverable']",
            ),
            (
                base.replace("| Deliverable | Sam Example | Alice Example | Bob Example | Executive Sponsor | Support Desk |\n|---|---|---|---|---|---|\n| Authentication API `RACI-001` | A | R | C | I |  |\n| Login page `RACI-002` | A | C | R |  | I |", "| Deliverable |\n|---|\n| Authentication API |"),
                "followed by one or more columns",
            ),
        ]
        for bad_text, expected in cases:
            with self.subTest(expected=expected):
                doc = self.write_doc(bad_text)
                code, chk_out, chk_err = run("structure_check.py", self.root, str(doc))
                self.assertEqual(code, 1, chk_out + chk_err)
                self.assertIn(expected, chk_out)

    def test_docs_and_playbooks_name_raci_and_kickoff(self):
        govern = (REPO / "skills/pmo-docs/references/govern.md").read_text(encoding="utf-8")
        self.assertIn("## RACI matrix", govern)
        self.assertIn("## Project kickoff", govern)
        skill = (REPO / "skills/pmo-docs/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("RACI matrix", skill)
        self.assertIn("project kickoff", skill)
        glossary = (REPO / "GLOSSARY.md").read_text(encoding="utf-8")
        self.assertIn("`raci-matrix`", glossary)
        self.assertIn("**Project kickoff**:", glossary)


class TestGateDocs(AcmeCase):
    def gen(self, *args):
        code, out, err = tool("generate.py", self.root, *args, "--as-of", "2026-03-15", "--stdout")
        self.assertEqual(code, 0, err)
        return out

    def test_gate_review_numbers(self):
        out = self.gen("gate-review", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("**Stage dates:** 2026-03-01 to 2026-03-31", out)
        self.assertIn("| Milestones due in the stage | 1 (0 closed, 1 open) |", out)
        self.assertIn("| Tasks due in the stage | 3 (1 closed, 2 open) |", out)  # T-001, T-002, T-003 are due in March; T-004 is due in April
        self.assertIn("| Budget approved | 150 USD |", out)
        self.assertIn("| Budget actual | 120 USD |", out)
        self.assertIn("| `M-001` | Staging ready | 2026-03-20 | Staging passes smoke tests | in-progress |", out)
        self.assertIn("| `R-001` | Vendor delay |", out)
        self.assertNotIn("R-002", out)  # closed risk
        self.assertNotIn("I-004", out)  # resolved issue
        self.assertIn("| | | | |", out)  # the Decision row stays empty
        self.assertEqual(self.gen("gate-review", "--milestone", "M-002", "--from", "2026-03-21").count("`M-002`"), 2)

    def test_gate_review_needs_a_window(self):
        code, _, err = tool("generate.py", self.root, "gate-review", "--stdout")
        self.assertEqual(code, 2)
        self.assertIn("gate-review needs a window", err)
        code, _, err = tool("generate.py", self.root, "status-report", "--from", "2026-03-01", "--to", "2026-03-31", "--stdout")
        self.assertEqual(code, 2)

    def test_exception_report_numbers(self):
        out = self.gen("exception-report")
        self.assertIn("| Open tasks | 3 |", out)  # T-001, T-002, T-004; T-003 is done
        self.assertIn("| Open tasks past their due date | 1: `T-001` |", out)
        self.assertIn("| Open risks | 1 |", out)
        self.assertIn("| Open issues | 3 |", out)
        self.assertIn("| Open changes | 1 |", out)  # CR-001 proposed; CR-002 approved
        self.assertIn("| Budget approved | 150 USD |", out)
        self.assertIn("| Budget forecast | 152.4 USD |", out)  # B-001 actual 120 + B-003 30 EUR at the project rate
        self.assertIn("| Forecast minus approved | 2.4 USD |", out)
        self.assertIn("| | | |", out)

    def test_acceptance_certificate_numbers(self):
        out = self.gen("acceptance-certificate")
        self.assertIn("**Goals accepted:** 1 of 2", out)
        self.assertIn("| `GL-001` | Launch portal beta | Beta site | Ten users sign in | Sam Example | not accepted | in-progress |", out)
        self.assertIn("| `GL-002` | Publish user guide | Guide | Guide reviewed | Sam Example | 2026-03-01 | done |", out)
        self.assertIn("| | | | |", out)
        code, _, err = tool("generate.py", self.root, "acceptance-certificate", "--as-of", "2026-03-15", "--stdout")
        self.assertIn("note: 1 of 2 goals have no `accepted_on` date", err)


if __name__ == "__main__":
    unittest.main()
